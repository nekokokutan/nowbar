"""Lyrics of the song Liner is playing, from the copy Liner keeps on this PC. Nothing goes online.

Sources: Liner's IndexedDB (journal and tables), then the lyrics saved next to downloaded songs.
Result: [{"t": start, "e": end, "x": text, "w": [[start, text], ...]}], in seconds. "w" only when each word is timed.
"""
import glob
import hashlib
import html
import json
import os
import re

import liner_idb as idb

SAVED = os.path.join(os.environ.get("APPDATA", ""), "@liner", "client", "saved-tracks", "lyrics")
TABLE_MAGIC = b"\x57\xfb\x80\x8b\x24\x75\x47\xdb"


# ---------------------------------------------------------------- leveldb tables
def snappy(b, i=0):
    size, i = idb._varint(b, i)
    out = bytearray()
    while i < len(b) and len(out) < size:
        tag = b[i]
        i += 1
        kind = tag & 3
        if kind == 0:
            n = tag >> 2
            if n >= 60:
                extra = n - 59
                n = int.from_bytes(b[i:i + extra], "little")
                i += extra
            n += 1
            out += b[i:i + n]
            i += n
            continue
        if kind == 1:
            n, back = ((tag >> 2) & 7) + 4, (tag >> 5) << 8 | b[i]
            i += 1
        else:
            width = 2 if kind == 2 else 4
            n, back = (tag >> 2) + 1, int.from_bytes(b[i:i + width], "little")
            i += width
        if not 0 < back <= len(out):
            raise ValueError("bad copy")
        start = len(out) - back
        if back >= n:
            out += out[start:start + n]
        else:  # overlaps itself: the piece repeats
            piece = bytes(out[start:])
            out += (piece * (n // back + 1))[:n]
    return bytes(out)


def _block(f, offset, size):
    f.seek(offset)
    raw = f.read(size + 1)
    return snappy(raw[:size]) if raw[size] == 1 else raw[:size]


def _entries(block):
    end = len(block) - 4 - 4 * int.from_bytes(block[-4:], "little")
    i, key = 0, b""
    while i < end:
        shared, i = idb._varint(block, i)
        own, i = idb._varint(block, i)
        n, i = idb._varint(block, i)
        key = key[:shared] + block[i:i + own]
        i += own
        yield key, block[i:i + n]
        i += n


_index = {}  # table -> [(key, offset, size)]; a table never changes


def _table_index(path):
    if path not in _index:
        with open(path, "rb") as f:
            f.seek(-48, 2)
            foot = f.read(48)
            if foot[-8:] != TABLE_MAGIC:
                return []
            _, i = idb._varint(foot, 0)
            _, i = idb._varint(foot, i)
            offset, i = idb._varint(foot, i)
            size, i = idb._varint(foot, i)
            rows = []
            for key, val in _entries(_block(f, offset, size)):
                at, j = idb._varint(val, 0)
                rows.append((key[:-8], at, idb._varint(val, j)[0]))
        _index[path] = rows
    return _index[path]


def _from_tables(end):
    """[(sequence, value)] of the records whose key ends with this track id."""
    found = []
    paths = glob.glob(os.path.join(idb.IDB_DIR, "*.ldb"))
    for gone in set(_index) - set(paths):
        del _index[gone]
    for path in paths:
        try:
            rows = _table_index(path)
            stores = {k[:4] for k, _, _ in rows if len(k) > 5 and k[0] == 0 and k[4] == 1}
            picked = set()
            for store in stores:
                hit = next((r for r in rows if r[0] >= store + end), None)
                if hit:
                    picked.add(hit[1:])
            with open(path, "rb") as f:
                for offset, size in picked:
                    for key, val in _entries(_block(f, offset, size)):
                        if key[4:-8] == end and key[-8] == 1:
                            found.append((int.from_bytes(key[-7:], "little"), val))
        except (OSError, ValueError, IndexError):
            continue
    return found


def _from_journal(end):
    found = []
    for path in glob.glob(os.path.join(idb.IDB_DIR, "*.log")):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            continue
        if end not in data:
            continue
        for rec in idb._log_records(data):
            if end not in rec:
                continue
            try:
                seq, puts = idb._batch_puts(rec)
            except IndexError:
                continue
            found += [(seq + n, v) for n, (k, v) in enumerate(puts) if k[4:] == end]
    return found


_PACKED = re.compile(rb"\xff\x11\x02")


def _record(val):
    m = _PACKED.search(val, 0, 12)
    try:
        d = idb._decode_value(snappy(val, m.end()) if m else val)
    except (ValueError, IndexError):
        return None
    return d if isinstance(d, dict) else None


def _lyrics_in(d, depth=0):
    """The {"format", "content"} pair, wherever this version of Liner keeps it."""
    if isinstance(d, dict) and depth < 5:
        ly = d.get("lyrics")
        if isinstance(ly, dict) and isinstance(ly.get("content"), str):
            return ly
        for k in ("candidate", *d):
            hit = _lyrics_in(d.get(k), depth + 1)
            if hit:
                return hit
    return None


# ---------------------------------------------------------------- formats
def _clock(s):
    """"1:02.345", "62.3" or "62.3s" -> seconds."""
    total = 0.0
    for part in s.strip().rstrip("s").split(":"):
        total = total * 60 + float(part)
    return total


def _line(t, e, words, timed):
    text = re.sub(r"\s+", " ", "".join(w for _, w in words)).strip()
    line = {"t": round(t, 3), "e": round(max(t, e), 3), "x": text}
    if timed and len(words) > 1:
        line["w"] = [[round(a, 3), w] for a, w in words]
    return line


_P = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.S)
_ATTR = re.compile(r'([\w:]+)="([^"]*)"')
_PIECE = re.compile(r"<span\b([^>]*)>|</span>|([^<]+)|<[^>]*>")


def _ttml(s):
    lines = []
    for m in _P.finditer(s):
        at = dict(_ATTR.findall(m.group(1)))
        if "begin" not in at:
            continue
        begin, words, stack, timed = _clock(at["begin"]), [], [], False
        for piece in _PIECE.finditer(m.group(2)):
            tag, text = piece.group(0), piece.group(2)
            if text is not None:
                if "skip" in stack:
                    continue
                start = next((x for x in reversed(stack) if x is not None), None)
                text = html.unescape(text)
                if start is None and words:
                    words[-1][1] += text  # the space between two words
                else:
                    words.append([begin if start is None else start, text])
            elif tag.startswith("<span"):
                a = dict(_ATTR.findall(piece.group(1)))
                extra = a.get("ttm:role", "")
                stack.append("skip" if extra.startswith("x-") else _clock(a["begin"]) if "begin" in a else None)
                timed = timed or "begin" in a
            elif tag == "</span>" and stack:
                stack.pop()
        lines.append(_line(begin, _clock(at.get("end", at["begin"])), words, timed))
    return lines


def _lrc(s):
    offset = re.search(r"\[offset:\s*([+-]?\d+)\]", s)
    shift = int(offset.group(1)) / 1000 if offset else 0
    marks = []
    for row in s.splitlines():
        times = re.match(r"\s*((?:\[\d+:\d+(?:[.:]\d+)?\]\s*)+)(.*)", row)
        if times:
            text = re.sub(r"<\d+:\d+(?:\.\d+)?>", "", times.group(2)).strip()
            marks += [(max(0, int(a) * 60 + float(b.replace(":", ".")) - shift), text)
                      for a, b in re.findall(r"\[(\d+):(\d+(?:[.:]\d+)?)\]", times.group(1))]
    marks.sort(key=lambda m: m[0])
    ends = [m[0] for m in marks[1:]] + [marks[-1][0] + 6] if marks else []
    return [_line(t, e, [[t, text]], False) for (t, text), e in zip(marks, ends)]


def _richsync(s):
    return [_line(r["ts"], r["te"], [[r["ts"] + w["o"], w["c"]] for w in r["l"]], True) for r in json.loads(s)]


def _qrc(s):
    lines = []
    for start, length, rest in re.findall(r"^\[(\d+),(\d+)\](.*)$", html.unescape(s), re.M):
        words = [[int(a) / 1000, w] for w, a in re.findall(r"(.*?)\((\d+),\d+\)", rest)]
        if words:
            lines.append(_line(int(start) / 1000, (int(start) + int(length)) / 1000, words, True))
    return lines


FORMATS = {"ttml": _ttml, "lrc": _lrc, "richsync": _richsync, "qrc": _qrc}  # "plain" has no times


def parse(fmt, content):
    try:
        lines = FORMATS[fmt](content)
    except (KeyError, ValueError, TypeError):
        return []
    lines = sorted((ln for ln in lines if ln["x"]), key=lambda ln: ln["t"])
    return lines if len({ln["t"] for ln in lines}) > 1 else []


# ---------------------------------------------------------------- public
def find(track_id):
    """Lyrics with times for this track, or []."""
    if not track_id:
        return []
    raw = str(track_id).encode("utf-16-be")
    if len(raw) >= 256:
        return []
    end = b"\x01" + bytes([len(raw) // 2]) + raw
    for _, val in sorted(_from_journal(end) + _from_tables(end), key=lambda r: r[0], reverse=True):
        ly = _lyrics_in(_record(val))
        lines = parse(ly.get("format"), ly["content"]) if ly else []
        if lines:
            return lines
    try:
        name = hashlib.sha1(str(track_id).encode()).hexdigest()[:20] + ".json"
        with open(os.path.join(SAVED, name), encoding="utf-8") as f:
            ly = _lyrics_in(json.load(f))
        return parse(ly.get("format"), ly["content"]) if ly else []
    except (OSError, ValueError):
        return []
