"""Updates from GitHub, shown inside the app (no reliance on Windows notifications).

Reads the "widget" entry of the shared 7ZONE version file:
  https://raw.githubusercontent.com/nekokokutan/ae-plugins/main/version.json
  {"widget": {"version": "1.2.0", "url": ".../Nowbar-1.2.0.exe", "sha256": "...",
              "notes": "one line", "changes": {"pt": ["..."], "en": ["..."]}}}

When a newer version exists the panel opens with a popup in the middle of the window, listing what
changed: Update now / Later / Skip this version. With "Update without asking" on (Settings, the default)
it installs by itself instead. Every new version must carry a valid Ed25519 signature ("sig_key" and "sig"), or it is ignored.
Neither happens while OBS is live or recording: both wait for the end of it.
Settings always shows the version and a Check button.
"Update now" downloads the new .exe next to the running one, checks its SHA-256, swaps the
files and restarts. Only the packaged .exe updates itself; running from source opens the page.
"""
import base64
import hashlib
import json
import os
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import ed25519

# Windows tools by full path: never a file with the same name next to the .exe
SYS32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
VERSION = "1.12.0"
MANIFEST = os.environ.get("NPW_UPDATE_MANIFEST") or "https://raw.githubusercontent.com/nekokokutan/ae-plugins/main/version.json"
REPO = "https://github.com/nekokokutan/nowbar"
RELEASES = REPO + "/releases/latest"
KEY = "widget"
SITE = "https://github.com/nekokokutan/"  # updates only come from here
APPS_PAGE = "https://7zone.com.br/apps/"  # our other apps, in About
# public keys that sign the version file (k2 is the spare one); the private ones never leave the author
SIGN_KEYS = {"k1": "inTpGmg9rQP+2O+AoIX9WtU2bKcjnwO3d91axZ9A6YA=", "k2": "6D69UcqIODrF/dZGx6svUwrwQWH7P3/gP+YPQqWX/qI="}
log = print  # app.py points this to the log file
EVERY = 6 * 3600  # seconds between checks
FIRST = 20  # seconds after start

# what the panel reads through /api/update
state = {"current": VERSION, "latest": None, "url": None, "sha256": None, "checked": 0,
         "busy": False, "phase": "", "pct": 0, "error": "", "later": None, "changes": {},
         "done": False}  # done: this run started right after an update
_starting = threading.Lock()
obs = {"live": False, "at": 0.0}  # what the widget inside OBS last said (streaming or recording)


def obs_says(live):
    obs.update(live=bool(live), at=time.time())


def on_air():
    """Is OBS streaming or recording? Only trusted while the widget in OBS keeps answering."""
    return obs["live"] and time.time() - obs["at"] < 75  # a hidden widget may only get to answer once a minute


def _changes(entry):
    """{"pt": [...], "en": [...]} of the version file; the one-line "notes" when there is no list."""
    raw, out = entry.get("changes"), {}
    for lang in ("pt", "en"):
        items = raw.get(lang) if isinstance(raw, dict) else None
        if isinstance(items, list):
            out[lang] = [str(i).strip()[:160] for i in items if str(i).strip()][:8]
    if not any(out.values()) and str(entry.get("notes") or "").strip():
        out = {"pt": [str(entry["notes"]).strip()[:300]]}
    return out


def _own():
    """What this version changed, packed with it: "What's new" opens in the app even without internet."""
    try:
        with open(os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "changes.json"), encoding="utf-8") as f:
            return _changes({"changes": json.load(f)})
    except (OSError, ValueError):
        return {}


def _vt(v):
    out = []
    for p in str(v).strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out + [0] * (3 - len(out)))


OWN = _own()


def newer(remote, local=VERSION):
    return _vt(remote) > _vt(local)


def signed(entry, product=KEY, keys=None):
    """Was this entry signed by the author, exactly as it is, and does it point to the author's GitHub?"""
    try:
        version, url, sha = entry["version"], entry["url"], entry["sha256"]
        if not all(isinstance(v, str) for v in (version, url, sha)) or not url.startswith(SITE):
            return False
        text = "\n".join(("7zone-update-v1", product, version, url, sha.lower()))
        key = base64.b64decode((SIGN_KEYS if keys is None else keys)[entry["sig_key"]], validate=True)
        return ed25519.verify(key, text.encode("utf-8"), base64.b64decode(entry["sig"], validate=True))
    except (KeyError, TypeError, ValueError):
        return False


def latest(timeout=10):
    """The manifest entry for the widget, or None if it can't be read."""
    req = urllib.request.Request(MANIFEST + "?t=" + str(int(time.time())),
                                 headers={"User-Agent": "Nowbar/" + VERSION, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    entry = data.get(KEY)
    if not isinstance(entry, dict) or not entry.get("version") or not entry.get("url"):
        return None
    if newer(entry["version"]) and not signed(entry):
        log("update ignored: the signature of version", str(entry["version"])[:40], "is missing or not valid")
        return None
    return entry


def _download(url, dest, sha256, timeout=60, tick=None):
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers={"User-Agent": "Nowbar/" + VERSION})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        total, done = int(r.headers.get("Content-Length") or 0), 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            h.update(chunk)
            f.write(chunk)
            done += len(chunk)
            pct = min(100, done * 100 // total) if total else 0
            if tick:
                tick(pct)
            else:
                state["pct"] = pct
    if done < total:  # the connection dropped: not a wrong file
        raise ConnectionError("download stopped halfway")
    if h.hexdigest().lower() != (sha256 or "").lower():  # no hash = refuse
        raise ValueError("SHA-256 does not match")


def _discard(path):
    try:
        os.remove(path)
    except OSError:
        pass


def install(entry, quit_fn, args="", wait_live=False):
    """Download, verify, swap the .exe and restart. Raises on failure (nothing changed then)."""
    exe = sys.executable
    tmp = os.path.join(os.path.dirname(exe), "Nowbar.update.tmp")
    try:
        _swap(entry, exe, tmp, wait_live)
    except BaseException:
        _discard(tmp)  # nothing half done stays behind
        raise
    # start the new copy once this one has exited (it holds the single-instance lock)
    # PYINSTALLER_RESET_ENVIRONMENT: the new copy must unpack itself, not reuse this one's temp folder
    args = args() if callable(args) else args
    subprocess.Popen(f'"{SYS32}\\cmd.exe" /c {SYS32}\\ping.exe 127.0.0.1 -n 3 >nul & start "" "{exe}" {args}',
                     creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True,
                     env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
    quit_fn()


def _swap(entry, exe, tmp, wait_live):
    _download(entry["url"], tmp, entry.get("sha256", ""))
    state.update(phase="wait")
    while wait_live and on_air():  # a live started while it was downloading
        time.sleep(3)
    state.update(phase="install", pct=100)
    time.sleep(1)  # the panel shows it
    old = exe + ".old"
    try:
        if os.path.exists(old):
            os.remove(old)
    except OSError:
        pass
    os.replace(exe, old)  # Windows lets a running .exe be renamed
    try:
        os.replace(tmp, exe)
    except OSError:
        os.replace(old, exe)  # put the running one back
        raise


def cleanup():
    """Remove the previous .exe left by an update, and a download cut by closing the app."""
    if getattr(sys, "frozen", False):
        _discard(sys.executable + ".old")
        _discard(os.path.join(os.path.dirname(sys.executable), "Nowbar.update.tmp"))
    # Installers the setup downloaded into %TEMP% (installer.download): they stay there after installing.
    # Only folders older than an hour, so a setup still running is never touched.
    import glob
    import shutil
    import tempfile
    for d in glob.glob(os.path.join(tempfile.gettempdir(), "nowbar-setup-*")):
        try:
            if time.time() - os.path.getmtime(d) > 3600:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


def refresh():
    """Read the manifest into state. Returns True if a newer version exists."""
    try:
        entry = latest()
        state["error"] = "" if entry else "manifest"
    except Exception:
        entry = None
        state["error"] = "offline"
    state["checked"] = int(time.time())
    if entry:
        state.update(latest=str(entry["version"]), url=entry["url"], sha256=entry.get("sha256", ""),
                     changes=_changes(entry))
    return bool(entry) and newer(entry["version"])


def auto_ready(ui):
    """Should the version in state install by itself? On unless turned off in Settings, once per version, a skipped one never."""
    v = state["latest"]
    return bool(getattr(sys, "frozen", False) and ui.get("autoUpdates", True) and v and newer(v) and state["sha256"]
                and v not in (ui.get("skipVersion"), ui.get("autoTried")))


def info(ui):
    """Payload for the panel."""
    skipped = ui.get("skipVersion", "")
    avail = bool(state["latest"]) and newer(state["latest"])
    prompt = avail and state["latest"] != skipped and state["latest"] != state["later"] and not state["busy"] \
        and not auto_ready(ui) and not on_air()
    return {**state, "own": OWN, "available": avail, "skipped": skipped, "prompt": prompt, "auto": bool(ui.get("autoUpdates", True)),
            "live": on_air()}


def do_install(quit_fn, args="", auto=False):
    """Install the version in state (panel's button, or auto). Returns an error code or ''."""
    with _starting:  # a double click must not start two downloads
        if state["busy"] or not state["latest"] or not newer(state["latest"]):
            return "nothing"
        frozen = getattr(sys, "frozen", False)
        if frozen:
            state.update(busy=True, phase="download", pct=0, error="")
    if not frozen:
        webbrowser.open(RELEASES)
        return ""
    try:
        install({"url": state["url"], "sha256": state["sha256"]}, quit_fn, args, wait_live=not on_air())
        return ""
    except Exception as e:
        # why it failed, for the panel: no connection, wrong file, or no room/permission to write
        kind = "hash" if isinstance(e, ValueError) else "write" if isinstance(e, OSError) and not isinstance(
            e, urllib.error.URLError) and not isinstance(e, (ConnectionError, TimeoutError, ssl.SSLError)) else "net"
        state.update(busy=False, phase="", error="install", why=kind)
        return "install"


def start(on_new):
    """Background checks: shortly after start, then every few hours. on_new() when a newer one shows up."""
    cleanup()

    def loop():
        time.sleep(FIRST)
        while True:
            if refresh():
                while on_air():  # never in the middle of a live or a recording
                    time.sleep(15)
                on_new()
            time.sleep(EVERY)

    threading.Thread(target=loop, daemon=True).start()
