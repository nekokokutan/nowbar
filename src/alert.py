"""The "marked song" warning: a small card on top of the user's screen that captures and lives don't see.

Drawn by Windows itself (no browser), never takes the focus, leaves by itself or with a click.
"""
import ctypes
import os
import sys
import threading
from ctypes import wintypes as W

SECONDS = 9
WIDTH, HEIGHT, EDGE = 392, 84, 18
EXCLUDE = 0x11  # WDA_EXCLUDEFROMCAPTURE
_one = threading.Lock()
_open = {"hwnd": None}


def supported():
    """Before Windows 10 2004 a window can't be kept out of captures: there, nothing goes on the screen."""
    return sys.getwindowsversion().build >= 19041


class _Info(ctypes.Structure):
    _fields_ = [("size", W.DWORD), ("w", W.LONG), ("h", W.LONG), ("planes", W.WORD), ("bits", W.WORD), ("comp", W.DWORD),
                ("image", W.DWORD), ("x", W.LONG), ("y", W.LONG), ("used", W.DWORD), ("imp", W.DWORD), ("colors", W.DWORD * 3)]


class _Blend(ctypes.Structure):
    _fields_ = [("op", W.BYTE), ("flags", W.BYTE), ("alpha", W.BYTE), ("format", W.BYTE)]


PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)


class _Class(ctypes.Structure):
    _fields_ = [("style", W.UINT), ("proc", PROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", W.HINSTANCE),
                ("icon", W.HICON), ("cursor", W.HANDLE), ("brush", W.HBRUSH), ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]


u32 = ctypes.WinDLL("user32", use_last_error=True)
gdi = ctypes.WinDLL("gdi32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
for lib, name, res, args in (
        (k32, "GetModuleHandleW", W.HMODULE, [W.LPCWSTR]),
        (u32, "DefWindowProcW", ctypes.c_ssize_t, [W.HWND, W.UINT, W.WPARAM, W.LPARAM]),
        (u32, "CreateWindowExW", W.HWND, [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD] + [ctypes.c_int] * 4 + [W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]),
        (u32, "DestroyWindow", W.BOOL, [W.HWND]), (u32, "PostMessageW", W.BOOL, [W.HWND, W.UINT, W.WPARAM, W.LPARAM]),
        (u32, "SetWindowDisplayAffinity", W.BOOL, [W.HWND, W.DWORD]), (u32, "SetTimer", ctypes.c_size_t, [W.HWND, ctypes.c_size_t, W.UINT, W.LPVOID]),
        (u32, "ShowWindow", W.BOOL, [W.HWND, ctypes.c_int]), (u32, "DrawTextW", ctypes.c_int, [W.HDC, W.LPCWSTR, ctypes.c_int, ctypes.POINTER(W.RECT), W.UINT]),
        (u32, "UpdateLayeredWindow", W.BOOL, [W.HWND, W.HDC, ctypes.POINTER(W.POINT), ctypes.POINTER(W.SIZE), W.HDC, ctypes.POINTER(W.POINT), W.COLORREF, ctypes.POINTER(_Blend), W.DWORD]),
        (u32, "LoadCursorW", W.HANDLE, [W.HINSTANCE, ctypes.c_void_p]),
        (gdi, "CreateCompatibleDC", W.HDC, [W.HDC]), (gdi, "DeleteDC", W.BOOL, [W.HDC]), (gdi, "SelectObject", W.HANDLE, [W.HDC, W.HANDLE]),
        (gdi, "DeleteObject", W.BOOL, [W.HANDLE]), (gdi, "SetTextColor", W.COLORREF, [W.HDC, W.COLORREF]), (gdi, "SetBkMode", ctypes.c_int, [W.HDC, ctypes.c_int]),
        (gdi, "CreateDIBSection", W.HBITMAP, [W.HDC, ctypes.POINTER(_Info), W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]),
        (gdi, "CreateFontW", W.HANDLE, [ctypes.c_int] * 5 + [W.DWORD] * 8 + [W.LPCWSTR])):
    getattr(lib, name).restype, getattr(lib, name).argtypes = res, args


class Picture:
    """The card in a bitmap of Windows, with real transparency around it."""
    def __init__(self, head, text, icon, k=1.0):
        from PIL import Image, ImageDraw, ImageFilter
        px = lambda v: round(v * k)
        self.w, self.h = px(WIDTH + 2 * EDGE), px(HEIGHT + 2 * EDGE)
        box = [px(EDGE), px(EDGE), px(EDGE + WIDTH), px(EDGE + HEIGHT)]
        big = Image.new("L", (self.w * 2, self.h * 2))
        ImageDraw.Draw(big).rounded_rectangle([v * 2 for v in box], px(20) * 2, fill=255)
        mask = big.resize((self.w, self.h), Image.LANCZOS)
        shade = mask.filter(ImageFilter.GaussianBlur(px(7))).point(lambda v: v * 45 // 100)
        im = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        im.putalpha(shade)
        im.paste(Image.new("RGBA", im.size, (43, 41, 45, 255)), mask=mask)
        try:
            logo = Image.open(icon).convert("RGBA").resize((px(44), px(44)), Image.LANCZOS)
            im.alpha_composite(logo, (box[0] + px(20), box[1] + px(20)))
        except OSError:
            pass
        alpha = im.getchannel("A").tobytes()
        r, g, b, a = im.convert("RGBa").split()  # UpdateLayeredWindow wants the colors already multiplied by the alpha
        raw = Image.merge("RGBA", (b, g, r, a)).tobytes()
        info = _Info(size=40, w=self.w, h=-self.h, planes=1, bits=32)
        bits = ctypes.c_void_p()
        self.dc = gdi.CreateCompatibleDC(None)
        self.bmp = gdi.CreateDIBSection(self.dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
        self.old = gdi.SelectObject(self.dc, self.bmp)
        ctypes.memmove(bits, raw, len(raw))
        gdi.SetBkMode(self.dc, 1)
        x = box[0] + px(80)
        self._text(head, px(17), 600, 0xEDEDED, W.RECT(x, box[1] + px(18), box[2] - px(20), box[1] + px(44)))
        self._text(text, px(15), 400, 0xBDB9BD, W.RECT(x, box[1] + px(43), box[2] - px(20), box[1] + px(68)))
        gdi.GdiFlush()
        done = bytearray(ctypes.string_at(bits, len(raw)))
        done[3::4] = alpha  # GDI text clears the alpha
        ctypes.memmove(bits, bytes(done), len(done))
        self.raw = bytes(done)

    def _text(self, s, size, weight, color, rect):
        font = gdi.CreateFontW(-size, 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 4, 0, "Segoe UI")  # 4: smooth in gray, no color edges
        old = gdi.SelectObject(self.dc, font)
        gdi.SetTextColor(self.dc, color)
        u32.DrawTextW(self.dc, s, -1, ctypes.byref(rect), 0x8000 | 0x800 | 0x20 | 0x4)  # ellipsis, no "&", one line, centered
        gdi.SelectObject(self.dc, old)
        gdi.DeleteObject(font)

    def free(self):
        gdi.SelectObject(self.dc, self.old)
        gdi.DeleteObject(self.bmp)
        gdi.DeleteDC(self.dc)


def _message(hwnd, msg, w, l):
    if msg in (0x201, 0x113, 0x10):  # click, time is up, a newer one
        u32.DestroyWindow(hwnd)
        return 0
    if msg == 0x21:  # MA_NOACTIVATE
        return 3
    if msg == 2:
        u32.PostQuitMessage(0)
        return 0
    return u32.DefWindowProcW(hwnd, msg, w, l)


_proc = PROC(_message)
_ready = []


def _run(head, text, icon, log):
    try:
        inst = k32.GetModuleHandleW(None)
        if not _ready:
            u32.RegisterClassW(ctypes.byref(_Class(proc=_proc, inst=inst, cursor=u32.LoadCursorW(None, 32512), name="NowbarWarning")))
            _ready.append(1)
        k = max(1.0, u32.GetDpiForSystem() / 96)
        area = W.RECT()
        u32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)
        pic = Picture(head, text, icon, k)
        x, y = area.left + (area.right - area.left - pic.w) // 2, area.top + round(6 * k)
        # layered, on top, out of the taskbar and never active
        hwnd = u32.CreateWindowExW(0x80000 | 0x8 | 0x80 | 0x8000000, "NowbarWarning", "Nowbar", 0x80000000, x, y, pic.w, pic.h, None, None, inst, None)
        try:
            # the promise is that it stays out of the live: if Windows refuses, it doesn't show at all
            if not hwnd or not u32.SetWindowDisplayAffinity(hwnd, EXCLUDE):
                log("warning not shown:", ctypes.get_last_error())
                if hwnd:
                    u32.DestroyWindow(hwnd)
                return
            u32.UpdateLayeredWindow(hwnd, None, ctypes.byref(W.POINT(x, y)), ctypes.byref(W.SIZE(pic.w, pic.h)), pic.dc,
                                    ctypes.byref(W.POINT(0, 0)), 0, ctypes.byref(_Blend(0, 0, 255, 1)), 2)
        finally:
            pic.free()
        _open["hwnd"] = hwnd
        u32.SetTimer(hwnd, 1, SECONDS * 1000, None)
        u32.ShowWindow(hwnd, 4)  # without activating
        msg = W.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.DispatchMessageW(ctypes.byref(msg))
    except Exception as e:  # a warning must never stop the music card
        log("warning error:", repr(e))
    finally:
        _open["hwnd"] = None


def show(head, text, icon, log=print):
    """Returns False when this Windows can't keep it out of captures."""
    if not supported():
        return False

    def go():
        with _one:
            _run(head, text, icon, log)
    if _open["hwnd"]:
        u32.PostMessageW(_open["hwnd"], 0x10, 0, 0)  # the newer one takes its place
    threading.Thread(target=go, daemon=True).start()
    return True
