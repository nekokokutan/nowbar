"""7ZONE account for Python apps (Nowbar). Same login file, encryption and rules as cliente/conta.js: one sign-in for every app.

Only the standard library and Windows itself (DPAPI and CNG). The account is left only when the person asks
or when the server answers "ended" for this same sign-in.
"""
import base64
import ctypes
import hashlib
import hmac
import json
import os
import re
import secrets
import socket
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.request
from contextlib import contextmanager
from ctypes import wintypes

FORMAT = 1
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # no I, L, O or U: easy to confuse


# ---------- recovery code and encryption ----------
def new_recovery():
    n = secrets.randbits(120)
    s = "".join(ALPHABET[(n >> (5 * i)) & 31] for i in range(23, -1, -1))
    return "-".join(s[i:i + 4] for i in range(0, 24, 4))


def read_recovery(text):
    s = re.sub(r"[\s\-–—]", "", str(text).upper()).replace("O", "0").replace("I", "1").replace("L", "1")
    if len(s) != 24 or any(c not in ALPHABET for c in s):
        return None
    n = 0
    for c in s:
        n = n << 5 | ALPHABET.index(c)
    return n.to_bytes(15, "big")


def derive(key, key_id, use):
    prk = hmac.new(bytes.fromhex(key_id), key, hashlib.sha256).digest()
    return hmac.new(prk, b"7zone-conta/v1/" + use.encode() + b"\x01", hashlib.sha256).digest()


class _AuthInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.ULONG), ("dwInfoVersion", wintypes.ULONG), ("pbNonce", ctypes.c_void_p), ("cbNonce", wintypes.ULONG),
                ("pbAuthData", ctypes.c_void_p), ("cbAuthData", wintypes.ULONG), ("pbTag", ctypes.c_void_p), ("cbTag", wintypes.ULONG),
                ("pbMacContext", ctypes.c_void_p), ("cbMacContext", wintypes.ULONG), ("cbAAD", wintypes.ULONG), ("cbData", ctypes.c_ulonglong), ("dwFlags", wintypes.ULONG)]


_bcrypt = ctypes.WinDLL("bcrypt")
_CRYPT = [ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG]
for _n, _a in {"BCryptOpenAlgorithmProvider": [ctypes.c_void_p, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.ULONG],
               "BCryptSetProperty": [ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG],
               "BCryptGenerateSymmetricKey": [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG, ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG],
               "BCryptEncrypt": _CRYPT, "BCryptDecrypt": _CRYPT,
               "BCryptDestroyKey": [ctypes.c_void_p], "BCryptCloseAlgorithmProvider": [ctypes.c_void_p, wintypes.ULONG]}.items():
    getattr(_bcrypt, _n).argtypes = _a
    getattr(_bcrypt, _n).restype = ctypes.c_long


def _gcm(key, nonce, aad, data, tag=None):
    """AES-256-GCM. tag=None encrypts and returns (data, tag); otherwise checks the tag and decrypts."""
    def ok(status):
        if status:
            raise ValueError("gcm %08x" % (status & 0xFFFFFFFF))
    alg, k = ctypes.c_void_p(), ctypes.c_void_p()
    ok(_bcrypt.BCryptOpenAlgorithmProvider(ctypes.byref(alg), "AES", None, 0))
    try:
        mode = ctypes.create_unicode_buffer("ChainingModeGCM")
        ok(_bcrypt.BCryptSetProperty(alg, "ChainingMode", mode, ctypes.sizeof(mode), 0))
        ok(_bcrypt.BCryptGenerateSymmetricKey(alg, ctypes.byref(k), None, 0, ctypes.create_string_buffer(key, 32), 32, 0))
        n, a, t = ctypes.create_string_buffer(nonce, 12), ctypes.create_string_buffer(aad, len(aad) or 1), ctypes.create_string_buffer(tag or b"", 16)
        info = _AuthInfo(ctypes.sizeof(_AuthInfo), 1, ctypes.addressof(n), 12, ctypes.addressof(a), len(aad), ctypes.addressof(t), 16)
        src, out, got = ctypes.create_string_buffer(data, len(data) or 1), ctypes.create_string_buffer(len(data) or 1), wintypes.ULONG()
        fn = _bcrypt.BCryptEncrypt if tag is None else _bcrypt.BCryptDecrypt
        ok(fn(k, src, len(data), ctypes.byref(info), None, 0, out, len(data), ctypes.byref(got), 0))
        return (out.raw[:got.value], t.raw) if tag is None else out.raw[:got.value]
    finally:
        if k:
            _bcrypt.BCryptDestroyKey(k)
        _bcrypt.BCryptCloseAlgorithmProvider(alg, 0)


def seal(key, aad, plain):
    iv = secrets.token_bytes(12)
    data, tag = _gcm(key, iv, aad.encode(), plain)
    return base64.b64encode(iv + data + tag).decode()


def unseal(key, aad, text):
    b = base64.b64decode(text)
    if len(b) < 28:
        raise ValueError("short")
    return _gcm(key, b[:12], aad.encode(), b[12:-16], b[-16:])


def wrap_key(recovery, key, key_id):
    return seal(derive(read_recovery(recovery), key_id, "recuperacao"), "recuperacao|" + key_id, key)


def unwrap_key(recovery, wrapped, key_id):
    return unseal(derive(read_recovery(recovery), key_id, "recuperacao"), "recuperacao|" + key_id, wrapped)


def stable(v):
    """Fixed key order: the same settings always give the same mark."""
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def clean_name(text):
    s = unicodedata.normalize("NFC", str(text if text is not None else ""))
    s = "".join(" " if unicodedata.category(c) in ("Cc", "Cs", "Co") or c in "\u200b\u200e\u200f\ufeff" or "\u202a" <= c <= "\u202e" or "\u2060" <= c <= "\u2069" else c for c in s)
    s = re.sub(r"\s+", " ", s).strip()
    if not any(unicodedata.category(c)[0] in "LNSP" for c in s):
        return ""
    parts, flag = [], False  # what the eye sees as one letter: accents, joined emoji, skin tones and flags stay whole
    for c in s:
        region = "\U0001f1e6" <= c <= "\U0001f1ff"
        joins = unicodedata.category(c) in ("Mn", "Me", "Mc") or c == "\u200d" or "\U0001f3fb" <= c <= "\U0001f3ff" or "\U000e0020" <= c <= "\U000e007f"
        if parts and (joins or parts[-1][-1] == "\u200d" or region and flag):
            parts[-1] += c
            flag = False
        else:
            parts.append(c)
            flag = region
    out = ""
    for p in parts[:40]:
        if len((out + p).encode("utf-16-le")) > 320:
            break
        out += p
    return out.strip()


def clean_pic(p):
    return p if isinstance(p, str) and re.fullmatch(r"[A-Z@]", p) else ""


# ---------- Windows protection: only this user, on this PC, opens it ----------
class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


class Dpapi:
    def __init__(self):
        c, k = ctypes.WinDLL("crypt32"), ctypes.WinDLL("kernel32")
        P = ctypes.POINTER(_Blob)
        for f in (c.CryptProtectData, c.CryptUnprotectData):
            f.argtypes, f.restype = [P, ctypes.c_void_p, P, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, P], wintypes.BOOL
        k.LocalFree.argtypes, k.LocalFree.restype = [ctypes.c_void_p], ctypes.c_void_p
        self._c, self._k = c, k

    def _run(self, fn, data):
        extra = b"7ZONE.conta.v1"
        a, b, out = ctypes.create_string_buffer(data, len(data) or 1), ctypes.create_string_buffer(extra, len(extra)), _Blob()
        if not fn(ctypes.byref(_Blob(len(data), ctypes.addressof(a))), None, ctypes.byref(_Blob(len(extra), ctypes.addressof(b))), None, None, 1, ctypes.byref(out)):
            raise OSError("dpapi")
        try:
            return ctypes.string_at(out.data, out.size)
        finally:
            self._k.LocalFree(out.data)

    def protect(self, data):
        return self._run(self._c.CryptProtectData, data)

    def unprotect(self, data):
        return self._run(self._c.CryptUnprotectData, data)


# ---------- login file, shared with the other apps ----------
class Store:
    def __init__(self, folder, box):
        self.dir, self.box = folder, box
        self.file = os.path.join(folder, "conta.dat")
        self.bak, self.lock = self.file + ".bak", os.path.join(folder, "conta.lock")
        self._mine = threading.RLock()

    @staticmethod
    def _again(fn, tries=20):  # an antivirus may hold the file for an instant
        for i in range(tries + 1):
            try:
                return fn()
            except FileNotFoundError:
                raise
            except OSError:
                if i == tries:
                    raise
                time.sleep(.025)

    def _put(self, to, data):
        tmp = "%s.%d.%s.tmp" % (to, os.getpid(), secrets.token_hex(4))
        try:
            with open(tmp, "xb") as h:
                h.write(data)
                h.flush()
                os.fsync(h.fileno())
            self._again(lambda: os.replace(tmp, to))
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def _one(self, f):
        """The login, None when there is no file, False when it is there and could not be opened."""
        def get():
            with open(f, "rb") as h:
                return h.read()
        try:
            raw = self._again(get)
        except FileNotFoundError:
            return None
        except OSError:
            return False
        try:
            j = json.loads(self.box.unprotect(raw).decode("utf-8"))
            if not isinstance(j, dict) or type(j.get("v")) is not int:
                return False
            return {**j, "v": max(j["v"], FORMAT)}
        except (OSError, ValueError):
            return False

    def read(self):
        """None = signed out. {"unreadable": True} = could not open it, which is not the same: the file stays as it is."""
        a = self._one(self.file)
        if a:
            return a
        b = self._one(self.bak)
        return b or (None if a is None and b is None else {"unreadable": True})

    def write(self, j):
        os.makedirs(self.dir, exist_ok=True)
        d = self.box.protect(json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        self._put(self.file, d)
        try:
            self._put(self.bak, d)
        except OSError:
            pass

    def clear(self):
        for f in (self.bak, self.file):
            try:
                self._again(lambda: os.unlink(f))
            except FileNotFoundError:
                pass

    @contextmanager
    def locked(self):
        """One app at a time changes the file. A lock left by a crash expires in 10 s."""
        with self._mine:
            os.makedirs(self.dir, exist_ok=True)
            until = time.monotonic() + 15
            while True:
                try:
                    os.mkdir(self.lock)
                    break
                except OSError:
                    try:
                        if time.time() - os.stat(self.lock).st_mtime > 10:
                            os.rmdir(self.lock)
                            continue
                    except OSError:
                        pass
                    if time.monotonic() > until:
                        raise TimeoutError("lock")
                    time.sleep(.015)
            try:
                yield
            finally:
                try:
                    os.rmdir(self.lock)
                except OSError:
                    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def _error(r, known):
    return {"error": r["error"] if r["error"] in known else "net", **({"s": r["s"]} if isinstance(r.get("s"), int) and r["s"] > 0 else {})}


# ---------- account ----------
REAL = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "7ZONE", "conta")


def testing(frozen=None, env=os.environ):
    """Code run from source and test copies never touch the real sign-in: they need their own folder, or the account stays off."""
    return not (getattr(sys, "frozen", False) if frozen is None else frozen) or any(env.get(k) for k in ("NPW_DATA_DIR", "CONTA_DIR", "CONTA_URL", "CONTA_TESTE"))


class Client:
    def __init__(self, app, url, folder=None, box=None, pc=None, system=None, timeout=12):
        self.app, self.url, self.timeout = app, url, timeout
        self.dir, real = folder or REAL, lambda p: os.path.normcase(os.path.realpath(p))
        self.off = testing() and real(self.dir) == real(REAL)
        if self.off:
            self.dir, self.url = os.path.join(tempfile.gettempdir(), "7zone-conta-desligada-%d" % os.getpid()), "http://127.0.0.1:9"
        self.store = Store(self.dir, box or Dpapi())
        self.pc = pc or socket.gethostname()
        self.system = system or "Windows %d" % (11 if sys.getwindowsversion().build >= 22000 else 10)
        self._misses = 0
        self._ask = self._pending = None  # open code request; recovery code not kept yet
        self._opener = urllib.request.build_opener(_NoRedirect)
        self._sync_file, self._asked = os.path.join(self.dir, "ajustes-%s.json" % app), os.path.join(self.dir, "sem-login")

    # ----- requests
    def _http(self, *a, **k):
        for i in range(1, 6):  # busy: the front door is full for everyone, not for this person. Tries again by itself for a few seconds.
            r = self._http1(*a, **k)
            if not r.get("busy") or i == 5:
                return r
            time.sleep(.5 * i + secrets.randbelow(500) / 1000)

    def _http1(self, method, path, body=None, token="", wait=None):
        h = {"User-Agent": "7ZONE", "Accept": "application/json"}
        if body is not None:
            h["Content-Type"] = "application/json"
        if token:
            h["Authorization"] = "Bearer " + token
        try:
            req = urllib.request.Request(self.url + path, method=method, headers=h, data=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"))
            try:
                with self._opener.open(req, timeout=wait or self.timeout) as r:
                    status, raw = r.status, r.read(4 << 20)
            except urllib.error.HTTPError as e:
                with e:
                    status, raw = e.code, e.read(65536)
            j = json.loads(raw)
        except Exception:  # no internet, odd page, cut connection: never a reason to sign out
            return {"error": "net"}
        if isinstance(j, dict) and (200 <= status < 300 or status < 500 and isinstance(j.get("error"), str)):
            return j
        return {"error": "net"}

    def _change(self, fn):
        with self.store.locked():
            j = self.store.read()
            if j and j.get("unreadable"):
                raise OSError("unreadable")
            if j and j["v"] > FORMAT:  # written by a newer app: use it, never rewrite it
                return j
            n = fn(j)
            if n:
                self.store.write(n)
            return n or j

    def _api(self, method, path, body=None):
        a = self.store.read()
        if a and a.get("unreadable"):
            return {"error": "unreadable"}
        if not a or not a.get("token"):
            return {"error": "signed-out"}
        r = self._http(method, path, body, a["token"])
        if r.get("error") == "ended":  # only counts for the sign-in that is in the file now
            if r.get("sid") != a["sid"]:
                return {"error": "net"}
            with self.store.locked():
                n = self.store.read()
                if n and not n.get("unreadable") and n["sid"] == r["sid"]:
                    if r.get("reason") in ("expired", "replaced"):  # keeps the key: the email code alone is enough
                        self.store.write({**n, "token": ""})
                    else:
                        self.store.clear()
            return {"error": "signed-out", "reason": r.get("reason")}
        if r.get("error") == "token":  # unknown to the server but not ended: stays signed in until its own date
            if time.time() * 1000 > a["expires"]:
                self._change(lambda n: {**n, "token": ""} if n and n["sid"] == a["sid"] else None)
            return {"error": "net"}
        return r

    def _ready(self):
        a = self.store.read()
        return a if a and not a.get("unreadable") and a.get("token") and a.get("key") else None

    # ----- signing in
    def status(self):
        a = self.store.read()
        if not a:
            return {"state": "out"}
        if a.get("unreadable"):
            return {"state": "unreadable"}
        return {"state": "expired" if not a.get("token") else "in" if a.get("key") else "locked", "email": a["email"], "name": a.get("name") or "", "pic": a.get("pic") or "", "expires": a["expires"]}

    def refresh(self):
        r = self._api("GET", "/api/v1/me")
        if r.get("error"):
            return {**self.status(), "offline": r["error"] == "net"}
        a = self.store.read()
        if a and a.get("key") and r["keyId"] != a["keyId"]:
            self._change(lambda n: {**n, "key": "", "keyId": ""} if n and n["sid"] == r["sid"] and n["keyId"] != r["keyId"] else None)
        elif a and a.get("key") and (r["revs"].get("perfil") or 0) != (a.get("nameRev") or 0):
            self.sync_name()
        return {**self.status(), "offline": False}

    def _guarded(self, path, body, seed, token="", wait=None):
        """Under a flood the service asks for a little computing before it accepts (about a second). No one notices; thousands of requests do."""
        r = self._http("POST", path, body, token, wait=wait)
        w = r.get("work")
        if r.get("error") != "wait" or not isinstance(w, dict) or type(w.get("salt")) is not str or type(w.get("bits")) is not int or not 0 <= w["bits"] <= 24:
            return r
        head = hashlib.sha256(f"{w['salt']}:{hashlib.sha256(seed.encode('utf-8')).hexdigest()}:".encode("ascii"))
        for n in range(2 ** 28):
            h = head.copy()
            h.update(b"%d" % n)
            if int.from_bytes(h.digest()[:4], "big") >> (32 - w["bits"]) == 0:
                return self._http("POST", path, {**body, "work": {"salt": w["salt"], "n": n}}, token, wait=wait)
        return r

    def send_code(self, email, lang):
        r = self._guarded("/api/v1/code", {"email": email, "lang": lang, "app": self.app}, email, wait=max(self.timeout, 28))
        if r.get("error"):
            return _error(r, ("email", "wait", "closed"))
        self._ask, self._misses = r["id"], 0
        return {}

    def feedback(self, version, lang, kind, text):
        """Goes to the public suggestions channel, with or without an account. Only what the person sees in the box is sent; the sign-in goes along just to count toward the account's own limit."""
        a = self.store.read()
        r = self._guarded("/api/v1/feedback", {"app": self.app, "version": version, "lang": lang, "kind": kind, "text": text}, text, (a or {}).get("token") or "", wait=max(self.timeout, 20))
        return _error(r, ("short", "long", "link", "wait", "full", "off")) if r.get("error") else {"held": True} if r.get("held") else {}

    def verify(self, code):
        if not self._ask:
            return {"error": "expired"}
        old = self.store.read()
        r = self._http("POST", "/api/v1/verify", {"id": self._ask, "code": code, "pc": self.pc, "system": self.system, **({"token": old["token"]} if old and old.get("token") else {})})
        if r.get("error"):
            # "locked" = too many tries: with s, wait; without it, this code no longer counts (the 5th wrong one ends it, and the service just says "expired")
            self._misses += r["error"] == "wrong"
            if r["error"] == "wait" or (r["error"] == "expired" and self._misses >= 4):
                r = {**r, "error": "locked"}
            return _error(r, ("wrong", "expired", "locked"))
        self._ask = None
        same = old and not old.get("unreadable") and old["email"] == r["email"] and old.get("key") and old["keyId"] == r["keyId"]
        n = {"v": FORMAT, **{k: r[k] for k in ("email", "sid", "token", "expires")}, "key": old["key"] if same else "", "keyId": old["keyId"] if same else ""}
        if same:
            n.update(name=old.get("name") or "", nameAt=old.get("nameAt") or 0, pic=old.get("pic") or "", picAt=old.get("picAt") or 0, nameRev=old.get("nameRev") or 0)
        with self.store.locked():
            self.store.write(n)
        if same:
            self.sync_name()
        return {**self.next(r), "name": self.status().get("name", "")}

    def next(self, k=None):
        if self.status()["state"] == "in":
            return {"next": "done"}
        k = k or self._api("GET", "/api/v1/key")
        if k.get("error"):
            return {"error": "net"}
        return {"next": "open"} if k.get("wrapped") else {"next": "save", "recovery": self._start(None)}

    def _start(self, came):
        self._pending = {"recovery": new_recovery(), "key": secrets.token_bytes(32), "keyId": secrets.token_hex(16), "from": came}
        return self._pending["recovery"]

    def pending_recovery(self):
        return self._pending["recovery"] if self._pending else ""

    def kept(self):
        """The key only starts to count after the person confirms the recovery code was kept."""
        if not self._pending:
            return {"error": "net"}
        p, a = self._pending, self.store.read()
        r = self._api("PUT", "/api/v1/key", {"from": p["from"], "keyId": p["keyId"], "wrapped": wrap_key(p["recovery"], p["key"], p["keyId"])})
        if r.get("error") == "key-changed":
            if r.get("keyId") != p["keyId"]:
                self._pending = None
                return {"error": "recovery", "next": "open"}
        elif r.get("error"):
            return {"error": "net"}
        new = {"key": base64.b64encode(p["key"]).decode(), "keyId": p["keyId"], **({"nameRev": 0} if p["from"] != p["keyId"] else {})}
        self._change(lambda n: {**n, **new} if n and n["sid"] == a["sid"] else None)
        self._pending = None
        self.sync_name()
        return {}

    def open(self, text):
        if not read_recovery(text):
            return {"error": "recovery"}
        a, k = self.store.read(), self._api("GET", "/api/v1/key")
        if k.get("error") or not k.get("wrapped"):
            return {"error": "net"}
        try:
            key = unwrap_key(text, k["wrapped"], k["keyId"])
        except ValueError:
            return {"error": "recovery"}
        self._change(lambda n: {**n, "key": base64.b64encode(key).decode(), "keyId": k["keyId"]} if n and n["sid"] == a["sid"] else None)
        self.sync_name()
        return {"name": self.status().get("name", "")}

    def reset(self):
        """The old copy only goes away in kept()."""
        k = self._api("GET", "/api/v1/key")
        return {"error": "net"} if k.get("error") else {"recovery": self._start(k["keyId"])}

    def renew_recovery(self):
        a = self._ready()
        if not a:
            return {"error": "signed-out"}
        self._pending = {"recovery": new_recovery(), "key": base64.b64decode(a["key"]), "keyId": a["keyId"], "from": a["keyId"]}
        return {"recovery": self._pending["recovery"]}

    def _clear(self):
        with self.store.locked():
            self.store.clear()

    def sign_out(self, sid=None):
        a = self.store.read()
        if sid and not (a and a.get("sid") == sid):
            return self._api("POST", "/api/v1/sign-out", {"id": sid})
        self.skip()
        self._clear()  # works offline; the server is told when possible
        if a and a.get("token"):
            self._http("POST", "/api/v1/sign-out", {}, a["token"])
        return {}

    def sign_out_all(self):
        r = self._api("POST", "/api/v1/sign-out", {"all": True})
        if not r.get("error"):
            self._clear()
        return r

    def delete_account(self):
        r = self._api("DELETE", "/api/v1/me")
        if not r.get("error"):
            self._clear()
        return r

    def devices(self):
        return self._api("GET", "/api/v1/devices")

    # ----- name and picture: encrypted like the settings; the newest change wins
    @staticmethod
    def _newest(a, t):
        n, p = (a.get("nameAt") or 0) > t["at"], (a.get("picAt") or 0) > t["picAt"]
        return {"name": a.get("name") if n else t["name"], "nameAt": a["nameAt"] if n else t["at"],
                "pic": a.get("pic") if p else t["pic"], "picAt": a["picAt"] if p else t["picAt"]}, n or p

    def sync_name(self):
        for _ in range(5):
            a = self._ready()
            if not a:
                return {"error": "off"}
            r = self._api("GET", "/api/v1/vault/perfil")
            if r.get("error"):
                return r
            if r["rev"] and r["keyId"] != a["keyId"]:
                return {"error": "key-changed"}
            key, t = derive(base64.b64decode(a["key"]), a["keyId"], "ajustes/perfil"), {}
            aad = "ajustes|%s|perfil|%d"
            if r["rev"]:
                try:
                    t = json.loads(unseal(key, aad % (a["keyId"], r["rev"]), r["blob"]))
                except ValueError:
                    return {"error": "damaged"}
            at, pic_at = (int(v) if isinstance(v, (int, float)) else 0 for v in (t.get("at"), t.get("picAt")))
            m, up = self._newest(a, {"name": clean_name(t.get("name")), "at": at, "pic": clean_pic(t.get("pic")), "picAt": pic_at})
            rev = r["rev"]
            if up:
                body = json.dumps({"name": m["name"] or "", "at": m["nameAt"], "pic": m["pic"] or "", "picAt": m["picAt"]}, ensure_ascii=False)
                x = self._api("PUT", "/api/v1/vault/perfil", {"base": rev, "keyId": a["keyId"], "blob": seal(key, aad % (a["keyId"], rev + 1), body.encode("utf-8"))})
                if x.get("error") == "newer":  # another PC saved just now: look again
                    continue
                if x.get("error"):
                    return x
                rev = x["rev"]

            def keep(n):
                if not n or n["sid"] != a["sid"]:
                    return None
                z, more = self._newest(n, {"name": m["name"], "at": m["nameAt"], "pic": m["pic"], "picAt": m["picAt"]})
                return {**n, **z, "nameRev": -1 if more else rev}
            self._change(keep)
            return {}
        return {"error": "net"}

    def _set_profile(self, field, at, value):
        a = self.store.read()
        if not a or a.get("unreadable"):
            return {"error": "signed-out"}
        if value != (a.get(field) or ""):
            self._change(lambda n: {**n, field: value, at: max(int(time.time() * 1000), (n.get(at) or 0) + 1), "nameRev": -1} if n else None)
        return {field: value, "later": bool(self.sync_name().get("error"))}

    def set_name(self, text):
        return self._set_profile("name", "nameAt", clean_name(text))

    def set_pic(self, letter):
        return self._set_profile("pic", "picAt", clean_pic(letter))

    def watch(self, fn, every=1.5):
        """Another app signed in, signed out or changed the name. Returns the function that stops it."""
        stop, last = threading.Event(), [self.status()]

        def run():
            seen = None
            while not stop.wait(every):
                try:
                    st = os.stat(self.store.file)
                    now = (st.st_mtime_ns, st.st_size)
                except OSError:
                    now = 0
                if now == seen:
                    continue
                s = self.status()
                if s["state"] == "unreadable":
                    continue
                seen = now
                if s != last[0]:
                    last[0] = s
                    fn(s)
        threading.Thread(target=run, daemon=True).start()
        return stop.set

    def welcome(self):
        """"Welcome back", once per app in each sign-in."""
        a, f = self._ready(), os.path.join(self.dir, "visto-" + self.app)
        if not a:
            return None
        try:
            with open(f, encoding="utf-8") as h:
                if h.read() == a["sid"]:
                    return None
        except OSError:
            pass
        with open(f, "w", encoding="utf-8") as h:
            h.write(a["sid"])
        return {"name": a.get("name") or ""}

    def skip(self):
        os.makedirs(self.dir, exist_ok=True)
        with open(self._asked, "w"):
            pass

    def offer(self):
        """The account is optional: the window shows by itself once per PC."""
        return not self.off and self.status()["state"] == "out" and not os.path.exists(self._asked)

    def remind(self):
        """Weekly reminder (same rules and same file as remind() in conta.js). Returns which line to show and marks the week as done, or None."""
        week, noted = 7 * 86400, os.path.join(self.dir, "lembrete.json")
        try:
            if self.off or self.status()["state"] != "out" or any(f.startswith("visto-") for f in os.listdir(self.dir)):
                return None
            at, n = 0, -1
            try:
                with open(noted, encoding="utf-8") as h:
                    j = json.load(h)
                if type(j["n"]) is int:
                    at, n = float(j["at"]) / 1000, j["n"]
            except (OSError, ValueError, KeyError, TypeError):
                pass  # first one
            t = time.time()
            start = max(at, os.path.getmtime(self._asked))
            if t - start < week and start - t < week:  # a clock that was wrong for a while does not silence it forever
                return None
            n = (n + 1) % 40
            tmp = "%s.%d.tmp" % (noted, os.getpid())
            with open(tmp, "w", encoding="utf-8") as h:
                json.dump({"at": int(t * 1000), "n": n}, h)
            os.replace(tmp, noted)
            return {"n": n}
        except OSError:
            return None

    # ----- settings (same answers as sync() in conta.js)
    def _mark(self, a, text):
        return hmac.new(derive(base64.b64decode(a["key"]), a["keyId"], "marca"), (self.app + "|" + text).encode("utf-8"), hashlib.sha256).hexdigest()

    def _note(self, a, rev, mark, bare=False):
        tmp = "%s.%d.tmp" % (self._sync_file, os.getpid())
        with open(tmp, "w", encoding="utf-8") as h:
            json.dump({"keyId": a["keyId"], "rev": rev, "mark": mark, **({"bare": True} if bare else {})}, h)
        os.replace(tmp, self._sync_file)

    def _known(self, a):
        try:
            with open(self._sync_file, encoding="utf-8") as h:
                j = json.load(h)
            return j if j["keyId"] == a["keyId"] and type(j["rev"]) is int else None
        except (OSError, ValueError, KeyError, TypeError):
            return None

    # "bare": nothing set up here yet. Kept with the mark, so an empty copy is not taken for lost settings later.
    def sync(self, settings, fresh=False, keep="", careful=False, bare=False):
        a = self._ready()
        if not a:
            return {"action": "off", "state": self.status()["state"]}
        key, aad = derive(base64.b64decode(a["key"]), a["keyId"], "ajustes/" + self.app), "ajustes|%s|%s|%d"
        text = stable(settings)
        mine, k, path = self._mark(a, text), self._known(a), "/api/v1/vault/" + self.app

        def push(base):
            x = self._api("PUT", path, {"base": base, "keyId": a["keyId"], "blob": seal(key, aad % (a["keyId"], self.app, base + 1), text.encode("utf-8"))})
            if x.get("error"):
                return {"action": "later", "error": x["error"]}
            self._note(a, x["rev"], mine, bare)
            return {"action": "pushed"}
        r = self._api("GET", path)
        if r.get("error"):
            return {"action": "later", "error": r["error"]}
        if not r["rev"]:
            return push(0)
        if r["keyId"] != a["keyId"]:
            self.refresh()
            return {"action": "later", "error": "key-changed"}
        here, there = not k or k["mark"] != mine, not k or k["rev"] != r["rev"]
        if not there and k.get("bare"):
            careful = False  # the copy was already empty when both agreed: nothing there to protect
        if not there and not here:
            if bare and not k.get("bare"):
                self._note(a, r["rev"], mine, bare)
            return {"action": "same"}
        try:
            theirs = unseal(key, aad % (a["keyId"], self.app, r["rev"]), r["blob"]).decode("utf-8")
        except ValueError:
            return {"action": "later", "error": "damaged"}
        if there and theirs == text:
            self._note(a, r["rev"], mine, bare)
            return {"action": "same"}
        if (not there and not careful) or keep == "here":
            return push(r["rev"])
        out = {"data": json.loads(theirs), "at": r["at"], "first": not k}
        older = k and r["rev"] < k["rev"]  # the server went back in time: ask instead of applying
        if keep == "there" or (not older and not careful and ((not here and k) or (fresh and not k))):
            return {"action": "pulled", **out, "applied": lambda now=None, bare=False: self._note(a, r["rev"], self._mark(a, theirs if now is None else stable(now)), bare)}
        return {"action": "conflict", **out}

    def remove_copy(self):
        return self._api("DELETE", "/api/v1/vault/" + self.app)
