"""Nowbar - desktop app (settings window + tray icon).

Run:   python app.py        Build the .exe:  build.bat  (writes ..\\dist\\Nowbar-<version>.exe)
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import winreg
import zlib
from ctypes import wintypes

# Windows and our own files only: never a DLL someone left next to the .exe
if getattr(sys, "frozen", False):
    ctypes.windll.kernel32.SetDefaultDllDirectories(0x800 | 0x400)  # System32 and the folders added below
    _own_dlls = os.add_dll_directory(sys._MEIPASS)

import conta_nowbar
import installer
import server
import updater

APP_NAME = "Nowbar"  # name of the "start with Windows" registry value
OLD_APP_NAME = "NowPlayingWidget"  # the same value up to 1.1.0 (when this was 7-Widget)
WINDOW_TITLE = "Nowbar"
MB_YESNO, MB_ICONQUESTION, MB_TOPMOST, IDYES = 0x4, 0x20, 0x40000, 6
TEST_KEY = os.environ.get("NPW_RUN_KEY")  # tests: use this registry key instead of the real startup list
RUN_KEY = TEST_KEY or r"Software\Microsoft\Windows\CurrentVersion\Run"
# where Windows keeps the on/off switch of Task Manager's "Startup apps"
APPROVED_KEY = TEST_KEY + r"\Approved" if TEST_KEY else \
    r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"

window = None
tray = None
MARGIN = 24  # room for the shadow around the panel, same as --gap in settings.html
window_visible = True
_instance = {"mutex": None}

TEXTS = {
    "pt": {"moved": "A porta {old} está sendo usada por outro programa, então o widget passou a usar a porta {new}.\n\n"
                    "Copie o link de novo no painel e cole na fonte do OBS.",
           "open": "Abrir o Nowbar", "copy": "Copiar link para o OBS", "startup": "Iniciar com o Windows",
           "quit": "Encerrar", "q": "Encerrar o Nowbar?", "qD": "O OBS para de mostrar a música.", "no": "Cancelar", "x": "Fechar",
           "tray": "Continuo aqui perto do relógio, mostrando a música no OBS. Clique duas vezes no ícone para abrir.",
           "copied": "Link copiado. Cole numa fonte Navegador do OBS.",
           "upd": "Buscar atualizações",
           "upd_done": "O Nowbar foi atualizado para a {v}.",
           "upd_none": "Você já tem a versão mais nova ({v}).",
           "upd_fail": "Não deu para buscar atualizações agora. Confira a internet."},
    "en": {"moved": "Port {old} is used by another program, so the widget now uses port {new}.\n\n"
                    "Copy the link again in the panel and paste it into the OBS source.",
           "open": "Open Nowbar", "copy": "Copy link for OBS", "startup": "Start with Windows",
           "quit": "Quit", "q": "Quit Nowbar?", "qD": "OBS stops showing the music.", "no": "Cancel", "x": "Close",
           "tray": "Still running here in the tray. Double-click the icon to open the panel.",
           "copied": "Link copied. Paste it into an OBS Browser source.",
           "upd": "Check for updates",
           "upd_done": "Nowbar was updated to {v}.",
           "upd_none": "You already have the latest version ({v}).",
           "upd_fail": "Couldn't check for updates right now. Check your internet."},
}


def tr(key):
    """Text in the interface language chosen in the panel."""
    return TEXTS.get(server.store["ui"].get("lang", "pt"), TEXTS["pt"])[key]


# ---------------------------------------------------------------- one copy at a time
def _ask_running(path, post=False, timeout=1.5):
    """Request to a widget already running on this PC (same port); None if nothing answers."""
    try:
        req = urllib.request.Request(server.URL + path, data=b"{}" if post else None,
                                     method="POST" if post else "GET")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except Exception:
        return None


def single_instance():
    """One widget per port. Returns False when this copy should just exit.

    - The same .exe is already running (e.g. it started with Windows): show its panel instead.
    - A different .exe is running (folder moved, new build, older version): close it and take over.
    """
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    k32.WaitForSingleObject.restype = wintypes.DWORD
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    server.load_settings()
    server.use_port(server.preferred_port())  # where a running copy would be answering
    tag = zlib.crc32(os.path.normcase(server.DATA_DIR).encode("utf-8"))  # one copy per settings folder
    # the lock keeps its old name so Nowbar and 7-Widget (up to 1.1.0) never run together
    handle = k32.CreateMutexW(None, True, f"Local\\7-Widget-{tag}")
    already = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS: another copy owns it
    _instance["mutex"] = handle  # stays open (and owned) for the whole run
    if not already and _ask_running("/api/now") is None:
        return True  # nothing else is running
    info = None
    for _ in range(24):  # the other copy may still be starting
        info = _ask_running("/api/info")
        if info is not None or not already:
            break
        # it may also be closing (reopened right away, or after an update): the lock is ours once it's gone
        if k32.WaitForSingleObject(handle, 250) in (0, 0x80):  # WAIT_OBJECT_0, WAIT_ABANDONED
            return True
    if already and (info is None or info.get("exe") == server.INSTANCE_EXE):
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY: let it come to the front
        except Exception:
            pass
        _ask_running("/api/show", post=True)
        return False
    _ask_running("/api/quit", post=True)  # another .exe (or an older version): close it, take over
    if already and handle:
        k32.WaitForSingleObject(handle, 8000)  # returns when the old copy exits (mutex abandoned)
    end = time.time() + 6
    while time.time() < end and _ask_running("/api/now", timeout=3) is not None:
        time.sleep(0.2)
    return True


# ---------------------------------------------------------------- start with Windows
def exe_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    return f'"{pyw}" "{os.path.abspath(__file__)}"'


def _reg_get(key, name):
    """(value, type) of a value under HKEY_CURRENT_USER, or None."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, name)
    except OSError:
        return None


def _reg_delete(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass


def _turned_off(approved):
    """Was it switched off in Task Manager's list? Windows marks that with an odd first byte."""
    return bool(approved) and isinstance(approved[0], bytes) and bool(approved[0]) and bool(approved[0][0] & 1)


def startup_get():
    found = _reg_get(RUN_KEY, APP_NAME)
    return bool(found) and found[0] == exe_command() and not _turned_off(_reg_get(APPROVED_KEY, APP_NAME))


def startup_set(enabled):
    if enabled:
        if _turned_off(_reg_get(APPROVED_KEY, APP_NAME)):  # turned on here: Windows must not keep it off
            _reg_delete(APPROVED_KEY, APP_NAME)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, exe_command())
    else:
        _reg_delete(RUN_KEY, APP_NAME)
    _reg_delete(RUN_KEY, OLD_APP_NAME)  # never leave two entries
    if tray:
        tray.update_menu()


def migrate_startup():
    """Point "start with Windows" to this exe, moving the entry of 7-Widget (up to 1.1.0) to the new name."""
    if os.environ.get("NPW_DATA_DIR") and not TEST_KEY:
        return  # test copy: leave the real startup list alone
    old, new = _reg_get(RUN_KEY, OLD_APP_NAME), _reg_get(RUN_KEY, APP_NAME)
    if not old and (not new or new[0] == exe_command()):
        return  # not enabled, or already right
    try:
        approved = _reg_get(APPROVED_KEY, APP_NAME if new else OLD_APP_NAME)
        startup_set(True)
        if approved:  # turned off in Task Manager: stays off
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, APP_NAME, 0, approved[1], approved[0])
        _reg_delete(APPROVED_KEY, OLD_APP_NAME)
    except OSError:
        pass


# ---------------------------------------------------------------- window and tray
class QuitBox:
    """"Quit Nowbar?" from the tray icon: one small window in Nowbar's own look. Only its Quit button quits."""
    _open = None  # the box on screen
    _lock = threading.Lock()

    def __init__(self):
        self._window, self._ready, self._gone = None, threading.Event(), threading.Event()

    def texts(self):
        self._ready.set()
        return {"lang": "en" if server.store["ui"].get("lang") == "en" else "pt-BR", "t": tr("q"), "d": tr("qD"),
                "no": tr("no"), "yes": tr("quit"), "x": tr("x")}

    def answer(self, yes):
        if yes:
            quit_app()
        self._window.destroy()

    def _closed(self):
        self._gone.set()
        QuitBox._open = None

    @staticmethod
    def ask():
        """Runs in its own thread: the tray icon keeps answering while the box is open."""
        if not QuitBox._lock.acquire(blocking=False):
            return
        try:
            if QuitBox._open:  # already asking: bring it back to the front
                QuitBox._open._window.show()
                return
            import webview
            box = QuitBox()
            with open(os.path.join(server.ASSETS, "quit.html"), encoding="utf-8") as f:
                box._window = webview.create_window(WINDOW_TITLE + " ", html=f.read(), width=380 + 2 * MARGIN + 16, height=168 + 2 * MARGIN + 39,
                                                    resizable=False, frameless=True, easy_drag=False, transparent=True,
                                                    on_top=True, js_api=box, hidden=True)
            QuitBox._open = box
            box._window.events.closed += box._closed
            from System import Action
            box._window.native.Invoke(Action(lambda: see_through(box._window)))
            box._window.show()
            if box._ready.wait(8) or box._gone.is_set():
                return
            server.log("quit box did not open")
            box._window.destroy()
        except Exception as e:
            server.log("quit box:", repr(e))
        finally:
            QuitBox._lock.release()
        # never leave the user without a way to quit: plain Windows box
        if ctypes.windll.user32.MessageBoxW(None, tr("q") + "\n\n" + tr("qD"), WINDOW_TITLE,
                                            MB_YESNO | MB_ICONQUESTION | MB_TOPMOST) == IDYES:
            quit_app()


def quit_app():
    last = threading.Timer(3, os._exit, (0,))  # whatever hangs below, Nowbar still quits
    last.daemon = True
    last.start()
    try:
        if tray:
            tray.stop()
    finally:
        os._exit(0)


def rest_panel(on):
    """In the tray, the panel's browser stops drawing and gives memory back. Showing it again resumes it."""
    def go():
        try:
            view = window.native.browser.webview
            view.Visible = not on
            core = view.CoreWebView2
            if core:
                level = type(core.MemoryUsageTargetLevel)
                core.MemoryUsageTargetLevel = level.Low if on else level.Normal
                if on:
                    core.TrySuspendAsync()
        except Exception as e:  # an older WebView2: it only stops drawing
            server.log("panel rest:", repr(e))
    try:
        from System import Action
        window.native.Invoke(Action(go))
    except Exception as e:
        server.log("panel rest:", repr(e))


def show_window():
    global window_visible
    if window:
        rest_panel(False)
        window.show()
        window.restore()
        window_visible = True


def panel_on_screen():
    u32 = ctypes.windll.user32
    u32.FindWindowW.restype = wintypes.HWND
    u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    u32.IsIconic.argtypes = [wintypes.HWND]
    hwnd = u32.FindWindowW(None, WINDOW_TITLE)
    return window_visible and not (hwnd and u32.IsIconic(hwnd))


def hide_window():
    global window_visible
    if window:
        rest_panel(True)  # before the window hides, or the browser never hears about it
        window.hide()
        window_visible = False
        if not server.store["ui"]["trayTold"]:  # explained once; the panel's X explains it by itself
            server.store["ui"]["trayTold"] = True
            server._write_store()
            notify(tr("tray"))


def minimize_window():
    if window:
        window.minimize()


def notify(msg):
    try:
        if tray:
            tray.notify(msg, WINDOW_TITLE)
    except Exception:
        pass


def copy_link():
    subprocess.run([os.path.join(updater.SYS32, "WindowsPowerShell", "v1.0", "powershell.exe"), "-NoProfile", "-Command", f"Set-Clipboard -Value '{server.WIDGET_URL}'"],
                   creationflags=subprocess.CREATE_NO_WINDOW)
    notify(tr("copied"))


def load_icon():
    from PIL import Image
    return Image.open(os.path.join(server.ASSETS, "icon.ico"))


def run_tray():
    global tray
    import pystray
    from pystray import MenuItem as Item
    tray = pystray.Icon(APP_NAME, load_icon(), WINDOW_TITLE, menu=pystray.Menu(
        Item(lambda _: tr("open"), lambda: show_window(), default=True),
        Item(lambda _: tr("copy"), lambda: copy_link()),
        Item(lambda _: tr("startup"), lambda: startup_set(not startup_get()), checked=lambda _: startup_get()),
        Item(lambda _: tr("upd"), lambda: threading.Thread(target=check_updates_now, daemon=True).start()),
        pystray.Menu.SEPARATOR,
        Item(lambda _: tr("quit"), lambda: threading.Thread(target=QuitBox.ask, daemon=True).start()),
    ))
    tray.run()


def update_found():
    """A newer version is out: install it, or bring the panel up with its popup (Update / Later / Skip)."""
    ui = server.store["ui"]
    if updater.auto_ready(ui):
        ui["autoTried"] = updater.state["latest"]
        server._write_store()
        # comes back the way it was: a panel in the tray (or minimized) stays out of the way
        if not updater.do_install(quit_app, lambda: "--updated" + ("" if panel_on_screen() else " --hidden"), auto=True):
            return
        server.log("auto-update failed; asking instead")
    info = updater.info(ui)
    if info["prompt"]:
        show_window()


def check_updates_now():
    """Tray item: check, then show the panel (popup if there is one, version line otherwise)."""
    found = updater.refresh()
    show_window()
    if not found:
        notify(tr("upd_none").format(v=updater.VERSION) if not updater.state["error"] else tr("upd_fail"))


class BlurBehind(ctypes.Structure):
    _fields_ = [("flags", wintypes.DWORD), ("enable", wintypes.BOOL), ("region", wintypes.HANDLE), ("onmax", wintypes.BOOL)]


def see_through(window=None):
    """Per-pixel transparency for the window, so the page can draw smooth corners and a soft shadow."""
    from System.Drawing import Color
    form = (window or globals()["window"]).native
    form.BackColor = Color.Black  # black painted by GDI has alpha 0: nothing shows behind the page
    hwnd = wintypes.HWND(form.Handle.ToInt64())
    dwm, gdi = ctypes.windll.dwmapi, ctypes.windll.gdi32
    gdi.CreateRectRgn.restype = wintypes.HANDLE
    region = gdi.CreateRectRgn(0, 0, -1, -1)
    dwm.DwmEnableBlurBehindWindow(hwnd, ctypes.byref(BlurBehind(3, True, region, False)))
    gdi.DeleteObject(wintypes.HANDLE(region))
    dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(1)), 4)  # no rounding by Windows
    dwm.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(ctypes.c_int(1)), 4)  # no Mica behind



def on_closing():
    # Alt+F4 or the taskbar: same as the X, Nowbar stays in the tray.
    threading.Thread(target=hide_window, daemon=True).start()
    return False


def stay_hidden():
    """pywebview shows a transparent window when its page starts loading, even one created hidden: not that one."""
    from webview.platforms import edgechromium
    old = edgechromium.EdgeChrome.on_navigation_start

    def start(self, sender, args):
        master = self.pywebview_window is window
        if not (master and not window_visible):
            old(self, sender, args)
    edgechromium.EdgeChrome.on_navigation_start = start


def no_mica():
    from webview.platforms import winforms
    winforms.BrowserView.BrowserForm.update_title_bar_theme = lambda self: None  # it would bring Mica back


class MonitorInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("monitor", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


class Api:
    """Called from settings.html (frameless window has no native resize borders)."""
    _before = None  # place and size before filling the screen

    def account(self, name, arg=None):
        return conta_nowbar.call(name, arg)

    def get_size(self):
        return [window.width, window.height]

    def resize(self, w, h):
        window.resize(max(640 + 2 * MARGIN, int(w)), max(520 + 2 * MARGIN, int(h)))

    def toggle_max(self):
        """Fill the screen (without covering the taskbar) or go back. Returns True when filled."""
        u32 = ctypes.windll.user32
        hwnd = wintypes.HWND(window.native.Handle.ToInt64())
        if self._before:
            x, y, w, h = self._before
            self._before = None
        else:
            r, info = wintypes.RECT(), MonitorInfo()
            info.size = ctypes.sizeof(info)
            u32.GetWindowRect(hwnd, ctypes.byref(r))
            u32.MonitorFromWindow.restype = wintypes.HANDLE
            u32.GetMonitorInfoW(wintypes.HANDLE(u32.MonitorFromWindow(hwnd, 2)), ctypes.byref(info))
            self._before = (r.left, r.top, r.right - r.left, r.bottom - r.top)
            x, y = info.work.left, info.work.top
            w, h = info.work.right - x, info.work.bottom - y
        u32.SetWindowPos(hwnd, None, x, y, w, h, 0x14)  # NOZORDER | NOACTIVATE
        return self._before is not None

    def move_by(self, dx, dy):
        window.move(window.x + int(dx), window.y + int(dy))


def main():
    global window, window_visible
    updater.log = server.log
    server.load_settings()
    if "--uninstall" in sys.argv and "--quiet" in sys.argv:  # from Windows, no window; settings stay
        try:
            server.use_port(server.preferred_port())
            installer.uninstall()
            os._exit(0)
        except Exception as e:
            server.log("uninstall:", repr(e))
            os._exit(1)
    screen = installer.wanted(sys.argv)
    if screen:
        server.use_port(server.preferred_port())  # where a running copy would be answering
        no_mica()
        return installer.show(screen, see_through)
    if "--portable" in sys.argv:
        server._write_store()  # chosen once: the .exe opens straight from now on
    if not single_instance():
        return
    if "--update-test" in sys.argv:  # test the self-update without a window or popups
        updater.cleanup()
        if updater.refresh():
            print("updating to", updater.state["latest"], flush=True)
            print("error:", updater.do_install(lambda: os._exit(0)) or "none", flush=True)
        else:
            print("no update:", updater.state["latest"], updater.state["error"] or "ok", flush=True)
        os._exit(0)
    if "--headless" in sys.argv:  # server only, no window (for testing)
        server.hooks.update(quit=lambda: os._exit(0))
        server.start_server()
        threading.Event().wait()
    import webview
    migrate_startup()
    installer.refresh_entry()
    server.hooks.update(show=show_window, minimize=minimize_window, tray=hide_window,
                        quit=quit_app,
                        startup_get=startup_get, startup_set=startup_set,
                        ui_changed=lambda: tray and tray.update_menu(),
                        update_install=lambda: updater.do_install(
                            quit_app, lambda: "--updated" + ("" if panel_on_screen() else " --hidden")),
                        setup=lambda: installer.open_app(sys.executable, "--modify"),
                        setup_kind=lambda: "installed" if installer.running_installed() else "portable")
    server.start_server()
    if server.port_moved:
        old, new = server.port_moved
        threading.Thread(target=lambda: ctypes.windll.user32.MessageBoxW(
            None, tr("moved").format(old=old, new=new), WINDOW_TITLE, 0x40), daemon=True).start()
    threading.Thread(target=run_tray, daemon=True).start()
    if "--updated" in sys.argv:
        updater.state["done"] = True  # the panel says it once
        if "--hidden" in sys.argv:
            threading.Timer(4, lambda: notify(tr("upd_done").format(v=updater.VERSION))).start()
    updater.start(update_found)
    window_visible = "--hidden" not in sys.argv  # after an automatic update of a panel in the tray
    window = webview.create_window(WINDOW_TITLE, server.URL + "/?w=1", width=960 + 2 * MARGIN, height=760 + 2 * MARGIN,
                                   min_size=(640 + 2 * MARGIN, 520 + 2 * MARGIN), transparent=True,
                                   frameless=True, easy_drag=False, hidden=not window_visible, js_api=Api())
    window.events.closing += on_closing
    window.events.before_show += lambda: see_through()
    window.events.loaded += lambda: window_visible or rest_panel(True)
    no_mica()
    stay_hidden()
    conta_nowbar.start(lambda: window, see_through)
    webview.start()
    # all windows gone (should not happen: closing returns False), keep tray alive
    threading.Event().wait()


if __name__ == "__main__":
    main()
