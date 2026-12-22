"""Reads Liner's IndexedDB journal (leveldb .log) and infers the track that is playing.

Why: Liner routes its audio through Web Audio, so Windows media controls usually
lose it, and its localStorage is written to disk only every few minutes. IndexedDB
writes, however, hit the disk right away, and Liner writes there at every track start:

  1. the NEXT track            (preloadNextTrack -> putTrack(next), immediately)
  2. the CURRENT track         (putTrack(current) right after, if its audio is cached;
                                otherwise audio + track once its download finishes)

So within a burst, the first plain track write is the next track and a second, different
one is the current track. With only one write, the current track is the one that was
"next" in the previous burst (normal advance / skip).
"""
import glob
import os
import re
import struct

IDB_DIR = os.path.join(os.environ.get("APPDATA", ""), "@liner", "client", "IndexedDB",
                       "file__0.indexeddb.leveldb")
SCOPES_PREFIX = b"\x00\x00\x00\x00\x32"  # leveldb-scopes undo log (old values): ignore
BLOCK = 32768


# ---------------------------------------------------------------- leveldb log
def _varint(b, i):
    shift = res = 0
    while True:
        c = b[i]
        i += 1
        res |= (c & 0x7F) << shift
        if not c & 0x80:
            return res, i
        shift += 7


def _log_records(data, pos=0):
    """Reassemble leveldb log records (32 KB blocks, FULL/FIRST/MIDDLE/LAST fragments).
    `pos` must be a block boundary; fragments of a record that began earlier are skipped."""
    out, frag = [], None
    while pos + 7 <= len(data):
        left = BLOCK - pos % BLOCK
        if left < 7:
            pos += left
            continue
        length = data[pos + 4] | data[pos + 5] << 8
        rtype = data[pos + 6]
        if rtype == 0 and length == 0:  # padding / preallocated space
            pos += left
            continue
        payload = data[pos + 7: pos + 7 + length]
        if len(payload) < length:
            break  # record still being written
        pos += 7 + length
        if rtype == 1:
            out.append(payload)
            frag = None
        elif rtype == 2:
            frag = payload
        elif rtype == 3 and frag is not None:
            frag += payload
        elif rtype == 4 and frag is not None:
            out.append(frag + payload)
            frag = None
    return out


def _batch_puts(rec):
    """WriteBatch -> (sequence, [(key, value)]) for put entries."""
    seq = int.from_bytes(rec[0:8], "little")
    count = int.from_bytes(rec[8:12], "little")
    i, puts = 12, []
    for _ in range(count):
        tag = rec[i]
        i += 1
        klen, i = _varint(rec, i)
        key = rec[i:i + klen]
        i += klen
        if tag == 1:
            vlen, i = _varint(rec, i)
            puts.append((key, rec[i:i + vlen]))
            i += vlen
    return seq, puts


# ---------------------------------------------------------------- V8 values
MAX_DEPTH = 8


def _v8_value(b, i, depth):
    t = b[i]
    i += 1
    if t == 0x22:  # one-byte string
        n, i = _varint(b, i)
        return b[i:i + n].decode("latin-1"), i + n
    if t == 0x63:  # two-byte string
        n, i = _varint(b, i)
        return b[i:i + n].decode("utf-16-le", "replace"), i + n
    if t == 0x00 and depth < MAX_DEPTH:  # padding before a two-byte string
        return _v8_value(b, i, depth)
    if t == 0x4E:
        return struct.unpack("<d", b[i:i + 8])[0], i + 8
    if t == 0x49:
        n, i = _varint(b, i)
        return (n >> 1) ^ -(n & 1), i
    if t in (0x54, 0x46):
        return t == 0x54, i
    if t in (0x5F, 0x30):
        return None, i
    if t == 0x5C:  # blob index
        i += 1
        n, i = _varint(b, i)
        return ("blob", n), i
    if t == 0x55:
        return _varint(b, i)
    if t == 0x44:
        return struct.unpack("<d", b[i:i + 8])[0], i + 8
    if t == 0x5E:  # the same object again
        return None, _varint(b, i)[1]
    if t == 0x41 and depth < MAX_DEPTH:  # array
        n, i = _varint(b, i)
        items = []
        for _ in range(n):
            v, i = _v8_value(b, i, depth + 1)
            items.append(v)
        if b[i] != 0x24:
            raise ValueError("array with extra keys")
        _, i = _varint(b, i + 1)
        return items, _varint(b, i)[1]
    if t == 0x6F and depth < MAX_DEPTH:
        return _v8_object(b, i, depth + 1)
    raise ValueError(f"tag {t:#x}")


def _v8_object(b, i, depth=0):
    d = {}
    while b[i] != 0x7B:  # '{' = end of object
        k, i = _v8_value(b, i, depth)
        v, i = _v8_value(b, i, depth)
        d[k] = v
    _, i = _varint(b, i + 1)
    return d, i


_OBJ_START = re.compile(rb"\xff[\x0c-\x16]o")


def _decode_value(val):
    m = _OBJ_START.search(val, 0, 64)
    if not m:
        return None
    try:
        return _v8_object(val, m.end())[0]
    except Exception:
        return None


# ---------------------------------------------------------------- events
TAIL_BYTES = 1 << 20  # only the last ~1 MB of the journal is needed (recent track starts)


def read_events():
    """[(seq, kind, data)] in write order. kind: 'track' | 'audio'."""
    events = []
    for path in sorted(glob.glob(os.path.join(IDB_DIR, "*.log"))):
        try:
            with open(path, "rb") as fh:
                size = fh.seek(0, 2)
                start = max(0, (size - TAIL_BYTES) // BLOCK * BLOCK)
                fh.seek(start)
                data = fh.read()
        except OSError:
            continue
        for rec in _log_records(data):
            try:
                seq, puts = _batch_puts(rec)
            except Exception:
                continue
            for key, val in puts:
                if key.startswith(SCOPES_PREFIX) or len(key) < 4:
                    continue
                b0 = key[0]
                lens = ((b0 >> 5) + 1, ((b0 >> 2) & 7) + 1, (b0 & 3) + 1)
                idx_at = 1 + lens[0] + lens[1]
                index_id = int.from_bytes(key[idx_at: idx_at + lens[2]], "little")
                if index_id != 1:  # 1 = object store record
                    continue
                d = _decode_value(val)
                if not d:
                    continue
                if "title" in d and "id" in d:
                    events.append((seq, "track", d))
                elif "trackId" in d and "blob" in d:
                    events.append((seq, "audio", d))
    events.sort(key=lambda e: e[0])
    return events


def signature():
    try:
        return tuple((p, os.path.getmtime(p), os.path.getsize(p))
                     for p in sorted(glob.glob(os.path.join(IDB_DIR, "*.log"))))
    except OSError:
        return None


# ---------------------------------------------------------------- inference
PAIR_GAP = 0.6     # next and current writes of one track start land this close together
DL_WINDOW = 3.0    # putTrack after putAudio (download finished) lands within this
DL_WAIT = 45.0     # how long a start may wait for its (uncached) current's download


def infer(events):
    """Replays all events; returns (tracks by id, timeline [(start_time, current_id, next_id, sure)]).
    sure=False means the current track was guessed (the previous "next") and may still change.

    Each track start writes: the NEXT track first (preload), then the CURRENT one if
    its audio is cached. "Download finished" writes (putAudio then putTrack, same
    id) belong to a preload or to the background caching of an uncached current.
    """
    tracks, audio_at = {}, {}
    for _, kind, d in events:
        if kind == "track":
            tracks[d["id"]] = d
        else:
            audio_at.setdefault(d.get("trackId"), []).append((d.get("lastPlayedAt") or 0) / 1000)

    plain, downloads = [], []
    for _, kind, d in events:
        if kind != "track":
            continue
        t, tid = (d.get("savedAt") or 0) / 1000, d["id"]
        if any(0 <= t - a < DL_WINDOW for a in audio_at.get(tid, ())):
            downloads.append((t, tid))
        else:
            plain.append((t, tid))

    timeline = []
    i = 0
    while i < len(plain):
        t, nxt = plain[i]
        cur, sure = None, True
        if i + 1 < len(plain) and plain[i + 1][0] - t < PAIR_GAP and plain[i + 1][1] != nxt:
            cur = plain[i + 1][1]
            i += 2
        else:
            i += 1
            # current wasn't cached: its download lands later (and isn't the next)
            limit = plain[i][0] if i < len(plain) else t + DL_WAIT
            for dt, did in downloads:
                if t <= dt < min(limit, t + DL_WAIT) and did != nxt:
                    cur = did
                    break
            if cur is None and timeline:
                cur, sure = timeline[-1][2], False  # sequential: previous "next" is playing now
        if cur and cur != nxt:
            if not timeline or timeline[-1][1] != cur:
                timeline.append((t, cur, nxt, sure))
            else:
                timeline[-1] = (timeline[-1][0], cur, nxt, timeline[-1][3] or sure)
    return tracks, timeline


class Tracker:
    """Keeps the inferred current track, re-reading the journal only when it changes."""

    def __init__(self):
        self.sig = None
        self.tracks = {}
        self.timeline = []

    def refresh(self):
        """Returns True when the journal changed and was re-read."""
        sig = signature()
        if sig == self.sig:
            return False
        self.sig = sig
        self.tracks, self.timeline = infer(read_events())
        return True

    def now(self):
        if not self.timeline:
            return None
        started, cur, nxt, sure = self.timeline[-1]
        d = self.tracks.get(cur) or {}
        return {"id": cur, "next_id": nxt, "sure": sure, "title": d.get("title") or "", "artist": d.get("artists") or "",
                "album": d.get("albumTitle") or "", "cover_url": d.get("coverUrl") or "",
                "duration": (d.get("durationMs") or 0) / 1000, "started_at": started}


if __name__ == "__main__":
    import datetime
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    ev = read_events()
    tracks, timeline = infer(ev)
    print("events:", len(ev), "track starts:", len(timeline))
    for t, cur, nxt, sure in timeline[-int(sys.argv[1]) if len(sys.argv) > 1 else -25:]:
        hm = datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S")
        print(f"{hm}  TOCANDO {tracks[cur].get('title')!r:45}  próxima {tracks.get(nxt, {}).get('title')!r}"
              f"{'' if sure else '  (palpite)'}")
