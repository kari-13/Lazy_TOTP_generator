
import ctypes
import ctypes.util
import os
import sys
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


# =====================================================================
# C Function Declarations
# =====================================================================

def _declare():
    """Declare liboath function signatures."""

    global _lib

    if _lib is None:
        raise RuntimeError("liboath has not been loaded.")

    _lib.oath_totp_generate.argtypes = [
        POINTER(c_char),  # secret
        c_size_t,         # secret length
        c_int64,          # current timestamp
        c_uint,           # time step
        c_int64,          # start offset
        c_uint,           # number of digits
        POINTER(c_char),  # output buffer
    ]

    _lib.oath_totp_generate.restype = c_int


# =====================================================================
# Library Loader
# =====================================================================

def load(path=None):
    """Load liboath on Windows, macOS or Linux."""

    global _lib, _dll_directory

    if _lib is not None and path is None:
        return _lib

    if path is None:
        path = os.environ.get("LIBOATH_PATH")

    explicit_path = path is not None

    if path is None:

        if os.name == "nt":
            candidates = [
                PROJECT_ROOT / "dynamic_libs" / "liboath-0.dll",
            ]

        elif sys.platform == "darwin":
            candidates = [
                PROJECT_ROOT / "dynamic_libs" / "liboath.dylib",
                Path("/opt/homebrew/lib/liboath.dylib"),
                Path("/usr/local/lib/liboath.dylib"),
            ]

        else:
            candidates = [
                PROJECT_ROOT / "dynamic_libs" / "liboath.so",
                PROJECT_ROOT / "dynamic_libs" / "liboath.so.0",
                Path("/usr/lib/liboath.so"),
                Path("/usr/lib/liboath.so.0"),
                Path("/usr/lib64/liboath.so"),
            ]

        path = next(
            (candidate for candidate in candidates if candidate.is_file()),
            None,
        )

        if path is None:
            path = ctypes.util.find_library("oath")

            if path is None:
                raise OSError("liboath dynamic library not found.")

    # Explicit paths must exist. find_library() results may be sonames.
    if explicit_path:
        path = Path(path)

        if not path.is_file():
            raise OSError(f"liboath library not found: {path}")

        library_path = str(path.resolve())

    elif isinstance(path, Path):
        library_path = str(path.resolve())

    else:
        library_path = str(path)

    # Windows needs the DLL dependency directory registered.
    if os.name == "nt" and isinstance(path, Path):

        if _dll_directory is not None:
            _dll_directory.close()

        _dll_directory = os.add_dll_directory(
            str(path.resolve().parent)
        )

    _lib = ctypes.CDLL(library_path)

    _declare()

    return _lib


# =====================================================================
# Library Access
# =====================================================================

def _need():
    if _lib is None:
        load()

    return _lib


# =====================================================================
# Base32 Handling
# =====================================================================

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


# =====================================================================
# TOTP Generation
# =====================================================================

def totp_generate(
    secret,
    now=None,
    step=DEFAULT_STEP,
    start_offset=0,
    digits=DEFAULT_DIGITS,
) -> str:
    """Generate a TOTP token using liboath."""

    if isinstance(secret, str):
        secret_bytes = _sanitize_and_decode_base32(secret)
    else:
        secret_bytes = bytes(secret)

    if step <= 0:
        raise ValueError("Step must be positive.")

    if not 1 <= digits <= 10:
        raise ValueError("Digits must be between 1 and 10.")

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


# =====================================================================
# Manual Test
# =====================================================================

if __name__ == "__main__":

    load()

    print(
        "Generated TOTP:",
        totp_generate("JBSW Y3DP EHPK 3PXP"),
    )
