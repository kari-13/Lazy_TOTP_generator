
import ctypes
import ctypes.util
import os
import time as _time
import base64

from pathlib import Path
from ctypes import (
    c_char_p,
    c_int,
    c_uint,
    c_size_t,
    c_int64,
    POINTER,
    c_char,
    create_string_buffer,
)

__all__ = [
    "load",
    "OathError",
    "totp_generate",
    "DEFAULT_STEP",
    "DEFAULT_DIGITS",
]

DEFAULT_STEP = 30
DEFAULT_DIGITS = 6

_lib = None
_dll_directory = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class OathError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"liboath error code: {code}")


def load(path=None):
    """Load liboath on Windows, macOS or Linux."""
    global _lib, _dll_directory

    if _lib is not None and path is None:
        return _lib

    if path is None:
        path = os.environ.get("LIBOATH_PATH")

    if path is None:
        if os.name == "nt":
            path = PROJECT_ROOT /"dynamic_libs"/ "liboath-0.dll"

        else:
            path = (
                ctypes.util.find_library("oath")
                or next(
                    (
                        str(p)
                        for p in (
                            PROJECT_ROOT/"dymamic_libs"/ "liboath.dylib",
                            PROJECT_ROOT / "liboath.so",
                            Path("/opt/homebrew/lib/liboath.dylib"),
                            Path("/usr/local/lib/liboath.dylib"),
                        )
                        if p.exists()
                    ),
                    None,
                )
            )

    if path is None:
        raise OSError("liboath dynamic library not found.")

    path = Path(path).resolve()

    if os.name == "nt":
        if hasattr(os, "add_dll_directory"):
            _dll_directory = os.add_dll_directory(str(path.parent))

    _lib = ctypes.CDLL(str(path))

    _declare()

    return _lib


def _declare():
    """Declare the C function signatures."""
    TT = c_int64

    _lib.oath_totp_generate.argtypes = [
        c_char_p,
        c_size_t,
        TT,
        c_uint,
        TT,
        c_uint,
        POINTER(c_char),
    ]

    _lib.oath_totp_generate.restype = c_int


def _need():
    if _lib is None:
        load()

    return _lib


def _sanitize_and_decode_base32(secret_str: str) -> bytes:
    """Normalize and decode a Base32 secret."""
    cleaned = (
        secret_str
        .replace(" ", "")
        .replace("-", "")
        .upper()
    )

    missing_padding = len(cleaned) % 8

    if missing_padding:
        cleaned += "=" * (8 - missing_padding)

    return base64.b32decode(cleaned)


def totp_generate(
    secret,
    now=None,
    step=DEFAULT_STEP,
    start_offset=0,
    digits=DEFAULT_DIGITS,
) -> str:
    """Generate a TOTP token."""

    if isinstance(secret, str):
        secret_bytes = _sanitize_and_decode_base32(secret)
    else:
        secret_bytes = bytes(secret)

    now_ts = int(_time.time()) if now is None else int(now)

    out_buf = create_string_buffer(digits + 1)

    rc = _need().oath_totp_generate(
        secret_bytes,
        len(secret_bytes),
        now_ts,
        step,
        start_offset,
        digits,
        out_buf,
    )

    if rc < 0:
        raise OathError(rc)

    return out_buf.value.decode("ascii")


if __name__ == "__main__":
    load()

    print(
        "Generated TOTP:",
        totp_generate("JBSW Y3DP EHPK 3PXP"),
    )
