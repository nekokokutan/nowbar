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
COVER_MAX = 120 * 1024  # a larger custom image stays only on this PC; the logo uses what the image leaves free
account = settings = None


def _newer(a, b):
    n = lambda v: [int(x) if x.isdigit() else 0 for x in str(v).split(".")]
    return n(a) > n(b)


_seen = {}  # file -> what it was (time, size, room) and the image, so it is only read when it changes


def _image(path, room):
    """The image in base64, "" when there is none, None when it is too large to travel."""
    try:
        st = os.stat(path)
        now = (st.st_mtime_ns, st.st_size, st.st_size <= room)
        if _seen.get(path, [None])[0] != now:
            data = None
            if now[2]:
                with open(path, "rb") as f:
                    data = base64.b64encode(f.read()).decode()
            _seen[path] = [now, data]
        return _seen[path][1]
    except OSError:
        return ""


def read_images():
    """(custom image, logo)"""
    cover = _image(server.IDLE_COVER_FILE, COVER_MAX)
    return cover, _image(server.BRAND_FILE, COVER_MAX - len(cover or "") * 3 // 4)


def _write_image(path, data):
    """data as in _image: None leaves the file alone."""
    if data:
        with open(path + ".tmp", "wb") as f:
            f.write(base64.b64decode(data))
        os.replace(path + ".tmp", path)
    elif data == "" and os.path.exists(path):
        os.remove(path)


def _read(cover, brand):  # with server.lock held
    s = server.store
    return {"format": FORMAT, "version": updater.VERSION, "global": dict(s["global"]), "order": list(s["order"]),
            "profiles": {k: dict(v) for k, v in s["profiles"].items()}, "ui": {k: s["ui"][k] for k in TRAVELS}, "cover": cover, "brand": brand}


def read():
    images = read_images()
    with server.lock:
        return _read(*images)


def empty():
    """Nothing set up yet: only the first profile, as it comes."""
    s = server.store
    plain = lambda p: {k: v for k, v in p.items() if k != "lang"}
    return list(s["profiles"]) == [server.MAIN_PROFILE] and plain(s["profiles"][server.MAIN_PROFILE]) == plain(server.PROFILE_DEFAULTS) and s["global"] == server.GLOBAL_DEFAULTS and not os.path.exists(server.IDLE_COVER_FILE) and not os.path.exists(server.BRAND_FILE)


def check(data):
    return "update" if _newer(data.get("format", 0), FORMAT) or _newer(data.get("version", "0"), updater.VERSION) else ""


def apply(data):
    new = data.get("cover"), data.get("brand")
    kept = [was if now is None else now for was, now in zip(read_images(), new)]
    with server.lock:
        ui = {**server.store["ui"], **{k: v for k, v in (data.get("ui") or {}).items() if k in TRAVELS}}
        server._use_saved({"global": data.get("global"), "profiles": data.get("profiles"), "order": data.get("order") or [], "ui": ui})
        now = _read(*kept)
    _write_image(server.IDLE_COVER_FILE, new[0])
    _write_image(server.BRAND_FILE, new[1])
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
