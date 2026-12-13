
import os

import pytest
from cryptography.fernet import InvalidToken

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

    encrypted = bytearray(crypto.encrypt())

    encrypted[-1] ^= 1

    with pytest.raises(InvalidToken):
        crypto.decrypt(bytes(encrypted))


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
