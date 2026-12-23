"""The bass of the music, 0..1, for cards that pulse with the beat.

Listens to the app that is playing (Windows 10 2004 or newer) or, when that can't be done, to the whole PC. Windows
hands the sound over already in mono at 8 kHz, so finding the bass costs almost nothing. The samples are looked at and
dropped: nothing is recorded or sent. Runs only while a card with the option on is on screen and a song plays.
"""
import array
import ctypes
import itertools
import operator
import sys
import threading
import time
import uuid
from ctypes import POINTER, byref, c_int64, c_long, c_ubyte, c_uint32, c_void_p, c_wchar_p

RATE, STEP = 8000, 16  # 16 samples summed: 500 values a second is plenty for the bass
FRAME = 8  # values per reading: 16 ms


# ---------------------------------------------------------------- finding the beat
class Bass:
    """Feed it 16-bit mono samples; .value is the pulse. No I/O, so tests can use made-up sounds."""

    def __init__(self):
        self.left = array.array("h", bytes(2 * STEP))
        self.low = self.low2 = self.low3 = self.dc = self.energy = self.mean = self.value = self.loud = 0.0
        self.shown = self.fresh = self.big = 0.0  # shown: what the card shows now; fresh: a new pulse not sent yet
        self.top = self.FLOOR
        self.count = 0

    FLOOR = 0.0008  # quieter than this (full scale = 1) is silence, never a beat
    LOW = 1 - 2.718281828 ** (-6.283185 * 110 / (RATE / STEP))  # keeps what is below ~110 Hz (applied three times)
    DC = 1 - 2.718281828 ** (-6.283185 * 30 / (RATE / STEP))  # drops what is below ~30 Hz

    def take(self):
        """The new pulse to send (0..1), or 0 when there is none."""
        v, self.fresh = self.fresh, 0.0
        return v

    def feed(self, samples):
        data = self.left + samples
        whole = (len(data) - STEP) // STEP * STEP  # the first STEP samples were seen already: only the softened sum needs them
        if whole <= 0:
            self.left = data
            return
        self.left = data[whole:]
        low, low2, low3, dc = self.low, self.low2, self.low3, self.dc
        power = (sum(map(operator.mul, data[STEP:whole + STEP], data[STEP:whole + STEP])) / whole) ** 0.5 / 32768
        self.loud = max(power, self.loud * 0.9975 ** (whole / STEP / FRAME))  # everything, not only the bass
        run = list(itertools.accumulate(data, initial=0))
        for i in range(STEP, whole + STEP, STEP):
            # a triangle over 2 x STEP samples: what is above 250 Hz can't fold down into the bass
            x = (sum(run[i + 1:i + STEP + 1]) - sum(run[i - STEP + 1:i + 1])) / (STEP * STEP * 32768)
            low += (x - low) * self.LOW
            low2 += (low - low2) * self.LOW
            low3 += (low2 - low3) * self.LOW
            dc += (low3 - dc) * self.DC
            band = low3 - dc
            self.energy += band * band
            self.count += 1
            if self.count == FRAME:
                self._reading((self.energy / FRAME) ** 0.5)
                self.energy, self.count = 0.0, 0
        self.low, self.low2, self.low3, self.dc = low, low2, low3, dc

    def _reading(self, e):
        self.top = max(e, self.FLOOR, self.top * 0.9975)  # loudest bass of the last seconds
        self.mean += (e - self.mean) * (0.03 if e > self.mean else 0.08)
        room = self.top - self.mean
        hit = (e - self.mean) / room if e > self.FLOOR and room > self.top * 0.15 else 0.0  # steady bass is not a beat
        share = self.top / (self.loud or 1)  # a voice or a cymbal leaves a little in the bass: that is not a beat
        hit *= min(1.0, max(0.0, (share - 0.15) / 0.1))
        was = self.value
        self.value = max(min(1.0, max(0.0, hit) ** 0.8), self.value * 0.88)  # jumps up, falls softly
        # only the rises are sent: the card falls softly by itself
        self.shown *= 0.88
        self.big = max(self.value, self.big * 0.996)  # strongest pulse of the last seconds
        rising = self.value > was + 0.02  # a held kick is one pulse, not one per reading
        if rising and self.value >= max(self.MIN_HIT, self.big * 0.5) and self.value > self.shown + 0.05:  # ripples: no
            self.shown = self.fresh = max(self.fresh, self.value)

    MIN_HIT = 0.12  # smaller pulses are not worth a message


# ---------------------------------------------------------------- Windows audio (plain ctypes, on a thread of its own)
class GUID(ctypes.Structure):
    _fields_ = [("raw", c_ubyte * 16)]

    def __init__(self, text):
        super().__init__((c_ubyte * 16)(*uuid.UUID(text).bytes_le))


class WaveFormat(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", ctypes.c_uint16), ("channels", ctypes.c_uint16), ("rate", c_uint32), ("bytes", c_uint32),
                ("block", ctypes.c_uint16), ("bits", ctypes.c_uint16), ("extra", ctypes.c_uint16)]


class Target(ctypes.Structure):  # AUDIOCLIENT_ACTIVATION_PARAMS
    _fields_ = [("kind", ctypes.c_int), ("pid", c_uint32), ("mode", ctypes.c_int)]


class Blob(ctypes.Structure):  # PROPVARIANT holding a blob
    _fields_ = [("vt", ctypes.c_uint16), ("r", ctypes.c_uint16 * 3), ("size", c_uint32), ("data", c_void_p)]


CLIENT = GUID("1CB9AD4C-DBFA-4c32-B178-C2F568A703B2")
CAPTURE = GUID("C8ADBD64-E71E-48a0-A4DE-185C395CD317")
HANDLER = GUID("41D949AB-9862-444A-80F6-C261334DA5EB")
AGILE = GUID("94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90")
UNKNOWN = GUID("00000000-0000-0000-C000-000000000046")
ENUMERATOR, IENUMERATOR = GUID("BCDE0395-E52F-467C-8E3D-C4579291692E"), GUID("A95664D2-9614-4F35-A746-DE8DB63617E6")


_methods = {}  # (address, arg types) -> callable: building them costs more than the call itself


def _call(obj, index, *args):
    """Method number `index` of a COM object. args: (type, value). Raises OSError."""
    table = ctypes.cast(ctypes.cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p))
    key = (table[index], tuple(t for t, _ in args))
    method = _methods.get(key)
    if method is None:
        method = _methods[key] = ctypes.WINFUNCTYPE(c_long, c_void_p, *key[1])(key[0])
    hr = method(obj, *[v for _, v in args])
    if hr < 0:
        raise OSError("audio 0x%08x" % (hr & 0xFFFFFFFF))
    return hr


def _release(obj):
    if obj:
        table = ctypes.cast(ctypes.cast(obj, POINTER(c_void_p))[0], POINTER(c_void_p))
        ctypes.WINFUNCTYPE(c_uint32, c_void_p)(table[2])(obj)


class _Done:
    """Smallest COM object Windows can call when the app's sound is ready."""

    def __init__(self):
        self.event = threading.Event()
        query = ctypes.WINFUNCTYPE(c_long, c_void_p, POINTER(GUID), POINTER(c_void_p))
        count = ctypes.WINFUNCTYPE(c_uint32, c_void_p)
        done = ctypes.WINFUNCTYPE(c_long, c_void_p, c_void_p)

        def find(this, iid, out):
            known = bytes(iid[0].raw) in (bytes(g.raw) for g in (HANDLER, AGILE, UNKNOWN))
            out[0] = this if known else None
            return 0 if known else -2147467262  # E_NOINTERFACE

        def ready(_this, _op):
            self.event.set()
            return 0
        self._keep = (query(find), count(lambda _: 2), count(lambda _: 1), done(ready))
        self._table = (c_void_p * 4)(*[ctypes.cast(f, c_void_p) for f in self._keep])
        self._obj = c_void_p(ctypes.addressof(self._table))
        self.pointer = c_void_p(ctypes.addressof(self._obj))


_handlers = []  # Windows may still hold one that was slow: never freed under it


def _client_of(pid):
    dll = ctypes.WinDLL("Mmdevapi.dll")
    start = dll.ActivateAudioInterfaceAsync
    start.restype, start.argtypes = c_long, [c_wchar_p, c_void_p, c_void_p, c_void_p, c_void_p]
    target = Target(1, pid, 0)  # this process and the ones it opened
    blob = Blob(65, (ctypes.c_uint16 * 3)(), ctypes.sizeof(target), ctypes.addressof(target))
    done, op, hr, client = _Done(), c_void_p(), c_long(), c_void_p()
    _handlers.append(done)
    if start("VAD\\Process_Loopback", byref(CLIENT), byref(blob), done.pointer, byref(op)) < 0:
        raise OSError("this Windows can't listen to one app")
    try:
        if not done.event.wait(3):
            raise OSError("audio did not answer")
        _call(op, 3, (c_void_p, byref(hr)), (c_void_p, byref(client)))
        if hr.value < 0 or not client:
            raise OSError("audio 0x%08x" % (hr.value & 0xFFFFFFFF))
    finally:
        _release(op)
    _handlers.remove(done)
    return client


def _client_of_pc():
    ole = ctypes.WinDLL("ole32.dll")
    enum, device, client = c_void_p(), c_void_p(), c_void_p()
    if ole.CoCreateInstance(byref(ENUMERATOR), None, 1, byref(IENUMERATOR), byref(enum)) < 0:
        raise OSError("no audio devices")
    try:
        _call(enum, 4, (ctypes.c_int, 0), (ctypes.c_int, 1), (c_void_p, byref(device)))  # what the person hears
        _call(device, 3, (c_void_p, byref(CLIENT)), (c_uint32, 1), (c_void_p, None), (c_void_p, byref(client)))
    finally:
        _release(device)
        _release(enum)
    return client


class Listener:
    """Sound of one app (pid) or of the whole PC (None). read() returns the samples that arrived."""

    def __init__(self, pid):
        self.client, self.capture = _client_of(pid) if pid else _client_of_pc(), c_void_p()
        try:
            fmt = WaveFormat(1, 1, RATE, RATE * 2, 2, 16, 0)
            flags = 0x20000 | 0x80000000 | 0x08000000  # loopback, converted by Windows to our format
            _call(self.client, 3, (ctypes.c_int, 0), (c_uint32, flags), (c_int64, 2000000), (c_int64, 0),
                  (c_void_p, byref(fmt)), (c_void_p, None))
            _call(self.client, 14, (c_void_p, byref(CAPTURE)), (c_void_p, byref(self.capture)))
            _call(self.client, 10)
        except OSError:
            self.close()
            raise

    def read(self):
        out, size = array.array("h"), c_uint32()
        while True:
            _call(self.capture, 5, (c_void_p, byref(size)))
            if not size.value:
                return out
            data, n, flags = c_void_p(), c_uint32(), c_uint32()
            _call(self.capture, 3, (c_void_p, byref(data)), (c_void_p, byref(n)), (c_void_p, byref(flags)),
                  (c_void_p, None), (c_void_p, None))
            out.frombytes(bytes(n.value * 2) if flags.value & 2 else ctypes.string_at(data, n.value * 2))
            _call(self.capture, 4, (c_uint32, n.value))

    def close(self):
        for obj in (self.capture, self.client):
            _release(obj)
        self.capture = self.client = None


def main_process(exe):
    """The one process of this name that opened the others, or None (not running, or two separate copies)."""
    import psutil
    found = {p.pid: p.info["ppid"] for p in psutil.process_iter(["name", "ppid"]) if (p.info["name"] or "").lower() == exe}
    tops = [pid for pid, parent in found.items() if parent not in found]
    return tops[0] if len(tops) == 1 else None


# ---------------------------------------------------------------- the running listener
state = {"value": 0.0, "clients": 0, "on": False, "from": "", "pulse": 0.0, "n": 0}  # from: app | pc | none
news = threading.Condition()  # wakes the cards when a new pulse comes (n goes up)
_lock = threading.Lock()


def join(song, exe_of, log):
    """A card wants the beat. song(): (playing, app id); exe_of(app): its .exe or None."""
    with _lock:
        state["clients"] += 1
        if not state["on"]:
            state.update(on=True, **{"from": ""})
            threading.Thread(target=_run, args=(song, exe_of, log), daemon=True).start()


def leave():
    with _lock:
        state["clients"] -= 1


def _send(v):
    """A new pulse for the cards; 0 stops what they show."""
    if v or state["pulse"]:
        with news:
            state["pulse"] = round(v, 2)
            state["n"] += 1
            news.notify_all()


def _open(app, exe_of, log):
    exe = exe_of(app)
    pid = main_process(exe) if exe and sys.getwindowsversion().build >= 19041 else None
    if pid:
        try:
            return Listener(pid), "app"
        except OSError as e:
            log("beat, only this app:", e)
    return Listener(None), "pc"


def _run(song, exe_of, log):
    ctypes.WinDLL("ole32.dll").CoInitializeEx(None, 0)
    ear, bass, app, checked, wait = None, Bass(), None, 0.0, 0.0

    def shut():
        nonlocal ear, bass
        if ear:
            ear.close()
        ear, bass = None, Bass()
        state["value"] = 0.0
        _send(0)
    try:
        while True:
            with _lock:
                if state["clients"] <= 0:
                    state.update(on=False)
                    return
            playing, now_app = song()
            if ear and (not playing or now_app != app):
                shut()
            if not playing or time.monotonic() < wait:
                time.sleep(0.1)
                continue
            try:
                if ear is None:
                    app = now_app
                    ear, state["from"] = _open(app, exe_of, log)
                    checked = time.monotonic()
                got = ear.read()
                if got:
                    checked = time.monotonic()
                    bass.feed(got)
                    _send(bass.take())
                elif time.monotonic() - checked > 5:  # silence, or the app was closed and opened again
                    raise OSError("")
                state["value"] = bass.value
            except OSError as e:  # headphones unplugged, app gone: look again in a moment
                if str(e):
                    log("beat:", e)
                    state["from"] = "none"
                shut()
                wait = time.monotonic() + (5 if str(e) else 0)
                continue
            time.sleep(0.04)
    except Exception as e:  # never takes the card down
        log("beat stopped:", repr(e))
        state["from"] = "none"
        with _lock:
            state["on"] = False
    finally:
        if ear:
            ear.close()
        state["value"] = 0.0
        _send(0)
        ctypes.WinDLL("ole32.dll").CoUninitialize()
