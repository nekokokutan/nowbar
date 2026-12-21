"""Updates from GitHub, shown inside the app (no reliance on Windows notifications).

Reads the "widget" entry of the shared 7ZONE version file:
  https://raw.githubusercontent.com/nekokokutan/ae-plugins/main/version.json
  {"widget": {"version": "1.1.0", "url": ".../7-Widget-1.1.0.exe", "sha256": "..."}}

When a newer version exists the panel opens with its own popup: Update now / Later /
Skip this version. The Advanced tab always shows the version and a Check button.
"Update now" downloads the new .exe next to the running one, checks its SHA-256, swaps the
files and restarts. Only the packaged .exe updates itself; running from source opens the page.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser

VERSION = "1.1.0"
MANIFEST = os.environ.get("NPW_UPDATE_MANIFEST") or "https://raw.githubusercontent.com/nekokokutan/ae-plugins/main/version.json"
RELEASES = "https://github.com/nekokokutan/7-widget/releases/latest"
KEY = "widget"
EVERY = 6 * 3600  # seconds between checks
FIRST = 20  # seconds after start

# what the panel reads through /api/update
state = {"current": VERSION, "latest": None, "url": None, "sha256": None, "checked": 0,
         "busy": False, "phase": "", "error": "", "later": None}


def _vt(v):
    out = []
    for p in str(v).strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        out.append(int(digits) if digits else 0)
    return tuple(out + [0] * (3 - len(out)))


def newer(remote, local=VERSION):
    return _vt(remote) > _vt(local)


def latest(timeout=10):
    """The manifest entry for the widget, or None if it can't be read."""
    req = urllib.request.Request(MANIFEST + "?t=" + str(int(time.time())),
                                 headers={"User-Agent": "7-Widget/" + VERSION, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    entry = data.get(KEY)
    if not isinstance(entry, dict) or not entry.get("version") or not entry.get("url"):
        return None
    return entry


def _download(url, dest, sha256, timeout=60):
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers={"User-Agent": "7-Widget/" + VERSION})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest().lower() != (sha256 or "").lower():  # no hash = refuse
        os.remove(dest)
        raise ValueError("SHA-256 does not match")


def install(entry, quit_fn):
    """Download, verify, swap the .exe and restart. Raises on failure (nothing changed then)."""
    exe = sys.executable
    folder = os.path.dirname(exe)
    tmp = os.path.join(folder, "7-Widget.update.tmp")
    try:
        _download(entry["url"], tmp, entry.get("sha256", ""))
    except PermissionError:
        tmp = os.path.join(tempfile.gettempdir(), "7-Widget.update.tmp")
        _download(entry["url"], tmp, entry.get("sha256", ""))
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
    # start the new copy once this one has exited (it holds the single-instance lock)
    # PYINSTALLER_RESET_ENVIRONMENT: the new copy must unpack itself, not reuse this one's temp folder
    subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 3 >nul & start "" "{exe}"',
                     creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True,
                     env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
    quit_fn()


def cleanup():
    """Remove the previous .exe left by an update."""
    if getattr(sys, "frozen", False):
        try:
            os.remove(sys.executable + ".old")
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
        state.update(latest=str(entry["version"]), url=entry["url"], sha256=entry.get("sha256", ""))
    return bool(entry) and newer(entry["version"])


def info(skipped=""):
    """Payload for the panel."""
    avail = bool(state["latest"]) and newer(state["latest"])
    prompt = avail and state["latest"] != skipped and state["latest"] != state["later"] and not state["busy"]
    return {**state, "available": avail, "skipped": skipped, "prompt": prompt}


def do_install(quit_fn):
    """Install the version in state (from the panel's button). Returns an error code or ''."""
    if state["busy"] or not state["latest"] or not newer(state["latest"]):
        return "nothing"
    if not getattr(sys, "frozen", False):
        webbrowser.open(RELEASES)
        return ""
    state.update(busy=True, phase="download", error="")
    try:
        install({"url": state["url"], "sha256": state["sha256"]}, quit_fn)
        return ""
    except Exception:
        state.update(busy=False, phase="", error="install")
        webbrowser.open(RELEASES)
        return "install"


def start(on_new):
    """Background checks: shortly after start, then every few hours. on_new() when a newer one shows up."""
    cleanup()

    def loop():
        time.sleep(FIRST)
        while True:
            if refresh():
                on_new()
            time.sleep(EVERY)

    threading.Thread(target=loop, daemon=True).start()
