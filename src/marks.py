"""Songs and apps the user marked: warn when a song plays, hide its name and cover from the card.

A song mark is {"title", "artist", "warn", "hide"}; an empty artist means any artist. Names must match what
the player shows (spaces and capitals don't matter): no guessing, so another song is never touched.
"""
import re
import unicodedata

MAX = 1000


def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s or ""))).strip().casefold()


def clean_songs(items):
    out, seen = [], {}
    for m in items if isinstance(items, list) else []:
        if not isinstance(m, dict):
            continue
        title, artist = (str(m.get(k) or "").strip()[:300] for k in ("title", "artist"))
        key, warn, hide = (norm(title), norm(artist)), bool(m.get("warn")), bool(m.get("hide"))
        if not key[0] or not (warn or hide):
            continue
        if key in seen:  # the same song twice: both marks count
            seen[key].update(warn=seen[key]["warn"] or warn, hide=seen[key]["hide"] or hide)
            continue
        seen[key] = {"title": title, "artist": artist, "warn": warn, "hide": hide}
        out.append(seen[key])
    return out[:MAX]


def clean_apps(items):
    return list(dict.fromkeys(a for a in items if isinstance(a, str) and a))[:MAX] if isinstance(items, list) else []


CLEAN = {"marks": clean_songs, "hiddenApps": clean_apps}


def has(marks, song, what):
    """Is this song marked with "warn" or "hide"?"""
    title, artist = norm(song.get("title")), norm(song.get("artist"))
    return bool(title) and any(m[what] and norm(m["title"]) == title and norm(m["artist"]) in ("", artist) for m in marks)


def hidden(marks, apps, song):
    return bool(song.get("active")) and (song.get("app") in apps or has(marks, song, "hide"))


def for_card(marks, apps, song):
    """The song as the card may show it."""
    if hidden(marks, apps, song):
        return {**song, "title": "", "artist": "", "album": "", "app": "", "next": None, "has_art": False, "art_version": -2,
                "color": None, "hidden": True}
    if song.get("next") and has(marks, song["next"], "hide"):
        return {**song, "next": None}
    return song


class Warner:
    """Says once, when a marked song starts. Pausing and resuming doesn't repeat it."""
    def __init__(self, show):
        self.show, self.last, self.told = show, None, False

    def follow(self, marks, song):
        if not song.get("active") or song.get("status") != "playing":
            return
        key = (norm(song.get("title")), norm(song.get("artist")))
        if key != self.last:
            late = self.last and self.last == (key[0], "")  # the same song, and the player only now sent the artist
            told, self.last = late and self.told, key
            self.told = told or has(marks, song, "warn")
            if self.told and not told:
                self.show(song.get("title") or "", song.get("artist") or "")
