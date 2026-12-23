
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from lazytotp import oath
from lazytotp.oath import (
    totp_generate,
    _sanitize_and_decode_base32,
    OathError,
    load,
    DEFAULT_STEP,
    DEFAULT_DIGITS,
)


# =====================================================================
# Library State Isolation
# =====================================================================

@pytest.fixture(autouse=True)
def reset_library_state():
    """Prevent library caching between tests."""

    oath._lib = None

    if oath._dll_directory is not None:
        oath._dll_directory.close()
        oath._dll_directory = None

    yield

    oath._lib = None

    if oath._dll_directory is not None:
        oath._dll_directory.close()
        oath._dll_directory = None


# =====================================================================
# Secret Sanitization & Base32 Decoding Tests
# =====================================================================

def test_clean_base32_string():
    secret = "JBSWY3DPEHPK3PXP"

    decoded = _sanitize_and_decode_base32(secret)

    assert isinstance(decoded, bytes)
    assert decoded == b"Hello!\xde\xad\xbe\xef"


@pytest.mark.parametrize("raw_input", [
    "jbsw y3dp ehpk 3pxp",
    "JBSW-Y3DP-EHPK-3PXP",
    "  jbswy3dpehpk3pxp  ",
    "jbsw-y3dp ehpk3pxp",
])
def test_sanitization_formatting_variations(raw_input):
    expected = _sanitize_and_decode_base32(
        "JBSWY3DPEHPK3PXP"
    )

    assert _sanitize_and_decode_base32(raw_input) == expected


def test_missing_padding_handling():
    unpadded = "JBSWY3DPEHPK3PX"

    decoded = _sanitize_and_decode_base32(unpadded)

    assert isinstance(decoded, bytes)


def test_invalid_base32_character_raises():
    with pytest.raises(Exception):
        _sanitize_and_decode_base32("INVALID_BASE32_!!!")


# =====================================================================
# TOTP Generation Tests (Mocking C Library)
# =====================================================================

@pytest.fixture
def mock_c_lib(monkeypatch):
    """Mock the underlying C library."""

    mock_lib = MagicMock()

    monkeypatch.setattr(
        oath,
        "_need",
        lambda: mock_lib
    )

    return mock_lib


def test_successful_generation_from_string(mock_c_lib):

    def fake_c_totp(
        secret, secret_len, now,
        step, start_offset, digits, out_buf
    ):
        out_buf.value = b"123456"
        return 0

    mock_c_lib.oath_totp_generate.side_effect = fake_c_totp

    result = totp_generate(
        "JBSWY3DPEHPK3PXP",
        now=1700000000
    )

    assert result == "123456"

    mock_c_lib.oath_totp_generate.assert_called_once()

    args = mock_c_lib.oath_totp_generate.call_args[0]

    assert args[2] == 1700000000
    assert args[3] == DEFAULT_STEP
    assert args[5] == DEFAULT_DIGITS


def test_successful_generation_from_bytes(mock_c_lib):

    def fake_c_totp(
        secret, secret_len, now,
        step, start_offset, digits, out_buf
    ):
        out_buf.value = b"654321"
        return 0

    mock_c_lib.oath_totp_generate.side_effect = fake_c_totp

    raw_bytes = b"12345678901234567890"

    result = totp_generate(
        raw_bytes,
        now=1700000000
    )

    assert result == "654321"


def test_custom_parameters(mock_c_lib):

    def fake_c_totp(
        secret, secret_len, now,
        step, start_offset, digits, out_buf
    ):
        out_buf.value = b"12345678"
        return 0

    mock_c_lib.oath_totp_generate.side_effect = fake_c_totp

    result = totp_generate(
        "JBSWY3DPEHPK3PXP",
        now=1000,
        step=60,
        start_offset=10,
        digits=8
    )

    assert result == "12345678"

    args = mock_c_lib.oath_totp_generate.call_args[0]

    assert args[2] == 1000
    assert args[3] == 60
    assert args[4] == 10
    assert args[5] == 8


def test_library_error_raises_oath_error(mock_c_lib):

    mock_c_lib.oath_totp_generate.return_value = -1

    with pytest.raises(OathError) as exc_info:
        totp_generate("JBSWY3DPEHPK3PXP")

    assert exc_info.value.code == -1


# =====================================================================
# Library Loader Tests
# =====================================================================

def test_missing_library_raises_os_error(tmp_path):

    missing_library = tmp_path / "missing_library.so"

    with pytest.raises(OSError, match="liboath library not found"):
        load(missing_library)


def test_no_library_found(monkeypatch):

    monkeypatch.setattr(
        Path,
        "is_file",
        lambda self: False
    )

    monkeypatch.setattr(
        oath.ctypes.util,
        "find_library",
        lambda name: None
    )

    with patch.dict(os.environ, {}, clear=True):

        with pytest.raises(
            OSError,
            match="liboath dynamic library not found"
        ):
            load()


def test_successful_load_custom_path(tmp_path):

    library_path = tmp_path / "liboath_test.so"
    library_path.touch()

    mock_instance = MagicMock()

    with patch.object(
        oath.ctypes,
        "CDLL",
        return_value=mock_instance
    ) as mock_cdll:

        result = load(library_path)

    assert result is mock_instance

    mock_cdll.assert_called_once_with(
        str(library_path.resolve())
    )
