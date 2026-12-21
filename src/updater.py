"""Updates from GitHub.

Reads the "widget" entry of the shared 7ZONE version file:
  https://raw.githubusercontent.com/nekokokutan/ae-plugins/main/version.json
  {"widget": {"version": "1.1.0", "url": ".../7-Widget-1.1.0.exe", "sha256": "..."}}

When a newer version exists, asks once (popup). On "yes" it downloads the new .exe next to
the running one, checks its SHA-256, swaps the files and restarts. Only the packaged .exe
updates itself; running from source just reports.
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

_state = {"asked": None, "busy": False}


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
    if sha256 and h.hexdigest().lower() != sha256.lower():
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
        # folder not writable (e.g. Program Files): download to Temp and swap from there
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
    subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 3 >nul & start "" "{exe}"',
                     creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS, close_fds=True)
    quit_fn()


def cleanup():
    """Remove the previous .exe left by an update."""
    if getattr(sys, "frozen", False):
        try:
            os.remove(sys.executable + ".old")
        except OSError:
            pass


def check(ask, notify, quit_fn, tr, manual=False):
    """One check. ask(text)->bool shows a Yes/No popup; notify(text) a tray balloon."""
    if _state["busy"]:
        return
    _state["busy"] = True
    try:
        try:
            entry = latest()
        except Exception:
            entry = None
        if not entry:
            if manual:
                notify(tr("upd_fail"))
            return
        if not newer(entry["version"]):
            if manual:
                notify(tr("upd_none").format(v=VERSION))
            return
        if not manual and _state["asked"] == entry["version"]:
            return  # already asked about this one in this run
        _state["asked"] = entry["version"]
        if not ask(tr("upd_ask").format(new=entry["version"], cur=VERSION)):
            return
        if not getattr(sys, "frozen", False):
            webbrowser.open(RELEASES)
            return
        notify(tr("upd_getting").format(v=entry["version"]))
        try:
            install(entry, quit_fn)
        except Exception:
            notify(tr("upd_fail"))
            webbrowser.open(RELEASES)
    finally:
        _state["busy"] = False


def start(ask, notify, quit_fn, tr):
    """Background checks: shortly after start, then every few hours."""
    cleanup()

    def loop():
        time.sleep(FIRST)
        while True:
            check(ask, notify, quit_fn, tr)
            time.sleep(EVERY)

    threading.Thread(target=loop, daemon=True).start()
