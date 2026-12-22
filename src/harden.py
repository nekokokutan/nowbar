"""Run on the finished .exe, before publishing: harden.py <file>
PyInstaller's starter loads two Visual C++ files by name, and Windows looks for them next to the .exe first.
Both names become KERNEL32.dll, which only ever comes from Windows."""
import sys

path = sys.argv[1]
with open(path, "rb") as f:
    data = f.read()
for name in ("VCRUNTIME140.dll", "VCRUNTIME140_1.dll"):
    old = (name + "\0").encode("utf-16-le")
    if data.count(old) != 1:
        sys.exit(f"{name}: expected once in the starter, found {data.count(old)}")
    data = data.replace(old, "KERNEL32.dll".encode("utf-16-le").ljust(len(old), b"\0"))
with open(path, "wb") as f:
    f.write(data)
print("starter hardened")
