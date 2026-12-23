"""Core of the Now Playing widget: media polling, settings, local HTTP server.

Reads whatever Windows reports as the current media session (Liner, Spotify,
YouTube in a browser, etc.) and serves:

  /                   settings panel
  /widget[?p=NAME]    page for the OBS Browser Source (one per profile)
  /api/now            current track (JSON)
  /api/settings?p=    GET/POST settings of a profile (+ global settings)
  /api/profiles       POST create / duplicate / rename / delete a profile
  /api/level          live audio level (Server-Sent Events) for reactive bars
  /api/beat           the bass of the song (Server-Sent Events) for cards that pulse with it
  /api/info           which copy of the program is running (used to avoid two copies)
  /api/lyrics         lyrics of the current song, when the player has them
  /api/lives          summaries of the last lives and recordings
  /art?v=N            cover art of the current track
  /idle-cover         custom "nothing playing" image
  /brand-logo         logo of the streamer, shown on the card
"""
import asyncio
import base64
import colorsys
import ctypes
import io
import json
import os
import select
import shutil
import socket
import sys
import threading
import time
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import alert
import beat
import lives
import marks
import updater

from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as SessionManager,
)
from winrt.windows.storage.streams import Buffer, DataReader, InputStreamOptions

import liner_idb
import liner_lyrics
import liner_state

LINER_APP = "com.hkamori.liner"
LINER_PAGE = "https://github.com/tryliner/desktop/releases/latest"  # the official one: where Liner updates itself from

DEFAULT_PORT = 41765  # rarely used; below Windows' dynamic range (49152+)
OLD_PORTS = range(8765, 8805)  # ports of older versions: move to the new default
FIXED_PORT = os.environ.get("WIDGET_PORT")  # tests: force a port, never change or save it
PORT = int(FIXED_PORT or DEFAULT_PORT)
URL = f"http://127.0.0.1:{PORT}"
WIDGET_URL = f"{URL}/widget"
port_moved = None  # (old, new) when the saved port was taken by another program


def use_port(p):
    global PORT, URL, WIDGET_URL
    PORT, URL, WIDGET_URL = p, f"http://127.0.0.1:{p}", f"http://127.0.0.1:{p}/widget"


def preferred_port():
    """The port saved in the settings (so the OBS link stays the same), unless forced for tests."""
    if FIXED_PORT:
        return int(FIXED_PORT)
    try:
        p = int(store["ui"].get("port") or DEFAULT_PORT)
        return DEFAULT_PORT if p in OLD_PORTS else p
    except (TypeError, ValueError):
        return DEFAULT_PORT


class ExclusiveServer(ThreadingHTTPServer):
    """Never shares its port: if another program already listens there, binding fails
    (the default SO_REUSEADDR on Windows would silently share it with that program)."""
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()
# Identifies this copy of the program (the .exe, or app.py when run from source).
INSTANCE_EXE = os.path.normcase(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]))

# Data files (html) live next to the script, or inside the PyInstaller bundle.
ASSETS = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("NPW_DATA_DIR") or os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "NowPlayingWidget")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
IDLE_COVER_FILE = os.path.join(DATA_DIR, "idle-cover.bin")
BRAND_FILE = os.path.join(DATA_DIR, "brand.bin")
TXT_FILE = os.path.join(DATA_DIR, "now_playing.txt")
COVER_FILE = os.path.join(DATA_DIR, "cover.png")
LIVES_FILE = os.path.join(DATA_DIR, "lives.json")

MAIN_PROFILE = "Principal"

# Per profile: how one widget looks and behaves.
PROFILE_DEFAULTS = {
    # visual
    "skin": "compact",      # compact boxy gallery minimal macos shell discord pill glass ticker spotlight
                            # lyrics island cassette turntable polaroid ticket neon pixel vertical player radio tape
                            # jukebox instant lock handheld toast car led wave manga graffiti glitch paper y2k ring slim solo big
    "layout": {},           # pieces moved by hand: {skin: {piece: {x, y, w, a}}}, only for edited skins
    "cover": "square",      # square circle vinyl canvas none
    "paper": "",            # Photo and Developing: "" (white) black pink blue aged kraft grid dots stripes rainbow own
    "round": 1.0,           # corner roundness multiplier (0..2)
    "bga": 0.85,            # background opacity (0..1, 1 = fully opaque)
    "bgColor": "",          # background color #rrggbb ("" = theme default)
    "shadow": True,
    "border": False,
    "coverGlow": False,
    "coverBlur": False,
    "pauseIcon": True,
    "align": "left",        # left center right
    "scale": 1.0,
    # colors
    "magicColors": False,
    "theme": "dark",        # dark | light
    "tint": "#ffffff",
    # text
    "lang": "pt",           # widget language: pt | en | es
    "font": "Poppins",
    "uppercase": False,
    "textOutline": False,
    "label": "",            # small label above the title ("TOCANDO AGORA"...)
    "showAlbum": False,
    "showSource": False,
    "showNext": False,
    "showBrand": False,     # the streamer's logo and @ (both are the same in every profile)
    "idleTitle": "",        # empty = the widget language's default
    "idleArtist": "",
    # lyrics (only Liner keeps them on the PC)
    "showLyrics": False,
    "lyricsNext": True,     # the next line, smaller
    "lyricsWords": True,    # light up each word as it is sung
    "lyricsShift": 0.0,     # seconds; above 0 the lyrics come later
    # progress
    "showProgress": True,
    "showTimes": True,
    "remaining": False,
    "bars": True,
    "barsReactive": True,
    "beat": False,          # light and cover pulse with the bass (see beat.py)
    # animation
    "reveal": "fade",       # fade slide-left slide-right slide-top slide-bottom grow shrink swing-left
    "exit": "fade",         # swing-right tilt-left tilt-right blur flip pop
    # visibility
    "showIdle": False,
    "hideOnPause": True,
    "hideDelay": 5,
    "songChangeOnly": False,
    "visibleDuration": 8,
}


def windows_language():
    """Language of Windows: pt, es or en."""
    try:
        return {0x16: "pt", 0x0A: "es"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
    except Exception:
        return "en"


# Shared by all profiles.
GLOBAL_DEFAULTS = {
    "source": "any",        # any | <app id>
    "fileOutput": False,
    "fileFormat": "{artist} - {title}",
    "marks": [],            # songs to warn about or hide, see marks.py
    "hiddenApps": [],       # apps whose songs never show their name
    "brandText": "",        # @ or name of the streamer; the logo is in BRAND_FILE
}
UI_DEFAULTS = {"active": MAIN_PROFILE, "previewH": 220, "tab": "visual", "lang": "pt",  # lang = interface
               "port": DEFAULT_PORT, "skipVersion": "",
               "trayTold": False,  # "keeps running in the tray" was explained
               "guide": True,  # show the OBS steps after copying the link
               "autoUpdates": True, "autoTried": ""}  # autoTried: version already installed by itself (never loops)

# Windows PlaybackStatus enum
STATUS = {0: "closed", 1: "opened", 2: "changing", 3: "stopped", 4: "playing", 5: "paused"}

lock = threading.Lock()
write_lock = threading.Lock()  # one save at a time: they share the temporary file
state = {"active": False}
art = {"key": None, "bytes": b"", "mime": "image/jpeg", "version": 0, "color": None, "since": 0.0, "tried": 0.0}
store = {"global": dict(GLOBAL_DEFAULTS), "profiles": {MAIN_PROFILE: dict(PROFILE_DEFAULTS)},
         "order": [MAIN_PROFILE], "ui": dict(UI_DEFAULTS)}
settings_version = 1
seen_apps = {}  # app id -> last seen (for the source picker)
hooks = {"show": None, "minimize": None, "tray": None, "quit": None, "startup_get": None, "startup_set": None,
         "ui_changed": None, "update_install": None, "setup": None, "setup_kind": None}


def other_apps():
    """Our other apps, for About: [{"id", "name", "url", "pt", "en"}], packed with Nowbar (icon in apps/<id>.png)."""
    try:
        with open(os.path.join(ASSETS, "apps", "apps.json"), encoding="utf-8") as f:
            return [a for a in json.load(f) if a["url"].startswith(updater.APPS_PAGE) and a["id"] != "nowbar"]
    except (OSError, ValueError, KeyError):
        return []


def log(*parts):
    """Errors go to %APPDATA%\\NowPlayingWidget\\log.txt (the .exe has no console)."""
    msg = " ".join(str(p) for p in parts)
    print(msg, file=sys.stderr)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, "log.txt"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + msg + "\n")
    except Exception:
        pass


# ---------------------------------------------------------------- settings
def gset(key):
    return store["global"].get(key, GLOBAL_DEFAULTS[key])


OLD_IDLE_DEFAULTS = {"Nada tocando", "Nothing Playing", "Dá o play aí", "Get the music started"}


PIECES = ("cover", "text", "bar", "sound", "lyrics")


def clean_layout(raw):
    """Only what the card understands: numbers from 0 to 1 for known pieces."""
    ok = lambda v: type(v) in (int, float) and 0 <= v <= 1  # NaN fails too
    out = {}
    for skin, pieces in list(raw.items())[:60] if isinstance(raw, dict) else ():
        good = {}
        for k in PIECES:
            p = pieces.get(k) if isinstance(pieces, dict) else None
            if not isinstance(p, dict) or not ok(p.get("x")) or not ok(p.get("y")):
                continue
            if k in ("bar", "lyrics") and not ok(p.get("w")):
                continue
            good[k] = {"x": p["x"], "y": p["y"]}
            if k in ("bar", "lyrics"):
                good[k]["w"] = p["w"]
            if k == "text":
                good[k]["a"] = p.get("a") if p.get("a") in ("l", "c", "r") else "l"
        if good:
            out[str(skin)[:20]] = good
    return out


def _clean_profile(d):
    p = {**PROFILE_DEFAULTS, **{k: v for k, v in (d or {}).items() if k in PROFILE_DEFAULTS}}
    for k in ("idleTitle", "idleArtist"):  # old built-in defaults -> follow the widget language
        if p[k] in OLD_IDLE_DEFAULTS:
            p[k] = ""
    p["layout"] = clean_layout(p["layout"])
    return p


def load_settings():
    for attempt in range(5):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                return _use_saved(json.load(f))
        except FileNotFoundError:
            break
        except OSError:  # held by another program (antivirus, backup): try again
            time.sleep(0.2)
        except Exception as e:  # damaged file: start over, but keep a copy, because the next save replaces it
            log("settings could not be read, copy kept in settings.json.bad:", repr(e))
            try:
                shutil.copyfile(SETTINGS_FILE, SETTINGS_FILE + ".bad")
            except OSError:
                pass
            break
    else:
        return
    # first run: follow the language of Windows
    store["ui"]["lang"] = "pt" if windows_language() == "pt" else "en"
    store["profiles"][MAIN_PROFILE]["lang"] = windows_language()


def _use_saved(saved):
    if "profiles" not in saved:  # v1: one flat dict -> profile "Principal"
        saved = {"global": {"source": saved.get("source", "any")}, "profiles": {MAIN_PROFILE: saved}}
    profiles = {name: _clean_profile(p) for name, p in (saved.get("profiles") or {}).items()}
    if MAIN_PROFILE not in profiles:
        profiles[MAIN_PROFILE] = dict(PROFILE_DEFAULTS)
    order = [n for n in saved.get("order", []) if n in profiles and n != MAIN_PROFILE]
    order = [MAIN_PROFILE] + list(dict.fromkeys(order + [n for n in profiles if n != MAIN_PROFILE]))
    glob = {**GLOBAL_DEFAULTS, **{k: v for k, v in (saved.get("global") or {}).items() if k in GLOBAL_DEFAULTS}}
    for k, clean in marks.CLEAN.items():
        glob[k] = clean(glob[k])
    ui = {**UI_DEFAULTS, **{k: v for k, v in (saved.get("ui") or {}).items() if k in UI_DEFAULTS}}
    # turned off on purpose up to 1.2.0; from 1.3.0 to 1.5.0 it came off by default, so their False says nothing
    if (saved.get("ui") or {}).get("autoUpdate") is False:
        ui["autoUpdates"] = False
    if ui["active"] not in profiles:
        ui["active"] = MAIN_PROFILE
    store.update(ui=ui, profiles=profiles, order=order)
    store["global"] = glob


def _write_store():
    with write_lock:
        with lock:
            text = json.dumps({"version": 2, **store}, ensure_ascii=False, indent=1)
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = SETTINGS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())  # a power cut must not leave an empty file
        for attempt in range(5):
            try:
                return os.replace(tmp, SETTINGS_FILE)
            except PermissionError:  # an antivirus may hold the file for a moment
                if attempt == 4:
                    raise
                time.sleep(0.1)


def bump():
    global settings_version
    with lock:
        settings_version += 1


def profile_name(query):
    name = urllib.parse.parse_qs(query).get("p", [MAIN_PROFILE])[0]
    return name if name in store["profiles"] else MAIN_PROFILE


def profile_url(name):
    return WIDGET_URL if name == MAIN_PROFILE else f"{WIDGET_URL}?p={urllib.parse.quote(name)}"


def update_settings(name, new):
    with lock:
        prof = store["profiles"].setdefault(name, dict(PROFILE_DEFAULTS))
        for k, v in new.items():
            if k in PROFILE_DEFAULTS:
                prof[k] = clean_layout(v) if k == "layout" else v
            elif k in GLOBAL_DEFAULTS:
                store["global"][k] = marks.CLEAN[k](v) if k in marks.CLEAN else v
    bump()
    _write_store()


def profile_action(action, name, to=None):
    """create / duplicate / rename / delete. Returns (ok, error code, resulting profile)."""
    to = (to or "").strip()[:40]
    with lock:
        profiles, order = store["profiles"], store["order"]
        if action in ("create", "duplicate", "rename"):
            if not to:
                return False, "empty", name
            if to in profiles:
                return False, "exists", name
        if action == "create":
            profiles[to] = dict(PROFILE_DEFAULTS, lang=profiles.get(name, PROFILE_DEFAULTS)["lang"])
            order.append(to)
            result = to
        elif action == "duplicate":
            profiles[to] = dict(profiles.get(name, PROFILE_DEFAULTS))
            order.insert(order.index(name) + 1 if name in order else len(order), to)
            result = to
        elif action == "rename":
            if name == MAIN_PROFILE:
                return False, "main-rename", name
            if name not in profiles:
                return False, "unknown", name
            profiles[to] = profiles.pop(name)
            order[order.index(name)] = to
            result = to
        elif action == "delete":
            if name == MAIN_PROFILE:
                return False, "main-delete", name
            profiles.pop(name, None)
            if name in order:
                order.remove(name)
            result = MAIN_PROFILE
        else:
            return False, "unknown", name
        store["ui"]["active"] = result
    bump()
    _write_store()
    return True, "", result


# ---------------------------------------------------------------- media
async def read_thumbnail(ref):
    stream = await ref.open_read_async()
    size = stream.size
    buf = Buffer(size)
    await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
    reader = DataReader.from_buffer(buf)
    data = bytearray(size)
    reader.read_bytes(data)
    return bytes(data)


def sniff_mime(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if b[:3] == b"GIF":
        return "image/gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def is_image(b):
    return sniff_mime(b) != "image/jpeg" or b[:3] == b"\xff\xd8\xff"


def brand_version():
    """Changes with the logo, so the card only loads it again when it is another one. 0 = no logo."""
    try:
        return os.stat(BRAND_FILE).st_mtime_ns // 1000000
    except OSError:
        return 0


def dominant_color(data):
    """Vivid dominant color of the cover, as #rrggbb (for 'Magic Colors')."""
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(data)).convert("RGB").resize((40, 40))
        best, best_score = None, -1
        for count, (r, g, b) in img.getcolors(40 * 40):
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            if l < 0.12 or l > 0.92:
                continue
            score = count * (0.25 + s) * (1 - abs(l - 0.5))
            if score > best_score:
                best, best_score = (r, g, b), score
        if best is None:
            return None
        h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in best))
        r, g, b = colorsys.hls_to_rgb(h, min(max(l, 0.45), 0.65), min(max(s, 0.55), 1.0))
        return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    except Exception:
        return None


def set_art(key, data):
    """Store the cover; only bumps the version (widget reload) when something changed."""
    now = time.time()
    with lock:
        if key != art["key"]:
            art["since"] = now
            art["veil"] = art["bytes"] if state.get("active") and for_card(state).get("hidden") else b""
        if data and data == art.get("veil") and now - art["since"] < 8:
            data = b""  # Windows still hands over the cover of the hidden song: not on this one's card
        art["tried"] = now
        if key == art["key"] and data == art["bytes"]:
            return
        art.update(key=key, bytes=data, mime=sniff_mime(data) if data else "image/jpeg",
                   version=art["version"] + 1, color=dominant_color(data) if data else None)


_cover_cache = {}


def fetch_cover(url):
    """Download a cover for the Liner source (cached per URL, errors -> empty)."""
    if url in _cover_cache:
        return _cover_cache[url]
    data = b""
    try:
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = r.read()
    except Exception as e:
        log("cover download error:", repr(e))
    if len(_cover_cache) > 50:
        _cover_cache.clear()
    _cover_cache[url] = data
    return data


def liner_fallback(only_if_playing=False):
    """Liner playing but missing from Windows media: follow it ourselves (see liner_state)."""
    if gset("source") not in ("any", LINER_APP) or not liner_state.liner_running():
        return False
    d = liner_state.now_playing()
    if not d or (only_if_playing and d["status"] != "playing"):
        return False
    key = f"{d['title']}|{d['artist']}"
    if art["key"] != key:  # same key as the Windows path, so a known cover is kept
        set_art(key, fetch_cover(d["cover_url"]) if d["cover_url"] else b"")
    with lock:
        state.clear()
        state.update(active=True, status=d["status"], title=d["title"], artist=d["artist"], album=d["album"],
                     app=LINER_APP, position=d["position"], duration=d["duration"], next=d.get("next"),
                     art_version=art["version"], has_art=bool(art["bytes"]), color=art["color"],
                     fallback=True, ts=time.time())
    return True


def pick_session(mgr):
    want = gset("source")
    sessions = list(mgr.get_sessions())
    for s in sessions:
        seen_apps[s.source_app_user_model_id] = time.time()
    if want != "any":
        for s in sessions:
            if s.source_app_user_model_id == want:
                return s
        return None
    cur = mgr.get_current_session()
    if cur is not None:
        return cur
    # prefer a session that is actually playing
    for s in sessions:
        if int(s.get_playback_info().playback_status) == 4:
            return s
    return sessions[0] if sessions else None


GRACE = 4.0  # seconds to keep the last track while Windows reports no/changing session


def go_idle():
    with lock:
        if state.get("active") and time.time() - state.get("ts", 0) < GRACE:
            return  # brief gap (track change, app switching): keep showing the last track
        state.clear()
        state["active"] = False


async def poll_once(mgr):
    """Returns False when Windows lists no media session at all."""
    session = pick_session(mgr)
    if session is None:
        if not liner_fallback():
            go_idle()
        return False
    props = await session.try_get_media_properties_async()
    playback = session.get_playback_info()
    timeline = session.get_timeline_properties()
    app = session.source_app_user_model_id

    status = STATUS.get(int(playback.playback_status), "unknown")
    if status != "playing" and app != LINER_APP and liner_fallback(only_if_playing=True):
        return True  # e.g. a paused YouTube tab is "current" while Liner plays unseen
    if status not in ("playing", "paused") or not (props.title or props.artist):
        if not liner_fallback():
            go_idle()
        return True
    position = timeline.position.total_seconds() if timeline.position else 0.0
    duration = timeline.end_time.total_seconds() if timeline.end_time else 0.0
    updated = timeline.last_updated_time
    updated_ts = updated.timestamp() if isinstance(updated, datetime) else None
    if status == "playing" and updated_ts:
        # SMTC only pushes the position now and then; extrapolate from last update.
        position += max(0.0, time.time() - updated_ts)
    if duration:
        position = min(position, duration)
    nxt = None
    if app == LINER_APP:
        # remember exactly what Liner plays, in case Windows drops its session again
        liner_state.seed(props.title or "", props.artist or "", position, duration)
        nxt = liner_state.next_after(props.title or "", props.artist or "")

    key = f"{props.title}|{props.artist}"
    # The thumbnail often arrives after the title, and Windows can briefly keep the previous
    # track's image: re-read it while empty, and every ~1.5 s during the first 8 s of a track.
    now = time.time()
    fresh_track = now - art["since"] < 8 and now - art["tried"] > 1.5
    if art["key"] != key or (props.thumbnail is not None and (not art["bytes"] or fresh_track)):
        data = b""
        if props.thumbnail is not None:
            try:
                data = await read_thumbnail(props.thumbnail)
            except Exception as e:  # keep going without art
                log("thumbnail error:", repr(e))
        set_art(key, data)

    with lock:
        state.clear()
        state.update(
            active=True,
            status=status,
            title=props.title or "",
            artist=props.artist or "",
            album=props.album_title or "",
            app=app,
            position=round(position, 2),
            duration=round(duration, 2),
            next=nxt,
            art_version=art["version"],
            has_art=bool(art["bytes"]),
            color=art["color"],
            ts=time.time(),
        )
    return True


# ---------------------------------------------------------------- marked songs and the summary of the live
live_log = lives.Log(LIVES_FILE)
obs_now = {"kind": "", "at": 0.0, "mute": False}  # what OBS says for sure: "live", "rec" or ""; mute: it doesn't share it


def for_card(s):
    """The song as anyone but the panel may see it."""
    return marks.for_card(gset("marks"), gset("hiddenApps"), s)


def show_warning(title, artist, example=False):
    en = store["ui"].get("lang") == "en"
    head = ("Example: marked song playing" if en else "Exemplo: música marcada tocando") if example else ("Marked song playing" if en else "Música marcada tocando")
    return alert.show(head, title + (" \u2014 " + artist if artist else ""), os.path.join(ASSETS, "icon.ico"), log)


warner = marks.Warner(show_warning)


def follow_song():
    with lock:
        s = dict(state)
    warner.follow(gset("marks"), s)
    try:
        live_log.follow(s, obs_now["kind"], obs_now["at"], marks.hidden(gset("marks"), gset("hiddenApps"), s))
    except Exception as e:  # the summary must never stop the card
        log("live summary error:", repr(e))


def on_guard():
    """Something here needs to know the song even with no card on screen."""
    live = obs_now["kind"] and time.time() - obs_now["at"] < lives.QUIET
    return bool(live) or live_log.busy() or any(m["warn"] for m in gset("marks"))


# ---------------------------------------------------------------- lyrics
lyr = {"key": None, "lines": [], "version": 0, "seen": None}


def follow_lyrics():
    """Looks for the lyrics of a new song; while there are none, again whenever Liner writes something."""
    with lock:
        s = dict(state)
        wanted = any(p["showLyrics"] or p["skin"] == "lyrics" for p in store["profiles"].values())
    if not wanted or not s.get("active") or s.get("app") != LINER_APP:
        if lyr["key"] is not None:
            lyr.update(key=None, lines=[], seen=None)
        return
    key = liner_state.track_id(s["title"])
    if key == lyr["key"] and (key is None or lyr["lines"]):
        return
    seen = liner_idb.signature()
    if key == lyr["key"] and seen == lyr["seen"]:
        return
    if key != lyr["key"]:
        lyr["lines"] = []
    try:
        lines = liner_lyrics.find(key)
    except Exception as e:  # a new format in Liner must not stop the card
        log("lyrics error:", repr(e))
        lines = []
    with lock:
        lyr.update(key=key, seen=seen, lines=lines, version=lyr["version"] + bool(lines))


# ---------------------------------------------------------------- file output (OBS Text / Image sources)
_out = {"text": None, "art": None}
_BLANK_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBgAAAABQABpfZFQAAAAABJRU5ErkJggg==")


def write_outputs():
    """Keeps now_playing.txt and cover.png in sync, writing only when something changed."""
    if not gset("fileOutput"):
        _out.update(text=None, art=None)
        return
    with lock:
        s = dict(state)
        data, version = art["bytes"], art["version"]
    if s.get("active") and not for_card(s).get("hidden"):
        text = (gset("fileFormat") or "{artist} - {title}")
        for k in ("title", "artist", "album"):
            text = text.replace("{" + k + "}", s.get(k) or "")
        art_key = version
    else:
        text, art_key = "", None
    try:
        if text != _out["text"]:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(TXT_FILE, "w", encoding="utf-8") as f:
                f.write(text)
            _out["text"] = text
        if art_key != _out["art"]:
            png = _BLANK_PNG
            if art_key is not None and data:
                from PIL import Image
                buf = io.BytesIO()
                Image.open(io.BytesIO(data)).convert("RGBA").save(buf, "PNG")
                png = buf.getvalue()
            with open(COVER_FILE + ".tmp", "wb") as f:
                f.write(png)
            os.replace(COVER_FILE + ".tmp", COVER_FILE)
            _out["art"] = art_key
    except Exception as e:
        log("file output error:", repr(e))


# Nowbar sleeps while nobody looks: a widget on screen (OBS, TikTok Live Studio, a browser) or the open panel asks
# for the song twice a second, a hidden one doesn't ask at all.
AWAKE_FOR = 3.0  # seconds without anyone asking before it sleeps
PEEK = 5.0  # asleep but on guard (a marked song, a live being summed up): one quick look this often
_watch = {"at": 0.0}
awake = threading.Event()  # someone is looking
fresh = threading.Event()  # the song was read after waking up


def wake(wait=True):
    """Someone is looking. After a sleep, waits for the current song, so an old one never shows."""
    with lock:
        _watch["at"] = max(_watch["at"], time.monotonic())
        awake.set()
    if wait:
        fresh.wait(2)


def _sleep_if_alone():
    if gset("fileOutput"):  # nobody can tell who reads the files
        return
    with lock:
        if time.monotonic() - _watch["at"] < AWAKE_FOR:
            return
        awake.clear()
        fresh.clear()
        state.clear()
        state["active"] = False


async def poll_loop():
    _watch["at"] = time.monotonic() + 3  # a first look, so Windows' media list is warm
    awake.set()
    # A freshly requested manager sometimes lists no sessions until Windows fires a
    # change event (e.g. the next track). While nothing is found, request a new one.
    mgr = None
    empty_since = None
    while True:
        try:
            if mgr is None:
                mgr = await SessionManager.request_async()
            if await poll_once(mgr):
                empty_since = None
            else:
                empty_since = empty_since or time.time()
                if time.time() - empty_since >= 2:
                    mgr, empty_since = None, None
        except Exception as e:
            log("poll error:", repr(e))
            mgr = None
            if awake.is_set():
                fresh.set()
            await asyncio.sleep(2)
        write_outputs()
        follow_song()
        if awake.is_set():
            fresh.set()
            await asyncio.to_thread(follow_lyrics)
            await asyncio.sleep(0.5)
        _sleep_if_alone()
        if not awake.is_set():
            await asyncio.to_thread(awake.wait, PEEK)
            while not awake.is_set() and not on_guard():
                await asyncio.to_thread(awake.wait, PEEK)
            empty_since = None


# ---------------------------------------------------------------- live audio level (reactive bars)
level = {"value": 0.0, "clients": 0, "started": False}
_EXE_BY_APP = (("liner", "liner.exe"), ("spotify", "spotify.exe"), ("msedge", "msedge.exe"),
               ("chrome", "chrome.exe"), ("firefox", "firefox.exe"), ("opera", "opera.exe"),
               ("brave", "brave.exe"), ("vivaldi", "vivaldi.exe"), ("deezer", "deezer.exe"),
               ("tidal", "tidal.exe"), ("vlc", "vlc.exe"), ("foobar", "foobar2000.exe"),
               ("musicbee", "musicbee.exe"), ("aimp", "aimp.exe"), ("apple", "applemusic.exe"))


def _app_exe(app):
    a = (app or "").lower()
    if a.endswith(".exe"):
        return a.replace("/", "\\").split("\\")[-1]
    return next((exe for key, exe in _EXE_BY_APP if key in a), None)


def _level_thread():
    """Reads the playing app's peak level ~25x/s. Ends when no widget listens."""
    try:
        from comtypes import CoInitialize, CLSCTX_ALL
        CoInitialize()
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
    except Exception as e:
        log("level meter unavailable:", repr(e))
        return
    meters, refreshed, smooth = [], 0.0, 0.0
    while True:
        with lock:
            if level["clients"] <= 0:
                level.update(value=0.0, started=False)
                return
        if state.get("status") != "playing":
            level["value"], smooth, meters = 0.0, 0.0, []
            time.sleep(0.25)
            continue
        now = time.time()
        if now - refreshed > 2 or not meters:
            refreshed, meters = now, []
            try:
                exe = _app_exe(state.get("app"))
                if exe:
                    for s in AudioUtilities.GetAllSessions():
                        if s.Process and s.Process.name().lower() == exe:
                            meters.append(s._ctl.QueryInterface(IAudioMeterInformation))
                if not meters:  # unknown app: whole output
                    dev = AudioUtilities.GetSpeakers()
                    dev = getattr(dev, "_dev", dev)
                    meters.append(dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None)
                                  .QueryInterface(IAudioMeterInformation))
            except Exception:
                meters = []
        try:
            peak = max((m.GetPeakValue() for m in meters), default=0.0)
        except Exception:
            peak, meters = 0.0, []
        smooth = max(peak, smooth * 0.82)  # fast attack, soft release
        level["value"] = min(1.0, smooth ** 0.6)
        time.sleep(0.04)


# ---------------------------------------------------------------- http
DEMO = {
    "active": True, "status": "playing", "title": "Song name", "artist": "Artist name",
    "album": "Album name", "app": "demo", "position": 42.0, "duration": 245.0, "has_art": True,
    "art_version": -1, "color": "#ff4fa3", "demo": True, "next": {"title": "Next song", "artist": ""},
}
_demo_art = None


def demo_art():
    """Placeholder cover for the preview when nothing is playing (gray gradient + note)."""
    global _demo_art
    if _demo_art is None:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (256, 256))
        px = img.load()
        for y in range(256):
            for x in range(256):
                v = int(38 + (x + y) * 0.16)
                px[x, y] = (v, v, v)
        d = ImageDraw.Draw(img)
        d.ellipse((70, 150, 120, 190), fill="white")
        d.ellipse((140, 135, 190, 175), fill="white")
        d.rectangle((112, 60, 120, 170), fill="white")
        d.rectangle((182, 45, 190, 155), fill="white")
        d.polygon([(112, 60), (190, 45), (190, 70), (112, 85)], fill="white")
        buf = io.BytesIO()
        img.save(buf, "PNG")
        _demo_art = buf.getvalue()
    return _demo_art


MAX_BODY = 64 << 20  # the largest thing sent is the custom image


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    def send(self, code, body, mime, cache="no-store"):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def send_file(self, name, mime):
        try:
            with open(os.path.join(ASSETS, name), "rb") as f:
                self.send(200, f.read(), mime)
        except FileNotFoundError:
            self.send(404, b"not found", "text/plain")

    def allowed(self):
        """Only our own pages and programs of this PC. Other sites open in the browser can't use the API."""
        own = (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
        origin = self.headers.get("Origin")
        if self.headers.get("Host", "").lower() in own and (
                self.command == "GET" or origin is None or origin.lower() in ["http://" + h for h in own]):
            return True
        self.send(403, b"forbidden", "text/plain")
        return False

    def read_body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if not 0 <= n <= MAX_BODY:
            self.close_connection = True
            return {}
        raw = self.rfile.read(n) or b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            try:
                body = json.loads(raw.decode("cp1252", "replace"))
            except ValueError:
                body = {}
        return body if isinstance(body, dict) else {}

    def settings_payload(self, name):
        with lock:
            return {"profile": name, "settings": {**store["profiles"][name], **store["global"]},
                    "global": dict(store["global"]), "profiles": list(store["order"]), "ui": dict(store["ui"]),
                    "version": settings_version, "apps": sorted(seen_apps), "url": profile_url(name),
                    "startup": hooks["startup_get"]() if hooks["startup_get"] else None,
                    "setup": hooks["setup_kind"]() if hooks["setup_kind"] else "",
                    "canWarn": alert.supported(), "hasIdleCover": os.path.exists(IDLE_COVER_FILE), "hasBrand": brand_version(),
                    "files": {"txt": TXT_FILE, "cover": COVER_FILE, "dir": DATA_DIR}}

    def stream_level(self):
        wake(wait=False)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with lock:
            level["clients"] += 1
            if not level["started"]:
                level["started"] = True
                threading.Thread(target=_level_thread, daemon=True).start()
        try:
            last, sent = None, 0.0
            while awake.is_set():
                playing = state.get("status") == "playing"
                v = round(level["value"], 2) if playing else 0.0
                if v != last or time.time() - sent > 10:  # repeated now and then, to notice a widget that is gone
                    self.wfile.write(f"data: {v}\n\n".encode())
                    self.wfile.flush()
                    last, sent = v, time.time()
                time.sleep(0.05 if playing else 0.25)
        except OSError:
            pass
        finally:
            with lock:
                level["clients"] -= 1

    def obs_says(self, query):
        q = urllib.parse.parse_qs(query)
        updater.obs_says(q.get("obs") == ["1"])
        if "air" in q:  # OBS shares its status: "live", "rec" or "off"
            kind = q["air"][0] if q["air"][0] in ("live", "rec") else ""
            obs_now.update(kind=kind, at=time.time(), mute=False)
        else:
            obs_now["mute"] = True

    def stream_beat(self):
        wake(wait=False)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        beat.join(lambda: (state.get("status") == "playing", state.get("app")), _app_exe, log)
        try:
            n, sent = beat.state["n"], time.monotonic()
            while awake.is_set():
                with beat.news:  # sleeps until a new pulse, so a quiet song costs nothing
                    if beat.state["n"] == n:
                        beat.news.wait(1)
                if select.select([self.connection], [], [], 0)[0] and not self.connection.recv(1, socket.MSG_PEEK):
                    break  # the card was closed (OBS shut, page gone)
                if beat.state["n"] != n:  # only the rises: the card falls softly by itself
                    n = beat.state["n"]
                    self.wfile.write(f"data: {beat.state['pulse']}\n\n".encode())
                elif time.monotonic() - sent > 5:
                    self.wfile.write(b": still here\n\n")
                else:
                    continue
                self.wfile.flush()
                sent = time.monotonic()
        except OSError:
            pass
        finally:
            beat.leave()

    def do_GET(self):
        if not self.allowed():
            return
        path, _, query = self.path.partition("?")
        if path == "/api/now":
            if "obs=" in query:  # the widget inside OBS says whether it is live or recording
                self.obs_says(query)
            wake()
            with lock:
                body = dict(state)
                body["beat"] = beat.state["from"] if beat.state["on"] else ""  # what it is listening to: app | pc | none
                body["lyr"] = lyr["version"] if lyr["lines"] and body.get("app") == LINER_APP else 0
            card = for_card(body)
            if "panel=1" in query:  # only the panel, on the user's own screen, gets the real name of a hidden song
                body["hidden"] = bool(card.get("hidden"))
            else:
                body = {**card, "lyr": 0} if card.get("hidden") else card
            body.update(sv=settings_version, v=updater.VERSION)
            if "demo=1" in query and not body.get("active"):
                body = {**DEMO, "sv": settings_version, "v": updater.VERSION}
            return self.send_json(body)
        if path == "/api/alive":  # a hidden widget: only whether OBS is live, without waking anything
            self.obs_says(query)
            return self.send_json({"ok": True})
        if path == "/api/settings":
            return self.send_json(self.settings_payload(profile_name(query)))
        if path == "/api/lyrics":
            with lock:
                body = {"v": lyr["version"], "lines": [] if for_card(state).get("hidden") else lyr["lines"]}
            return self.send_json(body)
        if path == "/api/level":
            return self.stream_level()
        if path == "/api/lives":
            return self.send_json({"lives": live_log.listing(), "running": live_log.cur is not None, "mute": obs_now["mute"]})
        if path == "/api/beat":
            return self.stream_beat()
        if path == "/api/info":
            return self.send_json({"app": "Nowbar", "exe": INSTANCE_EXE, "pid": os.getpid(), "version": updater.VERSION,
                                   "awake": awake.is_set()})
        if path == "/api/update":
            return self.send_json(updater.info(store["ui"]))
        if path == "/art":
            if "v=-1" in query:
                return self.send(200, demo_art(), "image/png", cache="max-age=3600")
            with lock:
                data, mime = art["bytes"], art["mime"]
                if query != f"v={art['version']}":  # asked for another song's cover: never this one's, it may be hidden
                    data = b""
            if not data:
                return self.send(404, b"", "text/plain")
            return self.send(200, data, mime, cache="max-age=3600")
        if path in ("/idle-cover", "/brand-logo"):
            try:
                with open(IDLE_COVER_FILE if path == "/idle-cover" else BRAND_FILE, "rb") as f:
                    data = f.read()
                return self.send(200, data, sniff_mime(data), cache="max-age=60")
            except FileNotFoundError:
                return self.send(404, b"", "text/plain")
        if path == "/widget":
            return self.send_file("widget.html", "text/html; charset=utf-8")
        if path == "/api/apps":
            return self.send_json(other_apps())
        if path.startswith("/apps/") and path[6:-4] in [a["id"] for a in other_apps()]:
            return self.send_file(path[1:], "image/png")
        if path in ("/conta/cartao.js", "/conta/canto.js", "/conta/conta-nowbar-ui.js", "/conta/feedback.js", "/conta/lembrete.js"):
            return self.send_file(path[1:], "text/javascript; charset=utf-8")
        if path == "/icon":
            return self.send_file("icon.ico", "image/x-icon")
        if path in ("/", "/settings"):
            return self.send_file("settings.html", "text/html; charset=utf-8")
        return self.send(404, b"not found", "text/plain")

    def do_POST(self):
        if not self.allowed():
            return
        path, _, query = self.path.partition("?")
        if path == "/api/settings":
            body = self.read_body()
            if body.get("reset"):
                with lock:
                    name = profile_name(query)  # the look goes back; the card language stays
                    store["profiles"][name] = dict(PROFILE_DEFAULTS, lang=store["profiles"][name]["lang"])
                bump()
                _write_store()
            else:
                update_settings(profile_name(query), body)
            return self.send_json({"ok": True, "version": settings_version})
        if path == "/api/profiles":
            body = self.read_body()
            ok, msg, name = profile_action(body.get("action"), body.get("name") or MAIN_PROFILE, body.get("to"))
            return self.send_json({"ok": ok, "message": msg, "profile": name, "profiles": list(store["order"])})
        if path == "/api/ui":
            body = self.read_body()
            with lock:
                for k, v in body.items():
                    if k in UI_DEFAULTS:
                        store["ui"][k] = v
            _write_store()
            if "lang" in body and hooks["ui_changed"]:
                threading.Thread(target=hooks["ui_changed"], daemon=True).start()
            return self.send_json({"ok": True})
        if path == "/api/setup":
            if hooks["setup"]:
                hooks["setup"]()
            return self.send_json({"ok": True})
        if path == "/api/open-folder":
            os.makedirs(DATA_DIR, exist_ok=True)
            try:
                os.startfile(DATA_DIR)
            except Exception as e:
                log("open folder error:", repr(e))
            return self.send_json({"ok": True})
        if path == "/api/open-github":
            body = self.read_body()
            app = next((a["url"] for a in other_apps() if a["id"] == body.get("app")), None)
            if app and body.get("lang") == "en":
                app += "?lang=en"
            if body.get("page") == "liner":
                app = LINER_PAGE
            webbrowser.open(app or updater.REPO + ("/blob/main/CHANGELOG.md" if body.get("page") == "changes" else ""))
            return self.send_json({"ok": True})
        if path == "/api/idle-cover":
            body = self.read_body()
            os.makedirs(DATA_DIR, exist_ok=True)
            if body.get("data"):
                raw = base64.b64decode(str(body["data"]).split(",", 1)[-1])
                with open(IDLE_COVER_FILE, "wb") as f:
                    f.write(raw)
            elif os.path.exists(IDLE_COVER_FILE):
                os.remove(IDLE_COVER_FILE)
            bump()  # widgets reload their settings (and the image)
            return self.send_json({"ok": True})
        if path == "/api/warn-test":
            body = self.read_body()
            return self.send_json({"ok": show_warning(str(body.get("title") or "")[:300], str(body.get("artist") or "")[:300], True)})
        if path == "/api/lives":
            body = self.read_body()
            if body.get("seen"):
                live_log.seen()
            elif body.get("forget"):
                live_log.forget(body["forget"])
            return self.send_json({"lives": live_log.listing()})
        if path == "/api/brand-logo":
            data = self.read_body().get("data")
            if data:
                try:
                    raw = base64.b64decode(str(data).split(",", 1)[-1])
                except ValueError:
                    raw = b""
                if not is_image(raw):
                    return self.send_json({"ok": False}, 400)
                os.makedirs(DATA_DIR, exist_ok=True)
                with open(BRAND_FILE + ".tmp", "wb") as f:
                    f.write(raw)
                os.replace(BRAND_FILE + ".tmp", BRAND_FILE)
            elif os.path.exists(BRAND_FILE):
                os.remove(BRAND_FILE)
            bump()
            return self.send_json({"ok": True})
        if path == "/api/startup":
            on = bool(self.read_body().get("enabled"))
            if hooks["startup_set"]:
                hooks["startup_set"](on)
            return self.send_json({"ok": True, "startup": on})
        if path in ("/api/show", "/api/minimize", "/api/tray"):
            fn = hooks[path.rsplit("/", 1)[1]]
            if fn:
                threading.Thread(target=fn, daemon=True).start()
            return self.send_json({"ok": True})
        if path == "/api/update":
            action = self.read_body().get("action")
            if action == "check":
                updater.refresh()
            elif action == "seen":
                updater.state["done"] = False
            elif action == "later":
                updater.state["later"] = updater.state["latest"]
            elif action == "skip":
                with lock:
                    store["ui"]["skipVersion"] = updater.state["latest"] or ""
                _write_store()
            elif action == "install" and hooks["update_install"]:
                threading.Thread(target=hooks["update_install"], daemon=True).start()  # do_install sets "busy" itself
            return self.send_json(updater.info(store["ui"]))
        if path == "/api/quit":
            if hooks["quit"]:
                threading.Thread(target=hooks["quit"], daemon=True).start()
            return self.send_json({"ok": True})
        return self.send(404, b"not found", "text/plain")


def start_server():
    """Start media polling + HTTP server in background threads. Returns the server."""
    global port_moved
    load_settings()
    live_log.load()
    want = preferred_port()
    candidates = [want] if FIXED_PORT else [want] + [p for p in range(DEFAULT_PORT, DEFAULT_PORT + 40) if p != want]
    server, last_error = None, None
    for p in candidates:
        try:
            server = ExclusiveServer(("127.0.0.1", p), Handler)
            break
        except OSError as e:  # taken by another program: try the next one
            last_error = e
    if server is None:
        raise last_error
    use_port(server.server_address[1])
    if PORT != want:
        port_moved = (want, PORT)
        log(f"port {want} is used by another program; using {PORT}")
        with lock:
            store["ui"]["port"] = PORT
        _write_store()
    threading.Thread(target=lambda: asyncio.run(poll_loop()), daemon=True).start()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    start_server()
    print(f"Painel: {URL}/   Widget (OBS): {WIDGET_URL}   (Ctrl+C para parar)")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
