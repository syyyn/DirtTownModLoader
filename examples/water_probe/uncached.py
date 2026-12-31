"""Read a file over SMB without the client's cache (FILE_FLAG_NO_BUFFERING), so a log that a Linux/Proton guest writes
locally is read as it is now. A plain read can return a stale cached copy: the Samba server does not tell this PC
when the file changes on its own disk.

    python uncached.py PATH [OUT]
"""
import ctypes
import sys
from ctypes import wintypes

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                            wintypes.DWORD, wintypes.HANDLE]
k32.ReadFile.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
k32.VirtualAlloc.restype = wintypes.LPVOID
k32.VirtualAlloc.argtypes = [wintypes.LPVOID, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
k32.VirtualFree.argtypes = [wintypes.LPVOID, ctypes.c_size_t, wintypes.DWORD]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
GENERIC_READ, SHARE_ALL, OPEN_EXISTING = 0x80000000, 0x7, 3
FILE_FLAG_NO_BUFFERING, FILE_FLAG_SEQUENTIAL_SCAN = 0x20000000, 0x08000000
CHUNK = 1 << 20   # a multiple of any sector size


def read_uncached(path):
    h = k32.CreateFileW(path, GENERIC_READ, SHARE_ALL, None, OPEN_EXISTING, FILE_FLAG_NO_BUFFERING | FILE_FLAG_SEQUENTIAL_SCAN, None)
    if h in (None, wintypes.HANDLE(-1).value):
        raise OSError(ctypes.get_last_error(), "CreateFileW failed", path)
    buf = k32.VirtualAlloc(None, CHUNK, 0x3000, 0x04)   # page aligned
    out = bytearray()
    try:
        while True:
            n = wintypes.DWORD(0)
            if not k32.ReadFile(h, buf, CHUNK, ctypes.byref(n), None):
                raise OSError(ctypes.get_last_error(), "ReadFile failed", path)
            if n.value == 0:
                break
            out += ctypes.string_at(buf, n.value)
            if n.value < CHUNK:
                break
    finally:
        k32.VirtualFree(buf, 0, 0x8000)
        k32.CloseHandle(h)
    return bytes(out)


if __name__ == "__main__":
    data = read_uncached(sys.argv[1])
    if len(sys.argv) > 2:
        open(sys.argv[2], "wb").write(data)
    text = data.decode("utf-8", "replace")
    print(f"{len(data)} bytes, {data.count(0)} zero bytes, {text.count(chr(10))} lines")
