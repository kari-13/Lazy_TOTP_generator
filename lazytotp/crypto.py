
import os
import base64
import secrets
from pathlib import Path

import keyring

from argon2 import low_level
from cryptography.fernet import Fernet, InvalidToken


class Crypto:
    """Argon2id key derivation and Fernet encryption."""

    SERVICE_NAME = "lazy_totp"
    VERIFICATION_STRING = "lazy_totp_password_verification"

    def __init__(self, password: str, secret: str = ""):
        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")

        self.password = password
        self.secret = secret
        self.key = None
        self.salt = None

        # Keep the password file path consistent during this session.
        self.password_file = Path(".password").resolve()

    # -------------------------
    # Key derivation
    # -------------------------

    def derive_key(self, salt: bytes) -> bytes:
        """Derive a Fernet-compatible key using Argon2id."""

        if not isinstance(salt, bytes) or len(salt) != 16:
            raise ValueError("Invalid salt.")

        self.salt = salt

        raw_key = low_level.hash_secret_raw(
            secret=self.password.encode("utf-8"),
            salt=salt,
            time_cost=3,
            memory_cost=65536,
            parallelism=4,
            hash_len=32,
            type=low_level.Type.ID,
        )

        self.key = base64.urlsafe_b64encode(raw_key)

        return self.key

    # -------------------------
    # Encryption
    # -------------------------

    def encrypt(self) -> bytes:
        """Encrypt the current secret."""

        if self.key is None:
            raise ValueError("Key has not been derived.")

        cipher = Fernet(self.key)

        return cipher.encrypt(self.secret.encode("utf-8"))

    def decrypt(self, encrypted_thing: bytes) -> str:
        """Decrypt an encrypted value."""

        if self.key is None:
            raise ValueError("Key has not been derived.")

        cipher = Fernet(self.key)

        return cipher.decrypt(encrypted_thing).decode("utf-8")

    # -------------------------
    # Salt management
    # -------------------------

    @staticmethod
    def get_salt(user: str = "user") -> bytes | None:
        """Retrieve an existing salt without creating one."""

        encoded_salt = keyring.get_password(
            Crypto.SERVICE_NAME,
            user
        )

        if encoded_salt is None:
            return None

        try:
            salt = base64.urlsafe_b64decode(encoded_salt)

        except Exception as exc:
            raise ValueError("Invalid stored salt.") from exc

        if len(salt) != 16:
            raise ValueError("Invalid stored salt length.")

        return salt

    @staticmethod
    def create_get_salt(user: str = "user") -> bytes:
        """Retrieve an existing salt or create a new one."""

        salt = Crypto.get_salt(user)

        if salt is not None:
            return salt

        salt = secrets.token_bytes(16)

        encoded_salt = base64.urlsafe_b64encode(
            salt
        ).decode("utf-8")

        keyring.set_password(
            Crypto.SERVICE_NAME,
            user,
            encoded_salt
        )

        # Verify that the keyring actually stored it.
        stored_salt = Crypto.get_salt(user)

        if stored_salt != salt:
            raise RuntimeError("Could not save salt to keyring.")

        return salt

    # -------------------------
    # Password initialization
    # -------------------------

    def create_password_file(self, user: str = "user"):
        """Create the password verification file."""

        # Never overwrite an existing password file.
        if self.password_file.exists():
            raise FileExistsError(
                "Password verification file already exists."
            )

        salt = self.create_get_salt(user)

        self.derive_key(salt)

        self.secret = self.VERIFICATION_STRING

        encrypted_data = self.encrypt()

        # Exclusive creation prevents accidental overwriting.
        with open(self.password_file, "xb") as file:
            file.write(encrypted_data)

        return True

    # -------------------------
    # Password verification
    # -------------------------

    def verify_password(self, user: str = "user") -> bool:
        """Verify password without creating or modifying credentials."""

        try:
            if not self.password_file.is_file():
                return False

            salt = self.get_salt(user)

            # Missing salt means authentication cannot proceed.
            if salt is None:
                return False

            with open(self.password_file, "rb") as file:
                encrypted_data = file.read()

            if not encrypted_data:
                return False

            self.derive_key(salt)

            decrypted = self.decrypt(encrypted_data)

            return decrypted == self.VERIFICATION_STRING

        except (InvalidToken, FileNotFoundError, ValueError, TypeError):
            return False
