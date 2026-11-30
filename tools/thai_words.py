from __future__ import annotations

import ctypes
from functools import lru_cache

WORD_BREAK = 1


@lru_cache(maxsize=1)
def _icu() -> ctypes.CDLL:
    library = ctypes.CDLL("icu.dll")
    library.ubrk_open.restype = ctypes.c_void_p
    library.ubrk_open.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int32,
                                  ctypes.POINTER(ctypes.c_int)]
    library.ubrk_next.argtypes = [ctypes.c_void_p]
    library.ubrk_close.argtypes = [ctypes.c_void_p]
    return library


def split(text: str) -> list[str]:
    if not text:
        return []
    encoded = text.encode("utf-16-le")
    buffer = ctypes.create_string_buffer(encoded)
    status = ctypes.c_int(0)
    library = _icu()
    breaker = library.ubrk_open(WORD_BREAK, b"th", buffer, len(encoded) // 2, ctypes.byref(status))
    if status.value > 0:
        raise OSError("ตัดคำไม่ได้ ICU status %d" % status.value)
    found, start = [], 0
    while (end := library.ubrk_next(breaker)) != -1:
        found.append(encoded[start * 2:end * 2].decode("utf-16-le"))
        start = end
    library.ubrk_close(breaker)
    return found
