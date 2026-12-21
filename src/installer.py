"""Install, repair, clean install and uninstall, inside the same .exe (no separate installer, no administrator).

Installs to %LOCALAPPDATA%\\Programs\\Nowbar, with a Start menu shortcut and an entry in Windows' "Installed apps".
Nothing here deletes by pattern or by folder tree: only the fixed lists below, one file at a time,
and a folder goes only when it ends up empty.
"""
import ctypes
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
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
DATA_FILES = ("settings.json", "settings.json.tmp", "settings.json.bad", "log.txt", "idle-cover.bin", "now_playing.txt",
              "cover.png", "cover.png.tmp")


class Problem(Exception):
    """Carries a code the page turns into text."""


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


def close_running():
    """Close the Nowbar that is open. Refuses while OBS is live or recording."""
    info = _call("/api/info")
    if not info or info.get("app") != NAME:
        return
    if (_call("/api/update") or {}).get("live"):
        raise Problem("live")
    _call("/api/quit", post=True)
    end = time.time() + 12
    while _call("/api/info", timeout=0.5) is not None:
        if time.time() > end:
            raise Problem("open")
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


def _remove_files(folder, names):
    for n in names:
        p = os.path.join(folder, n)
        try:
            if stat.S_ISREG(os.lstat(p).st_mode):
                os.remove(p)
        except FileNotFoundError:
            pass
        except OSError as e:
            raise Problem("busy") from e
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


def install(clean=False):
    close_running()
    if not running_installed():
        os.makedirs(FOLDER, exist_ok=True)
        if not _plain_dir(FOLDER, PROGRAMS, NAME):
            raise Problem("folder")
        tmp, old = os.path.join(FOLDER, "Nowbar.new.tmp"), EXE + ".old"
        try:
            shutil.copyfile(sys.executable, tmp)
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
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise Problem("copy") from e
    if clean:  # only after the program is in place
        remove_data()
        remove_startup()
    register()
    try:
        make_shortcut()
    except Exception as e:
        server.log("shortcut:", repr(e))
    return True


def uninstall(data=False):
    os.chdir(tempfile.gettempdir())  # Windows doesn't delete a folder some program is working in
    close_running()
    trash = None
    if _plain_dir(FOLDER, PROGRAMS, NAME):
        _remove_files(FOLDER, PROGRAM_FILES)
        if os.path.exists(EXE):
            if running_installed():  # a running .exe can be moved, not deleted
                name = f"nowbar-removed-{os.getpid()}.exe"
                trash = os.path.join(tempfile.gettempdir(), name)
                try:
                    try:
                        os.replace(EXE, trash)
                    except OSError:  # the temporary folder is on another drive
                        trash = os.path.join(PROGRAMS, name)
                        os.replace(EXE, trash)
                except OSError as e:
                    raise Problem("busy") from e
            else:
                _remove_files(FOLDER, ("Nowbar.exe",))
        _remove_files(FOLDER, ())  # the folder itself, if nothing else is in it
    if trash:  # goes once this process has closed: tries for up to 15 minutes
        subprocess.Popen(f'cmd /c for /l %i in (1,1,300) do @if exist "{trash}" (ping 127.0.0.1 -n 4 >nul & del /q "{trash}" 2>nul)',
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
        remove_data()
    return True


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
    def __init__(self, screen):
        self.screen, self._window, self.lang = screen, None, server.store["ui"]["lang"]

    def info(self):
        have = installed_version()
        return {"screen": self.screen, "version": updater.VERSION, "installed": have,
                "update": bool(have) and updater.newer(updater.VERSION, have),
                "older": bool(have) and updater.newer(have, updater.VERSION), "lang": "pt" if self.lang == "pt" else "en"}

    def run(self, action, data=False, lang=""):
        """Returns "" or an error code. lang: only when it was asked, or to keep it in a clean install."""
        try:
            if action in ("install", "clean"):
                install(clean=action == "clean")
                save_language(lang)
            elif action == "uninstall":
                uninstall(bool(data))
            return ""
        except Problem as e:
            return str(e)
        except Exception as e:
            server.log("installer:", repr(e))
            return "other"

    def open(self, portable=False, lang=""):
        save_language(lang)
        open_app(sys.executable if portable else EXE, "--portable" if portable else "")
        self.close()

    def minimize(self):
        self._window.minimize()

    def close(self):
        os._exit(0)


def show(screen, see_through):
    import base64

    import webview
    with open(os.path.join(server.ASSETS, "setup.html"), encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(server.ASSETS, "icon.ico"), "rb") as f:
        html = html.replace("{{ICON}}", "data:image/x-icon;base64," + base64.b64encode(f.read()).decode())
    api = Api(screen)
    win = webview.create_window("Nowbar", html=html, width=520 + 48 + 16, height=410 + 48 + 39, resizable=False,
                                frameless=True, easy_drag=False, transparent=True, js_api=api)
    api._window = win  # private: pywebview walks every public attribute of the api
    win.events.before_show += lambda: see_through(win)
    webview.start()
