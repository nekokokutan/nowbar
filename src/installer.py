"""Install, repair, clean install and uninstall, inside the same .exe (no separate installer, no administrator).

Installs to %LOCALAPPDATA%\\Programs\\Nowbar, with a Start menu shortcut and an entry in Windows' "Installed apps".
Nothing here deletes by pattern or by folder tree: only the fixed lists below, one file at a time,
and a folder goes only when it ends up empty.
"""
import errno
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import winreg

import server
import updater

NAME = "Nowbar"
TEST_KEY = os.environ.get("NPW_RUN_KEY")
PROGRAMS = os.environ.get("NPW_PROGRAMS_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")
FOLDER = os.path.join(PROGRAMS, NAME)
EXE = os.path.join(FOLDER, "Nowbar.exe")
MENU = os.environ.get("NPW_MENU_DIR") or os.path.join(
    os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs")
SHORTCUT = os.path.join(MENU, "Nowbar.lnk")
UNINSTALL_KEY = TEST_KEY + r"\Uninstall" if TEST_KEY else \
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Nowbar"

PROGRAM_FILES = ("Nowbar.exe.old", "Nowbar.update.tmp", "Nowbar.new.tmp")
DATA_FILES = ("settings.json", "settings.json.tmp", "settings.json.bad", "log.txt", "idle-cover.bin", "brand.bin", "lives.json", "lives.json.tmp", "now_playing.txt",
              "cover.png", "cover.png.tmp")


class Problem(Exception):
    """Carries a code the page turns into text: Open, Live, Busy, Disk, Net, Sign or Other."""


def _why(e):
    """The code for a file that could not be written or removed."""
    if e.errno == errno.ENOSPC or getattr(e, "winerror", 0) in (39, 112):
        return "Disk"
    return "Busy" if isinstance(e, PermissionError) or getattr(e, "winerror", 0) in (32, 33) else "Other"


def _quiet(step, pct=None):
    """Progress, when nobody is watching."""


# ---------------------------------------------------------------- state
def _same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def running_installed():
    return _same(sys.executable, EXE)


def is_installed():
    return os.path.isfile(EXE)


def installed_version():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
            return str(winreg.QueryValueEx(k, "DisplayVersion")[0])
    except OSError:
        return ""


# ---------------------------------------------------------------- the copy that is open
def _call(path, post=False, timeout=2):
    try:
        req = urllib.request.Request(server.URL + path, data=b"{}" if post else None, method="POST" if post else "GET")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except Exception:
        return None


def is_open():
    return (_call("/api/info") or {}).get("app") == NAME


def close_running():
    """Close the Nowbar that is open. Refuses while OBS is live or recording."""
    info = _call("/api/info")
    if not info or info.get("app") != NAME:
        return
    if (_call("/api/update") or {}).get("live"):
        raise Problem("Live")
    _call("/api/quit", post=True)
    end = time.time() + 12
    while _call("/api/info", timeout=0.5) is not None:
        if time.time() > end:
            raise Problem("Open")
        time.sleep(0.25)
    time.sleep(1)  # Windows lets go of the .exe a moment later


# ---------------------------------------------------------------- careful deletion
def _plain_dir(path, parent, name):
    """The folder exists, is exactly parent\\name, and is not a link to somewhere else."""
    if not parent or not os.path.isabs(path) or not _same(path, os.path.join(parent, name)):
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISDIR(st.st_mode) and not st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT


def _patient(do, *paths):
    """An antivirus or a busy PC can hold a file for a moment: tries for 5 seconds before giving up."""
    for _ in range(20):
        try:
            return do(*paths)
        except PermissionError:
            time.sleep(.25)
    return do(*paths)


def _remove_files(folder, names):
    for n in names:
        p = os.path.join(folder, n)
        try:
            if stat.S_ISREG(os.lstat(p).st_mode):
                _patient(os.remove, p)
        except FileNotFoundError:
            pass
        except OSError as e:
            raise Problem(_why(e)) from e
    try:
        os.rmdir(folder)  # only works on an empty folder
    except OSError:
        pass


def remove_data():
    folder = server.DATA_DIR
    if _plain_dir(folder, os.path.dirname(folder), "NowPlayingWidget"):
        _remove_files(folder, DATA_FILES)


def _delete_value(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass


def remove_startup():
    run = TEST_KEY or r"Software\Microsoft\Windows\CurrentVersion\Run"
    approved = TEST_KEY + r"\Approved" if TEST_KEY else \
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
    for name in (NAME, "NowPlayingWidget"):
        _delete_value(run, name)
        _delete_value(approved, name)


# ---------------------------------------------------------------- actions
def register():
    """Entry in "Installed apps"."""
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        for name, value in {
            "DisplayName": NAME, "DisplayVersion": updater.VERSION, "Publisher": "7ZONE", "DisplayIcon": EXE,
            "InstallLocation": FOLDER, "URLInfoAbout": updater.REPO, "UninstallString": f'"{EXE}" --uninstall',
            "ModifyPath": f'"{EXE}" --modify', "QuietUninstallString": f'"{EXE}" --uninstall --quiet',
        }.items():
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, os.path.getsize(EXE) // 1024)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)  # repair is inside Modify


def refresh_entry():
    """After an update from inside the app, keep the version shown by Windows right."""
    if getattr(sys, "frozen", False) and running_installed() and installed_version() not in ("", updater.VERSION):
        try:
            register()
        except OSError:
            pass


def make_shortcut():
    import comtypes.client
    from comtypes.persist import IPersistFile
    from comtypes.shelllink import IShellLinkW, ShellLink
    comtypes.CoInitialize()
    os.makedirs(MENU, exist_ok=True)
    # not WScript.Shell: it fails when the user name has letters outside the Windows code page
    link = comtypes.client.CreateObject(ShellLink, interface=IShellLinkW)
    link.SetPath(EXE)
    link.SetWorkingDirectory(FOLDER)
    link.SetDescription(NAME)
    link.QueryInterface(IPersistFile).Save(SHORTCUT, True)


def save_language(lang):
    """The language picked in the installer. On a first install the card in OBS starts in it too."""
    if lang not in ("pt", "en"):
        return
    try:
        with open(server.SETTINGS_FILE, encoding="utf-8") as f:
            saved = json.load(f)
        saved.setdefault("ui", {})["lang"] = lang
    except FileNotFoundError:
        saved = {"version": 2, "ui": {"lang": lang}, "profiles": {server.MAIN_PROFILE: {"lang": lang}}}
    except Exception as e:  # damaged: the app deals with it, and keeps a copy
        return server.log("language not saved:", repr(e))
    os.makedirs(server.DATA_DIR, exist_ok=True)
    tmp = server.SETTINGS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(saved, f, ensure_ascii=False, indent=1)
    os.replace(tmp, server.SETTINGS_FILE)


def _copy(src, dst, say):
    total, done = os.path.getsize(src), 0
    if shutil.disk_usage(os.path.dirname(dst)).free < total + (16 << 20):
        raise Problem("Disk")
    with open(src, "rb") as a, open(dst, "wb") as b:
        while chunk := a.read(1 << 20):
            b.write(chunk)
            done += len(chunk)
            say("Copy", done * 100 // total)


def install(clean=False, say=_quiet):
    say("Close")
    close_running()
    if not running_installed():
        os.makedirs(FOLDER, exist_ok=True)
        if not _plain_dir(FOLDER, PROGRAMS, NAME):
            raise Problem("Other")
        tmp, old = os.path.join(FOLDER, "Nowbar.new.tmp"), EXE + ".old"
        try:
            _copy(sys.executable, tmp, say)
            if os.path.exists(EXE):
                if os.path.exists(old):
                    os.remove(old)
                os.replace(EXE, old)
            try:
                os.replace(tmp, EXE)
            except OSError:
                if os.path.exists(old):
                    os.replace(old, EXE)  # the previous version stays
                raise
        except (OSError, Problem) as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise e if isinstance(e, Problem) else Problem(_why(e)) from e
    if clean:  # only after the program is in place
        say("Erase")
        remove_data()
        remove_startup()
    try:
        register()
    except OSError as e:  # the program is in place and works: Windows' list is written again on the next start
        server.log("installed apps:", repr(e))
    try:
        make_shortcut()
    except Exception as e:
        server.log("shortcut:", repr(e))
    return True


def uninstall(data=False, say=_quiet):
    os.chdir(tempfile.gettempdir())  # Windows doesn't delete a folder some program is working in
    say("Close")
    close_running()
    say("Remove")
    trash = None
    if _plain_dir(FOLDER, PROGRAMS, NAME):
        _remove_files(FOLDER, PROGRAM_FILES)
        if os.path.exists(EXE):
            if running_installed():  # a running .exe can be moved, not deleted
                name = f"nowbar-removed-{os.getpid()}.exe"
                trash = os.path.join(tempfile.gettempdir(), name)
                try:
                    try:
                        _patient(os.replace, EXE, trash)
                    except OSError:  # the temporary folder is on another drive
                        trash = os.path.join(PROGRAMS, name)
                        os.replace(EXE, trash)
                except OSError as e:
                    raise Problem(_why(e)) from e
            else:
                _remove_files(FOLDER, ("Nowbar.exe",))
        _remove_files(FOLDER, ())  # the folder itself, if nothing else is in it
    if trash:  # goes once this process has closed: tries for up to 15 minutes
        subprocess.Popen(f'"{updater.SYS32}\\cmd.exe" /c for /l %i in (1,1,300) do @if exist "{trash}" ({updater.SYS32}\\ping.exe 127.0.0.1 -n 4 >nul & del /q "{trash}" 2>nul)',
                         creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        os.remove(SHORTCUT)
    except OSError:
        pass
    remove_startup()
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass
    if data:
        say("Erase")
        remove_data()
    return True


class Stopped(Exception):
    """The person cancelled the download."""


def download(entry, say, stop):
    """Bring the installer of a newer version. It only opens after the signature (updater.latest) and the SHA-256 are checked."""
    say("Down", 0)
    path = os.path.join(tempfile.mkdtemp(prefix="nowbar-setup-"), f"Nowbar-{re.sub(r'[^0-9.]', '', str(entry['version']))}.exe")

    def tick(pct):
        if stop.is_set():
            raise Stopped
        say("Check" if pct >= 100 else "Down", None if pct >= 100 else pct)
    try:
        updater._download(entry["url"], path, entry.get("sha256", ""), tick=tick)
        return path
    except BaseException as e:
        updater._discard(path)
        try:
            os.rmdir(os.path.dirname(path))
        except OSError:
            pass
        if isinstance(e, ValueError):
            raise Problem("Sign") from e
        if isinstance(e, OSError):  # connection errors are OSError too
            raise Problem("Disk" if _why(e) == "Disk" else "Net") from e
        raise


def open_app(exe, args=""):
    subprocess.Popen(f'"{exe}" {args}'.strip(), close_fds=True, cwd=tempfile.gettempdir(), env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))


# ---------------------------------------------------------------- the window
def wanted(argv):
    """Which screen this run should open: install, manage, uninstall, or None for the app itself."""
    if not getattr(sys, "frozen", False):
        return next((m for m in ("install", "manage", "uninstall") if "--screen=" + m in argv), None)
    if "--uninstall" in argv:
        return "uninstall"
    if "--modify" in argv or "--install" in argv:
        return "manage" if is_installed() else "install"
    if argv[1:] or running_installed():
        return None
    if is_installed():
        return "manage"  # a downloaded .exe opened with Nowbar already installed
    # first contact: a downloaded file and no settings yet. Whoever already uses the single .exe keeps using it.
    return None if os.path.exists(server.SETTINGS_FILE) else "install"


class Api:
    """What the installer page (setup/setup.js, the same in every 7ZONE app) asks for."""

    def __init__(self, screen):
        self.screen, self._window, self._lang = screen, None, server.store["ui"]["lang"]
        self._entry, self._stop, self._last = None, threading.Event(), ("", 0)
        if screen != "uninstall":
            threading.Thread(target=self._look, daemon=True).start()

    def _look(self):
        """Is there a newer version? Without internet, or after 6 seconds, the installer goes on and says nothing."""
        try:
            entry = updater.latest(timeout=6)
        except Exception:
            return
        if entry and updater.newer(entry["version"]):
            self._entry = entry

    def info(self):
        return {"screen": self.screen, "version": updater.VERSION, "installed": installed_version(), "newer": self.newer(),
                "lang": "pt" if self._lang == "pt" else "en"}

    def newer(self):
        return str(self._entry["version"]) if self._entry else ""

    def isOpen(self):
        return is_open()

    def _say(self, step, pct=None):
        if (step, pct) != self._last:
            self._last = (step, pct)
            self._window.evaluate_js("setup.state(%s)" % json.dumps({"step": step} if pct is None else {"step": step, "pct": pct}))

    def run(self, action, options=None):
        """lang comes only when it was asked, or to keep it in a clean install."""
        options, start, error, path = options or {}, time.time(), "", ""
        self._stop.clear()
        stop = self._stop = threading.Event()
        try:
            if action == "download":
                path = download(self._entry, self._say, stop)
            elif action == "uninstall":
                uninstall(bool(options.get("data")), self._say)
            elif action in ("install", "repair", "clean"):
                install(action == "clean", self._say)
                save_language(options.get("lang"))
            else:
                error = "Other"
        except Stopped:
            return
        except Problem as e:
            error = str(e)
        except Exception as e:
            server.log("installer:", repr(e))
            error = "Other"
        time.sleep(max(0, .9 - (time.time() - start)))  # too fast to read looks like a glitch
        if stop.is_set():
            return updater._discard(path)
        if path:
            open_app(path, "--install")
            return self.close()
        self._window.evaluate_js("setup.finish(%s)" % json.dumps(error))
        if not error and action != "uninstall":
            time.sleep(1.1)
            open_app(EXE)
            self.close()

    def cancel(self):
        self._stop.set()

    def extra(self, lang=""):
        """Use without installing."""
        save_language(lang)
        open_app(sys.executable, "--portable")
        self.close()

    def minimize(self):
        self._window.minimize()

    def close(self):
        os._exit(0)


def page():
    """setup/ in one piece: the window has no folder of its own to load files from."""
    import base64

    def text(name):
        with open(os.path.join(server.ASSETS, "setup", name), encoding="utf-8") as f:
            return f.read()
    with open(os.path.join(server.ASSETS, "icon.ico"), "rb") as f:
        icon = "data:image/x-icon;base64," + base64.b64encode(f.read()).decode()
    html = text("setup.html").replace("{{CSS}}", text("setup.css")).replace("{{ICON}}", icon)
    return html.replace("{{JS}}", text("apps.js") + text("setup.js"))


def show(screen, see_through):
    import webview
    api = Api(screen)
    # 560 x 460, plus 24 on each side for the shadow, plus the frame pywebview takes off
    win = webview.create_window("Nowbar", html=page(), width=560 + 48 + 16, height=460 + 48 + 39, resizable=False,
                                frameless=True, easy_drag=False, transparent=True, js_api=api)
    api._window = win  # private: pywebview walks every public attribute of the api
    win.events.before_show += lambda: see_through(win)
    webview.start()
