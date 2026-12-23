\
import os
import sys
from pathlib import Path

import pytest
from cryptography.fernet import InvalidToken

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from lazytotp.crypto import Crypto


def test_encrypt_decrypt():
    salt = os.urandom(16)

    crypto = Crypto("correct password", "hello world")
    crypto.derive_key(salt)

    encrypted = crypto.encrypt()
    decrypted = crypto.decrypt(encrypted)

    assert decrypted == "hello world"


def test_same_password_same_salt():
    salt = os.urandom(16)

    a = Crypto("password", "secret")
    b = Crypto("password", "secret")

    a.derive_key(salt)
    b.derive_key(salt)

    assert a.key == b.key


def test_different_salt():
    a = Crypto("password", "secret")
    b = Crypto("password", "secret")

    a.derive_key(os.urandom(16))
    b.derive_key(os.urandom(16))

    assert a.key != b.key


def test_wrong_password():
    salt = os.urandom(16)

    correct = Crypto("correct password", "secret")
    correct.derive_key(salt)

    encrypted = correct.encrypt()

    wrong = Crypto("wrong password")
    wrong.derive_key(salt)

    with pytest.raises(InvalidToken):
        wrong.decrypt(encrypted)


def test_tampering():
    crypto = Crypto("password", "secret")
    crypto.derive_key(os.urandom(16))

    encrypted = crypto.encrypt()

    tampered = bytearray(encrypted)
    tampered[10] ^= 1

    with pytest.raises(InvalidToken):
        crypto.decrypt(bytes(tampered))


def test_empty_password():
    with pytest.raises(ValueError):
        Crypto("")


def test_encrypt_without_key():
    crypto = Crypto("password", "secret")

    with pytest.raises(ValueError):
        crypto.encrypt()


def test_decrypt_without_key():
    crypto = Crypto("password")

    with pytest.raises(ValueError):
        crypto.decrypt(b"invalid")


# -------------------------
# Portable password file
# -------------------------

def test_create_password_file(tmp_path):
    crypto = Crypto("password")
    crypto.password_file = tmp_path / ".password"

    assert crypto.create_password_file() is True

    data = crypto.password_file.read_bytes()

    assert data[:4] == b"LT01"
    assert len(data) > 20


def test_verify_password(tmp_path):
    crypto = Crypto("correct password")
    crypto.password_file = tmp_path / ".password"

    crypto.create_password_file()

    login = Crypto("correct password")
    login.password_file = crypto.password_file

    assert login.verify_password() is True


def test_verify_wrong_password(tmp_path):
    crypto = Crypto("correct password")
    crypto.password_file = tmp_path / ".password"

    crypto.create_password_file()

    login = Crypto("wrong password")
    login.password_file = crypto.password_file

    assert login.verify_password() is False



def test_tampered_password_file(tmp_path):
    crypto = Crypto("correct_password")
    crypto.password_file = tmp_path / ".password"

    crypto.create_password_file()

    original_data = crypto.password_file.read_bytes()

    # Modify the salt, not the magic header.
    tampered_data = bytearray(original_data)
    tampered_data[4] ^= 0x01

    crypto.password_file.write_bytes(tampered_data)

    verifier = Crypto("correct_password")
    verifier.password_file = crypto.password_file

    assert verifier.verify_password() is False



def test_missing_password_file(tmp_path):
    crypto = Crypto("password")
    crypto.password_file = tmp_path / ".password"

    assert crypto.verify_password() is False


def test_existing_password_file_not_overwritten(tmp_path):
    crypto = Crypto("password")
    crypto.password_file = tmp_path / ".password"

    crypto.create_password_file()

    original = crypto.password_file.read_bytes()

    with pytest.raises(FileExistsError):
        crypto.create_password_file()

    assert crypto.password_file.read_bytes() == original
