"""Account corner and sign-in window for apps made with pywebview. Same pages as the Electron apps (tela/entrar.html, cliente/cartao.js, cliente/canto.js).

The pages talk to Python only through the window's own bridge (js_api), never through a local web address:
no other page or program can ask for the account.
"""
import base64
import json
import os
import threading
import time
from datetime import datetime

NAMES = {"flare": "Flare", "nowbar": "Nowbar", "tikko": "Tikko", "whisk": "Whisk", "nexus": "Nexus", "rittomi": "Rittomi", "rittomistudio": "Rittomi Studio"}
APPS = ["flare", "nowbar", "tikko", "whisk", "rittomi", "rittomistudio"]
CALLS = ["info", "send", "verify", "copy", "file", "kept", "open", "reset", "renew", "name", "devices", "signOut", "signOutAll", "remove", "close"]
MONTHS = {"pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
          "en": "January February March April May June July August September October November December".split()}


def when(ms, lang):
    if time.time() * 1000 - ms < 15 * 60e3:
        return "now" if lang == "en" else "agora"
    d = datetime.fromtimestamp(ms / 1000)
    return f"{MONTHS['en'][d.month - 1]} {d.day}, {d:%I:%M %p}" if lang == "en" else f"{d.day} de {MONTHS['pt'][d.month - 1]}, {d:%H:%M}"


def _js(value):
    return json.dumps(value).replace("<", "\\u003c")


def page(folder):
    """entrar.html in one piece: icons inside it and the bridge to Python."""
    with open(os.path.join(folder, "entrar.html"), encoding="utf-8") as f:
        html = f.read()
    icons = {}
    for a in NAMES:
        with open(os.path.join(folder, "icones", a + ".png"), "rb") as f:
            icons[a] = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    bridge = ("<script>const ICONS = %s, up = new Promise((ok) => (window.pywebview?.api?.call ? ok() : addEventListener('pywebviewready', ok, { once: true })));"
              "window.conta = Object.fromEntries(%s.map((n) => [n, (...a) => up.then(() => pywebview.api.call(n, a))]));</script>\n" % (_js(icons), _js(CALLS)))
    for old, new in (("script-src 'self' 'unsafe-inline'", "script-src 'unsafe-inline' 'unsafe-eval'"),  # pywebview answers through eval; nothing comes from outside
                     ('<div id="bar">', '<div id="bar" class="pywebview-drag-region">'),
                     ("`icones/${I.app}.png`", "ICONS[I.app]"), ("`icones/${a}.png`", "ICONS[a]"), ("<script>\nconst NAMES", bridge + "<script>\nconst NAMES")):
        if html.count(old) != 1:
            raise ValueError("entrar.html changed: " + old[:30])
        html = html.replace(old, new)
    return html


def clipboard(window, text):
    from System import Action
    from System.Windows.Forms import Clipboard
    window.native.Invoke(Action(lambda: Clipboard.SetText(text)))


class SignIn:
    """What the sign-in window can ask for. The sign-in and the key never reach the page."""

    def __init__(self, client, lang, copy=clipboard):
        self._client, self._lang, self._copy, self._window, self._gone = client, lang, copy, None, threading.Event()
        self._mine = client.status()["state"] in ("in", "locked")

    def call(self, name, args):
        try:
            return getattr(self, "_do_" + name)(*args) if name in CALLS else {"error": "net"}
        except Exception:
            return {"error": "net"}

    def _do_info(self):
        c = self._client
        s = c.status()
        base = {"app": c.app, "lang": self._lang, "apps": APPS, "email": s.get("email") or "", "name": s.get("name") or ""}
        if s["state"] == "in":
            return {**base, "screen": "pcs"}
        if s["state"] == "locked":  # closed halfway: goes on from there
            n = c.next()
            if n.get("next"):
                return {**base, "screen": n["next"], "recovery": n.get("recovery")}
        return {**base, "screen": "mail"}

    def _do_send(self, email, lang):
        return self._client.send_code(str(email), lang)

    def _do_verify(self, _email, code):
        self._mine = True
        r = self._client.verify(str(code))
        self._mine = not r.get("error")
        return r

    def _do_copy(self):
        k = self._client.pending_recovery()
        if not k:
            return {"error": "net"}
        self._copy(self._window, k)
        return {}

    def _do_file(self):
        import webview
        k, en = self._client.pending_recovery(), self._lang == "en"
        if not k:
            return {"error": "net"}
        to = self._window.create_file_dialog(webview.FileDialog.SAVE, save_filename="7ZONE recovery code.txt" if en else "Código de recuperação 7ZONE.txt", file_types=("TXT (*.txt)",))
        to = to[0] if isinstance(to, (list, tuple)) and to else to
        if to:
            with open(to, "w", encoding="utf-8", newline="\r\n") as f:
                f.write(("Recovery code for your 7ZONE account:" if en else "Código de recuperação da sua conta 7ZONE:") + f"\n\n{k}\n\n"
                        + ("Without it, or another signed-in PC, the copy of your settings can’t be recovered, not even by us." if en else
                           "Sem ele e sem outro PC conectado, a cópia dos seus ajustes não pode ser recuperada, nem por nós.") + "\n")
        return {}

    def _do_kept(self):
        return self._client.kept()

    def _do_open(self, text):
        return self._client.open(str(text))

    def _do_reset(self):
        return self._client.reset()

    def _do_renew(self):
        return self._client.renew_recovery()

    def _do_name(self, text):
        return self._client.set_name(str(text)[:400])

    def _do_devices(self):
        r = self._client.devices()
        return r if r.get("error") else {"devices": [{"id": d["id"], "name": d["name"], "here": d["here"],
                                                      "detail": " · ".join(x for x in (d["system"], NAMES.get(d["app"], ""), when(d["last"], self._lang)) if x)} for d in r["devices"]]}

    def _left(self, r):
        self._mine = self._client.status()["state"] == "in"
        return r

    def _do_signOut(self, sid):
        return self._left(self._client.sign_out(str(sid)))

    def _do_signOutAll(self):
        return self._left(self._client.sign_out_all())

    def _do_remove(self):
        return self._left(self._client.delete_account())

    def _do_close(self):
        threading.Timer(.05, self._window.destroy).start()  # answers first: destroying inside the call would leave it hanging
        return {}


class Account:
    """The corner of the app's window. js_api needs one method: account(name, arg) -> Account.call(name, arg)."""

    def __init__(self, client, folder, letters, window, lang, prepare, changed=lambda state: None, log=lambda *a: None, copy=clipboard, title="", version=""):
        self.title, self.version = title, version
        self.client, self.folder, self.window, self.lang, self.prepare, self.changed, self.log, self.copy = client, folder, window, lang, prepare, changed, log, copy
        with open(letters, encoding="utf-8") as f:
            self.letters = json.load(f)
        self._box, self._one, self._met = None, threading.Lock(), False

    def state(self):
        s = self.client.status()
        return {"email": s.get("email") or "", "name": s.get("name") or "", "pic": s.get("pic") or "", "expired": s["state"] in ("expired", "locked"), "state": s["state"], "lang": self.lang()}

    def send(self, channel, value):
        """To the app's page. A panel resting in the tray gets it when it comes back."""
        try:
            self.window().run_js("window.conta7 && conta7.push(%s, %s)" % (_js(channel), _js(value)))
        except Exception as e:
            self.log("account corner:", repr(e))

    def follow(self):
        """The app's language changed with the sign-in window open."""
        box, lang = self._box, self.lang()
        if not (box and box._window) or box._lang == lang:
            return
        box._lang = lang
        try:
            box._window.run_js("setLang(%s)" % _js(lang))
        except Exception as e:
            self.log("sign-in language:", repr(e))

    def push(self, hello=False):
        self.follow()
        self.send("canto", {**self.state(), "hello": hello})

    def _tell(self, _status=None):
        self.push()
        self.changed(self.client.status())

    def start(self):
        self.client.watch(self._tell)
        threading.Thread(target=lambda: (self.client.refresh(), self.push()), daemon=True).start()

    def _meet(self):  # only with the app's window open: whoever starts with Windows is not interrupted
        if self.client.welcome():
            self.push(True)
        if self.client.offer():
            self.open()

    def call(self, name, arg=None):
        try:
            if name == "get":
                if not self._met:
                    self._met = True
                    threading.Timer(.3, self._meet).start()
                return {**self.state(), "letras": self.letters}
            if name == "open":
                threading.Thread(target=self.open, daemon=True).start()
                return {}
            if name == "remind":
                r = self.client.remind()
                return r and {**r, "app": self.client.app, "lang": self.lang()}
            if name == "name":
                return self.client.set_name(str(arg)[:400])
            if name == "feedback":  # empty: what goes along, shown in the box
                f = {"version": self.version, "lang": "en" if self.lang() == "en" else "pt"}
                return self.client.feedback(kind=str(arg.get("kind")), text=str(arg.get("text"))[:4000], **f) if arg else {"app": self.title, **f}
            if name == "pic":
                return self.client.set_pic(arg)
        except Exception as e:
            self.log("account:", repr(e))
        return {"error": "net"}

    def open(self):
        """Opens the sign-in window and waits for it to close."""
        if not self._one.acquire(blocking=False):
            if self._box and self._box._window:
                self._box._window.show()
            return
        try:
            import webview
            from System import Action
            box = self._box = SignIn(self.client, self.lang(), self.copy)
            box._window = webview.create_window("7ZONE", html=page(self.folder), width=420 + 48 + 16, height=510 + 48 + 39, resizable=False, frameless=True,
                                                easy_drag=False, transparent=True, js_api=box, hidden=True)
            box._window.events.closed += box._gone.set
            box._window.native.Invoke(Action(lambda: self.prepare(box._window)))
            box._window.show()
            # signed in from another app while this window waited: it closes by itself
            stop = self.client.watch(lambda s: s["state"] == "in" and not box._mine and box._window.destroy())
            box._gone.wait()
            stop()
            self.client.skip()
            self.client.welcome()  # already greeted in that window
        except Exception as e:
            self.log("sign-in window:", repr(e))
        finally:
            self._box = None
            self._one.release()
        self._tell()
