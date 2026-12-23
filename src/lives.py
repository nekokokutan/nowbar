"""Summary of each live or recording: how long music played and which songs played most. Stays on this PC.

It only runs when OBS says for sure that it is streaming or recording.
"""
import copy
import json
import os
import threading
import time

KEEP = 10
QUIET = 150  # seconds without OBS saying it is live: it ended (a hidden widget may only answer once a minute)
REJOIN = 600  # back within this time: the same live
SHORTEST = 180
COUNTS = 30  # seconds of a song that count as one play


class Log:
    def __init__(self, path, write_every=60):
        self.path, self.every = path, write_every
        self.items, self.cur, self.lock = [], None, threading.Lock()
        self._run, self._tick, self._saved = None, 0.0, 0.0
        self._sure, self._said, self._maybe = None, 0.0, None  # see follow()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                items = json.load(f)
            self.items = [i for i in items if self._whole(i)][-KEEP:]
        except (OSError, ValueError, TypeError):
            self.items = []

    @staticmethod
    def _whole(i):
        """Is this a summary worth showing? A damaged one, or one cut short by closing Nowbar, isn't."""
        def num(x, *keys):
            return all(isinstance(x.get(k), (int, float)) for k in keys)
        return (isinstance(i, dict) and num(i, "start", "end", "music") and i.get("kind") in ("live", "rec")
                and isinstance(i.get("songs"), list)
                and all(isinstance(s, dict) and num(s, "n", "sec") and isinstance(s.get("t"), str) and isinstance(s.get("a"), str)
                        for s in i["songs"])
                and i["end"] - i["start"] >= SHORTEST and any(s["n"] for s in i["songs"]))

    def _save(self):
        self._saved = time.time()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.items, f, ensure_ascii=False)
        os.replace(tmp, self.path)

    def follow(self, song, kind, said, hide=False, now=None):
        """song: what plays now. kind: "live", "rec" or "" as OBS last said, at the time `said`.

        OBS goes quiet when the card's source is in another scene. After QUIET the summary closes at the last moment
        OBS was sure, but the songs go on being counted apart: they join it if OBS is back, still live, within REJOIN.
        """
        now = now or time.time()
        with self.lock:
            on = bool(kind) and now - said < QUIET
            if not on:
                if self.cur:
                    if kind and self._sure:
                        self._maybe = self.cur
                        self.items[self.items.index(self.cur)] = self.cur = self._sure
                    self._close()
                elif self._maybe and (not kind or now - said >= REJOIN):
                    self._maybe = None
                if self._maybe:
                    self._count(self._maybe, song, now, hide)
                return
            if self._maybe:  # OBS is back: it was live all along
                c, self._maybe = self._maybe, None
                c["seen"] = False
                self.items = ([i for i in self.items if i["start"] != c["start"]] + [c])[-KEEP - 1:]
                self.cur = c
            if not self.cur:
                last = self.items[-1] if self.items else None
                if last and 0 <= now - last["end"] < REJOIN and last["kind"] == kind:
                    self.cur = last
                else:
                    self.cur = {"start": now, "end": now, "kind": kind, "music": 0, "songs": [], "seen": False}
                    self.items = (self.items + [self.cur])[-KEEP - 1:]
                self._run, self._tick = None, now
            if kind == "live":
                self.cur["kind"] = kind  # recording first, then went live
            self._count(self.cur, song, now, hide)
            if said != self._said:
                self._said, self._sure = said, copy.deepcopy(self.cur)
            if now - self._saved > self.every:
                self._save()

    def busy(self):
        return self.cur is not None or self._maybe is not None

    def _count(self, c, song, now, hide):
        step, self._tick = min(max(0.0, now - self._tick), 10), now
        c["end"] = now
        if song.get("active") and song.get("status") == "playing":
            self._play(c, song, step, hide)

    def _play(self, c, song, step, hide):
        c["music"] = round(c["music"] + step, 1)
        title, artist = ("", "") if hide else (song.get("title") or "", song.get("artist") or "")
        pos, dur = song.get("position") or 0, song.get("duration") or 0
        r = self._run
        again = r and dur and pos < 10 and r["pos"] > dur * .8  # the same song from the start
        if not r or r["key"] != (song.get("title"), song.get("artist")) or again:
            r = self._run = {"key": (song.get("title"), song.get("artist")), "sec": 0.0, "done": False}
        r["pos"], r["sec"] = pos, r["sec"] + step
        s = next((s for s in c["songs"] if s["t"] == title and s["a"] == artist), None)
        if not s:
            s = {"t": title, "a": artist, "n": 0, "sec": 0}
            c["songs"].append(s)
        s["sec"] = round(s["sec"] + step, 1)
        if not r["done"] and r["sec"] >= min(COUNTS, dur / 2 if dur else COUNTS):
            r["done"] = True
            s["n"] += 1

    def _close(self):
        c, self.cur, self._sure = self.cur, None, None
        if not self._maybe:
            self._run = None
        if c["end"] - c["start"] < SHORTEST or not any(s["n"] for s in c["songs"]):
            self.items.remove(c)
        self.items = self.items[-KEEP:]
        self._save()

    def listing(self):
        """Newest first, without the one still running."""
        with self.lock:
            out = []
            for i in reversed(self.items):
                if i is self.cur:
                    continue
                named = sorted((s for s in i["songs"] if s["n"] and (s["t"] or s["a"])), key=lambda s: (-s["n"], -s["sec"]))
                out.append({k: i.get(k) for k in ("start", "end", "kind", "music", "seen")} | {
                    "songs": len(named), "hidden": sum(s["n"] for s in i["songs"] if not (s["t"] or s["a"])), "top": named[:5]})
            return out

    def seen(self):
        with self.lock:
            for i in self.items:
                if i is not self.cur:  # the one running hasn't been shown yet
                    i["seen"] = True
            self._save()

    def forget(self, start):
        with self.lock:
            self.items = [i for i in self.items if i is self.cur or i["start"] != start]
            if self._maybe and self._maybe["start"] == start:
                self._maybe = None
            self._save()
