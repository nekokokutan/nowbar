"""Liner source for when Windows media controls don't show it (most of the time).

Liner routes its audio through Web Audio, so Windows loses its media session a few
seconds into a track. Instead we combine:
  - liner_idb: Liner's IndexedDB journal, written at every track start -> which track
    started and when (real time);
  - Liner's saved player state in Local Storage (exact, but written to disk only every
    few minutes) -> fills gaps at startup and corrects the position when a new copy lands;
  - Windows' audio mixer (is liner.exe making sound?) -> playing / paused.
"""
import glob
import json
import os
import re
import threading
import time

import liner_idb

LEVELDB = os.path.join(os.environ.get("APPDATA", ""), "@liner", "client", "Local Storage", "leveldb")
KEY = b"liner_player_session_v2"
_cache = {"sig": None, "result": None}
_audio = {"playing": False, "last_sound": 0.0, "needed_at": 0.0, "started": False, "ready": threading.Event(),
          "go": threading.Event()}
_proc = {"at": 0.0, "running": False}
_cur = {"key": None, "title": "", "artist": "", "album": "", "cover_url": "", "duration": 0.0,
        "pos": 0.0, "at": 0.0}
_marks = {"idb": None, "ls_sig": None, "smtc_at": 0.0, "init": False}
_idb = liner_idb.Tracker()


# ---------------------------------------------------------------- leveldb
def _files():
    num = lambda p: int(re.match(r"\d+", os.path.basename(p)).group())
    ldb = sorted(glob.glob(os.path.join(LEVELDB, "*.ldb")), key=num)
    log = sorted(glob.glob(os.path.join(LEVELDB, "*.log")), key=num)
    return ldb + log  # the .log holds the most recent writes


def _extract_json(raw):
    """raw starts right after the key; value is latin-1 or UTF-16LE JSON with a 1-byte prefix."""
    if b"{\x00" in raw[:4]:
        txt = raw[raw.find(b"{\x00"):].decode("utf-16-le", "replace")
    else:
        i = raw.find(b"{")
        if i < 0 or i > 4:
            return None
        txt = raw[i:].decode("latin-1")
    depth = 0
    for n, ch in enumerate(txt):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(txt[: n + 1])
                except ValueError:
                    return None
    return None


def read():
    """(state, estimated write time) of the latest persisted player store, or None.

    File mtimes can lie: leveldb compaction copies old values into a brand-new .ldb.
    A value found in the journal (.log) was written around the journal's last change;
    one found only in a .ldb is older than the journal's creation.
    Cached per file signature.
    """
    files = _files()
    if not files:
        return None
    try:
        sig = tuple((f, os.path.getmtime(f), os.path.getsize(f)) for f in files)
    except OSError:
        return _cache["result"]
    if sig == _cache["sig"]:
        return _cache["result"]
    result = None
    for f in files:  # later files win
        try:
            with open(f, "rb") as fh:
                data = fh.read()
        except OSError:
            continue
        # .log is append-only (newest last); in a .ldb versions of a key are sorted
        # newest first, so only its first readable match counts.
        is_log = f.endswith(".log")
        for m in re.finditer(re.escape(KEY), data):
            obj = _extract_json(data[m.end(): m.end() + 200_000])
            if obj and isinstance(obj.get("state"), dict):
                result = (obj["state"], f)
                if not is_log:
                    break
    if result:
        state, f = result
        try:
            logs = [p for p in files if p.endswith(".log")]
            if f.endswith(".log"):
                when = os.path.getmtime(f)
            elif logs:
                when = min(os.path.getctime(p) for p in logs)  # ctime = creation time on Windows
            else:
                when = os.path.getmtime(f)
        except OSError:
            when = time.time()
        result = (state, when)
    _cache.update(sig=sig, result=result)
    return result


# ---------------------------------------------------------------- process / audio
def liner_running():
    """Is liner.exe running? Checked at most every 5 s."""
    if time.time() - _proc["at"] > 5:
        try:
            import psutil
            _proc["running"] = any((p.info["name"] or "").lower() == "liner.exe"
                                   for p in psutil.process_iter(["name"]))
        except Exception:
            _proc["running"] = False
        _proc["at"] = time.time()
    return _proc["running"]


def _audio_watch():
    """Own thread (COM needs its own apartment). Only works while the fallback is in use."""
    try:
        from comtypes import CoInitialize
        CoInitialize()
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
    except Exception:
        _audio["ready"].set()
        return
    while True:
        if time.time() - _audio["needed_at"] > 5:  # sleeps until someone needs it
            _audio["ready"].clear()
            _audio["go"].clear()
            _audio["go"].wait()
            continue
        try:
            for s in AudioUtilities.GetAllSessions():
                if s.Process and s.Process.name().lower() == "liner.exe" and s.State == 1:
                    if s._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue() > 0.0005:
                        _audio["last_sound"] = time.time()
        except Exception:
            pass
        # a short silence inside a song shouldn't count as a pause
        _audio["playing"] = time.time() - _audio["last_sound"] < 2.5
        _audio["ready"].set()
        time.sleep(0.5)


def _need_audio():
    _audio["needed_at"] = time.time()
    if not _audio["started"]:
        _audio["started"] = True
        threading.Thread(target=_audio_watch, daemon=True).start()
    _audio["go"].set()
    _audio["ready"].wait(2)  # first answer after a start or a sleep, so the sync knows if it's playing


# ---------------------------------------------------------------- public
def _info(d):
    """Normalize a track from IndexedDB or the saved queue."""
    artists = d.get("artists")
    if isinstance(artists, list):
        artists = ", ".join(a.get("name", "") if isinstance(a, dict) else str(a) for a in artists)
    album = d.get("albumTitle") or ((d.get("album") or {}).get("title") if isinstance(d.get("album"), dict) else "")
    return {"key": d.get("id") or d.get("title"), "title": d.get("title") or "", "artist": artists or "",
            "album": album or "", "cover_url": d.get("coverUrl") or "",
            "duration": (d.get("durationMs") or 0) / 1000}


def _set(info, pos):
    _cur.update(info)
    _cur["pos"] = max(0.0, pos)
    _cur["at"] = time.time()


def _find(title, artist):
    """A known track record with this title (and artist), for its id and cover."""
    title_l, artist_l = (title or "").lower(), (artist or "").lower()
    r = read()
    pool = list(_idb.tracks.values()) + ((r[0].get("queue") or []) if r else [])
    best = None
    for d in pool:
        if (d.get("title") or "").lower() == title_l:
            a = d.get("artists")
            a = ", ".join(x.get("name", "") for x in a) if isinstance(a, list) else (a or "")
            if a.lower() == artist_l:
                return d
            best = best or d
    return best


def _next_of(key, title):
    """The track queued after this one: from the recent track starts, else the saved queue."""
    title_l = (title or "").lower()
    for _, cur, nxt, _sure in reversed(_idb.timeline[-8:]):
        cd = _idb.tracks.get(cur) or {}
        if cur == key or (cd.get("title") or "").lower() == title_l:
            nd = _idb.tracks.get(nxt)
            if nd:
                return {"title": nd.get("title") or "", "artist": nd.get("artists") or ""}
            break
    r = read()
    queue = (r[0].get("queue") or []) if r else []
    for i, t in enumerate(queue[:-1]):
        if t.get("id") == key or (t.get("title") or "").lower() == title_l:
            n = _info(queue[i + 1])
            return {"title": n["title"], "artist": n["artist"]}
    return None


def track_id(title):
    """Liner's id of the song being shown, for its lyrics."""
    return _cur["key"] if _cur["title"].lower() == (title or "").lower() and _cur["key"] != _cur["title"] else None


def next_after(title, artist):
    """Next track after the one Windows reports (for the "A seguir" line)."""
    _idb.refresh()
    d = _find(title, artist)
    return _next_of(d.get("id") if d else title, title)


def seed(title, artist, position, duration):
    """Windows just reported exactly what Liner plays (only happens now and then)."""
    d = _find(title, artist)
    info = _info(d) if d else {"key": title, "title": title, "artist": artist, "album": "",
                               "cover_url": "", "duration": duration}
    if duration:
        info["duration"] = duration
    _set(info, position)
    _marks["smtc_at"] = time.time()


def now_playing():
    """Normalized dict like the Windows-media path produces, or None."""
    _need_audio()
    playing = _audio["playing"]
    now = time.time()
    if _cur["key"] is not None and playing:
        _cur["pos"] += now - _cur["at"]
    _cur["at"] = now

    _idb.refresh()
    np = _idb.now()
    idb_mark = (np["started_at"], np["id"]) if np else None
    r = read()
    state, written = r if r else ({}, None)
    ls_track = state.get("currentTrack") if r else None
    ls_sig = (ls_track.get("id"), state.get("positionMs")) if ls_track else None
    ls_pos = (state.get("positionMs") or 0) / 1000

    if not _marks["init"]:
        # startup: the newest of the two sources wins
        _marks.update(init=True, idb=idb_mark, ls_sig=ls_sig)
        newest_file = max(np["started_at"] if np else 0, written or 0)
        if _cur["key"] is not None and _marks["smtc_at"] >= newest_file - 1:
            pass  # Windows already told us (seed), and that's newer than both files
        elif np and (not ls_track or np["started_at"] >= (written or 0) - 5):
            same = ls_track and ls_track.get("id") == np["id"] and written and written > np["started_at"]
            pos = ls_pos + (now - written if playing else 0) if same else now - np["started_at"]
            _set(_info(_idb.tracks.get(np["id"]) or {}), pos)
        elif ls_track:
            _set(_info(ls_track), ls_pos + (max(0.0, now - written) if playing else 0))
    else:
        # a track started (IndexedDB), unless Windows told us something newer. A guessed
        # current track waits a few seconds for confirmation, so the widget doesn't blink.
        if np and not np["sure"] and now - np["started_at"] < 4:
            idb_mark = _marks["idb"]
        if idb_mark and idb_mark != _marks["idb"]:
            _marks["idb"] = idb_mark
            if np["started_at"] > _marks["smtc_at"] - 1:
                info = _info(_idb.tracks.get(np["id"]) or {})
                if info["key"] != _cur["key"]:
                    _set(info, now - np["started_at"])
        # a new copy of Liner's saved state: written just now, so it's exact
        if ls_sig and ls_sig != _marks["ls_sig"]:
            _marks["ls_sig"] = ls_sig
            last_start = max((_marks["idb"] or (0,))[0], _marks["smtc_at"])
            if ls_track.get("id") == _cur["key"]:
                _cur["pos"] = ls_pos
            elif now - last_start > 3:
                _set(_info(ls_track), ls_pos)

    if _cur["key"] is None:
        return None
    duration = _cur["duration"]
    position = min(_cur["pos"], duration) if duration else _cur["pos"]
    return {"status": "playing" if playing else "paused", "title": _cur["title"], "artist": _cur["artist"],
            "album": _cur["album"], "position": round(position, 2), "duration": round(duration, 2),
            "cover_url": _cur["cover_url"], "next": _next_of(_cur["key"], _cur["title"])}


if __name__ == "__main__":
    for _ in range(4):
        print(json.dumps(now_playing(), ensure_ascii=False))
        time.sleep(1)
