"""7ZONE account in Nowbar. With no service address nothing turns on: Nowbar stays as it was."""
import base64
import os
import threading

import ajustes
import conta
import janela
import server
import updater

URL = "https://play.7zone.com.br/conta"
FORMAT = 1
TRAVELS = ("lang", "guide", "autoUpdates")  # the rest of "ui" belongs to this PC: port, open tab, skipped version
COVER_MAX = 120 * 1024  # a larger custom image stays only on this PC
account = settings = None


def _newer(a, b):
    n = lambda v: [int(x) if x.isdigit() else 0 for x in str(v).split(".")]
    return n(a) > n(b)


_cover = [None, ""]  # (time, size) and the image, so the file is only read when it changes


def read_cover():
    """The custom image in base64, "" when there is none, None when it is too large to travel."""
    try:
        st = os.stat(server.IDLE_COVER_FILE)
        if _cover[0] != (st.st_mtime_ns, st.st_size):
            data = None
            if st.st_size <= COVER_MAX:
                with open(server.IDLE_COVER_FILE, "rb") as f:
                    data = base64.b64encode(f.read()).decode()
            _cover[:] = [(st.st_mtime_ns, st.st_size), data]
        return _cover[1]
    except OSError:
        return ""


def _read(cover):  # with server.lock held
    s = server.store
    return {"format": FORMAT, "version": updater.VERSION, "global": dict(s["global"]), "order": list(s["order"]),
            "profiles": {k: dict(v) for k, v in s["profiles"].items()}, "ui": {k: s["ui"][k] for k in TRAVELS}, "cover": cover}


def read():
    cover = read_cover()
    with server.lock:
        return _read(cover)


def empty():
    """Nothing set up yet: only the first profile, as it comes."""
    s = server.store
    plain = lambda p: {k: v for k, v in p.items() if k != "lang"}
    return list(s["profiles"]) == [server.MAIN_PROFILE] and plain(s["profiles"][server.MAIN_PROFILE]) == plain(server.PROFILE_DEFAULTS) and s["global"] == server.GLOBAL_DEFAULTS and not os.path.exists(server.IDLE_COVER_FILE)


def check(data):
    return "update" if _newer(data.get("format", 0), FORMAT) or _newer(data.get("version", "0"), updater.VERSION) else ""


def apply(data):
    cover = data.get("cover")
    kept = read_cover() if cover is None else cover
    with server.lock:
        ui = {**server.store["ui"], **{k: v for k, v in (data.get("ui") or {}).items() if k in TRAVELS}}
        server._use_saved({"global": data.get("global"), "profiles": data.get("profiles"), "order": data.get("order") or [], "ui": ui})
        now = _read(kept)
    if cover:
        tmp = server.IDLE_COVER_FILE + ".tmp"
        with open(tmp, "wb") as f:
            f.write(base64.b64decode(cover))
        os.replace(tmp, server.IDLE_COVER_FILE)
    elif cover == "" and os.path.exists(server.IDLE_COVER_FILE):
        os.remove(server.IDLE_COVER_FILE)
    server.bump()  # the cards in OBS reload their settings
    server._write_store()
    if server.hooks["ui_changed"]:
        threading.Thread(target=server.hooks["ui_changed"], daemon=True).start()
    account.send("recarregar", None)
    return now


def view():
    return {**settings.state(), "lang": account.lang()}


def start(window, prepare):
    """window(): Nowbar's window; prepare(w): what makes a frameless window transparent."""
    global account, settings
    test = os.environ.get("NPW_DATA_DIR")  # only a test copy can use another address or folder
    url = (test and os.environ.get("CONTA_URL")) or URL
    if not url or (test and not os.environ.get("CONTA_DIR")):
        return
    client = conta.Client("nowbar", url, folder=(test and os.environ.get("CONTA_DIR")) or None, pc=(test and os.environ.get("CONTA_PC")) or None)
    last = [client.status()["state"]]

    def changed(s):
        if s["state"] != last[0]:
            last[0] = s["state"]
            settings.soon()
    account = janela.Account(client, os.path.join(server.ASSETS, "conta"), os.path.join(server.ASSETS, "conta", "letras.json"), window,
                             lambda: "en" if server.store["ui"].get("lang") == "en" else "pt", prepare, changed, server.log, title="Nowbar", version=updater.VERSION)
    settings = ajustes.Settings(client, read, apply, check, empty, lambda _s: account.send("copia", view()), server.log)
    write = server._write_store

    def write_and_tell():
        write()
        settings.changed()
        threading.Thread(target=account.follow, daemon=True).start()
    server._write_store = write_and_tell
    account.start()
    settings.start()


def call(name, arg=None):
    """From the panel's page, through the window's bridge."""
    if not account:
        return {"error": "off"}
    if name == "copia":
        return view()
    if name == "copia-tentar":
        settings.soon()
        return view()
    if name == "copia-escolher":
        settings.answer(arg)
        return view()
    return account.call(name, arg)
