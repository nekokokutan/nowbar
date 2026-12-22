"""Settings of one app in the account: sends what changes here, brings what changed on another PC, asks when both changed.

Same behavior as cliente/ajustes.js. read() returns the settings that travel; check(data) returns "" or "update";
apply(data) saves them in the app and returns read() as it was at that exact moment; empty() tells an app with nothing set up yet.
step: off, same, saving, later, update, choose (both have settings), arrive (only the account has).
"""
import threading

from conta import stable


class Settings:
    def __init__(self, client, read, apply, check=lambda d: "", empty=lambda: False, changed=lambda state: None, log=lambda *a: None, delay=4, every=1800):
        self.client, self.read, self.apply, self.check, self.empty, self.told, self.log = client, read, apply, check, empty, changed, log
        self.delay, self.every = delay, every
        self.step, self.first, self._sent, self._lost = "off", False, "", empty()  # opened with nothing: never sends that over a copy without asking
        self._one, self._timer, self._stop = threading.Lock(), None, threading.Event()

    def state(self):
        return {"step": self.step, "first": self.first}

    def _set(self, step, first=False):
        if (step, first) != (self.step, self.first):
            self.step, self.first = step, first
            self.told(self.state())

    def _once(self, keep):
        """One round. Returns True when the settings changed while it ran and it has to go again."""
        now = self.read()
        sent = stable(now)
        if not self.empty():
            self._lost = False
        if self.client.status()["state"] != "in":
            return self._set("off")
        waiting = self.step in ("choose", "arrive")
        if not waiting:
            self._set("saving")
        r = self.client.sync(now, keep=keep, careful=self._lost, bare=self.empty())
        act = r["action"]
        if act == "off":
            return self._set("off")
        if act == "later":
            if r.get("error") != "net":
                self.log("account copy:", r.get("error"))
            if not waiting:
                self._set("later")
            return None
        if act in ("same", "pushed"):
            self._sent = sent
            self._set("same")
            return stable(self.read()) != sent
        why = self.check(r["data"])
        if why:  # a copy from a newer version: neither used nor replaced
            return self._set(why)
        if act == "conflict" or (r["first"] and keep != "there"):
            return self._set("arrive" if self.empty() else "choose", bool(r["first"]))
        if stable(self.read()) != sent and keep != "there":
            return True
        mine = self.apply(r["data"])  # taken inside apply: a change made while it saves still counts as new
        r["applied"](mine, self.empty())
        self._sent, self._lost = stable(mine), False
        self._set("same")
        return stable(self.read()) != self._sent

    def run(self, keep=""):
        """Waits for the round that is running, if any. Call it outside the window's thread."""
        with self._one:
            try:
                for _ in range(5):
                    if not self._once(keep):
                        break
                    keep = ""
            except Exception as e:
                self.log("account copy failed:", repr(e))
                if self.step == "saving":
                    self._set("later")
        return self.state()

    def soon(self, wait=0):
        if self._timer:
            self._timer.cancel()
        self._timer = threading.Timer(wait, self.run)
        self._timer.daemon = True
        self._timer.start()

    def changed(self):
        """Call after every save of the app. Cheap when nothing that travels changed."""
        if self.client.status()["state"] == "in" and stable(self.read()) != self._sent:
            self.soon(self.delay)

    def answer(self, keep):
        return self.run(keep) if keep in ("here", "there") else self.state()

    def start(self):
        def loop():
            self.run()
            while not self._stop.wait(self.every):
                self.run()
        threading.Thread(target=loop, daemon=True).start()

    def stop(self):
        self._stop.set()
        if self._timer:
            self._timer.cancel()
