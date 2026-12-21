"""7-Widget - desktop app (settings window + tray icon).

Run:   python app.py        Build the .exe:  build.bat  (writes ..\\7-Widget.exe)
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

import server
import updater

APP_NAME = "NowPlayingWidget"  # name of the "start with Windows" registry value (kept for older installs)
WINDOW_TITLE = "7-Widget"
MB_YESNO, MB_ICONQUESTION, MB_ICONWARNING, MB_DEFBUTTON2, IDYES = 0x4, 0x20, 0x30, 0x100, 6
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

window = None
tray = None
window_visible = True
_instance = {"mutex": None}

TEXTS = {
    "pt": {"moved": "A porta {old} está sendo usada por outro programa, então o widget passou a usar a porta {new}.\n\n"
                    "Copie o link de novo no painel e cole na fonte do OBS.",
           "open": "Abrir painel", "copy": "Copiar link do widget", "startup": "Iniciar com o Windows",
           "quit": "Encerrar", "q1": "Encerrar o 7-Widget?\n\nO OBS vai parar de mostrar a música.",
           "q2": "Tem certeza? Esta é a segunda confirmação.",
           "tray": "Continuo rodando aqui na bandeja. Clique duas vezes no ícone para abrir o painel.",
           "copied": "Link copiado! Cole numa fonte Navegador do OBS.",
           "upd": "Procurar atualização",
           "upd_none": "Você já tem a versão mais nova ({v}).",
           "upd_fail": "Não deu para procurar atualização agora. Confira a internet."},
    "en": {"moved": "Port {old} is used by another program, so the widget now uses port {new}.\n\n"
                    "Copy the link again in the panel and paste it into the OBS source.",
           "open": "Open panel", "copy": "Copy widget link", "startup": "Start with Windows",
           "quit": "Quit", "q1": "Quit 7-Widget?\n\nOBS will stop showing the music.",
           "q2": "Are you sure? This is the second confirmation.",
           "tray": "Still running here in the tray. Double-click the icon to open the panel.",
           "copied": "Link copied! Paste it into an OBS Browser source.",
           "upd": "Check for updates",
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
    handle = k32.CreateMutexW(None, True, f"Local\\7-Widget-{tag}")
    already = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS: another 7-Widget owns it
    _instance["mutex"] = handle  # stays open (and owned) for the whole run
    if not already and _ask_running("/api/now") is None:
        return True  # nothing else is running
    info = None
    for _ in range(24):  # the other copy may still be starting
        info = _ask_running("/api/info")
        if info is not None or not already:
            break
        time.sleep(0.25)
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
    while time.time() < end and _ask_running("/api/now", timeout=0.5) is not None:
        time.sleep(0.2)
    return True


# ---------------------------------------------------------------- start with Windows
def exe_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    return f'"{pyw}" "{os.path.abspath(__file__)}"'


def startup_get():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return winreg.QueryValueEx(k, APP_NAME)[0] == exe_command()
    except OSError:
        return False


def startup_set(enabled):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, exe_command())
        else:
            try:
                winreg.DeleteValue(k, APP_NAME)
            except FileNotFoundError:
                pass
    if tray:
        tray.update_menu()


def migrate_startup():
    """If "start with Windows" points to an older/moved exe, point it to this one."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            current = winreg.QueryValueEx(k, APP_NAME)[0]
    except OSError:
        return  # not enabled
    if current != exe_command():
        try:
            startup_set(True)
        except OSError:
            pass


# ---------------------------------------------------------------- window and tray
def ask(text, title=WINDOW_TITLE, icon=MB_ICONQUESTION):
    return ctypes.windll.user32.MessageBoxW(None, text, title, MB_YESNO | icon | MB_DEFBUTTON2) == IDYES


def confirm_quit():
    """Two confirmations before the widget really closes."""
    return ask(tr("q1")) and ask(tr("q2"), icon=MB_ICONWARNING)


def quit_app(confirm=True):
    if confirm and not confirm_quit():
        return
    try:
        if tray:
            tray.stop()
    finally:
        os._exit(0)


def show_window():
    global window_visible
    if window:
        window.show()
        window.restore()
        window_visible = True


def hide_window():
    global window_visible
    if window:
        window.hide()
        window_visible = False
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
    subprocess.run(["powershell", "-NoProfile", "-Command", f"Set-Clipboard -Value '{server.WIDGET_URL}'"],
                   creationflags=subprocess.CREATE_NO_WINDOW)
    notify(tr("copied"))


def make_icon_image():
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, 62, 62), 16, fill=(30, 30, 30), outline=(70, 70, 70), width=2)
    d.ellipse((14, 36, 30, 50), fill="white")
    d.ellipse((36, 30, 52, 44), fill="white")
    d.rectangle((27, 14, 31, 43), fill="white")
    d.rectangle((49, 10, 53, 37), fill="white")
    d.polygon([(27, 14), (53, 10), (53, 18), (27, 22)], fill="white")
    return img


def run_tray():
    global tray
    import pystray
    from pystray import MenuItem as Item
    tray = pystray.Icon(APP_NAME, make_icon_image(), WINDOW_TITLE, menu=pystray.Menu(
        Item(lambda _: tr("open"), lambda: show_window(), default=True),
        Item(lambda _: tr("copy"), lambda: copy_link()),
        Item(lambda _: tr("startup"), lambda: startup_set(not startup_get()), checked=lambda _: startup_get()),
        Item(lambda _: tr("upd"), lambda: threading.Thread(target=check_updates_now, daemon=True).start()),
        pystray.Menu.SEPARATOR,
        Item(lambda _: tr("quit"), lambda: quit_app()),
    ))
    tray.run()


def update_found():
    """A newer version is out: bring the panel up; it shows its own popup (Update / Later / Skip)."""
    info = updater.info(server.store["ui"].get("skipVersion", ""))
    if info["prompt"]:
        show_window()


def check_updates_now():
    """Tray item: check, then show the panel (popup if there is one, version line otherwise)."""
    found = updater.refresh()
    show_window()
    if not found:
        notify(tr("upd_none").format(v=updater.VERSION) if not updater.state["error"] else tr("upd_fail"))


def on_closing():
    # X button: only closes after the double confirmation; otherwise keeps running.
    if confirm_quit():
        quit_app(confirm=False)
    return False


class Api:
    """Called from settings.html (frameless window has no native resize borders)."""

    def get_size(self):
        return [window.width, window.height]

    def resize(self, w, h):
        window.resize(max(640, int(w)), max(420, int(h)))

    def move_by(self, dx, dy):
        window.move(window.x + int(dx), window.y + int(dy))


def main():
    global window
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
    server.hooks.update(show=show_window, minimize=minimize_window, tray=hide_window,
                        quit=lambda: quit_app(confirm=False),
                        startup_get=startup_get, startup_set=startup_set,
                        ui_changed=lambda: tray and tray.update_menu(),
                        update_install=lambda: updater.do_install(lambda: quit_app(confirm=False)))
    server.start_server()
    if server.port_moved:
        old, new = server.port_moved
        threading.Thread(target=lambda: ctypes.windll.user32.MessageBoxW(
            None, tr("moved").format(old=old, new=new), WINDOW_TITLE, 0x40), daemon=True).start()
    threading.Thread(target=run_tray, daemon=True).start()
    updater.start(update_found)
    window = webview.create_window(WINDOW_TITLE, server.URL + "/", width=800, height=760, min_size=(660, 460),
                                   frameless=True, easy_drag=False, background_color="#161616", js_api=Api())
    window.events.closing += on_closing
    webview.start()
    # all windows gone (should not happen: closing returns False), keep tray alive
    threading.Event().wait()


if __name__ == "__main__":
    main()
