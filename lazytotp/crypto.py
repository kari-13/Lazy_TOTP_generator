
import base64
import secrets
from pathlib import Path

from argon2 import low_level
from cryptography.fernet import Fernet, InvalidToken


class Crypto:
    """Argon2id key derivation and Fernet encryption."""

    VERIFICATION_STRING = "lazy_totp_password_verification"
    FILE_MAGIC = b"LT01"
    SALT_LENGTH = 16
    HEADER_LENGTH = 20

    def __init__(self, password: str, secret: str = ""):
        if not isinstance(password, str) or not password:
            raise ValueError("Password cannot be empty.")

        self.password = password
        self.secret = secret
        self.key = None
        self.salt = None

        self.password_file = Path(".password").resolve()

    # -------------------------
    # Key derivation
    # -------------------------

    def derive_key(self, salt: bytes) -> bytes:
        """Derive a Fernet-compatible key using Argon2id."""

        if not isinstance(salt, bytes) or len(salt) != self.SALT_LENGTH:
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

        return Fernet(self.key).encrypt(
            self.secret.encode("utf-8")
        )

    def decrypt(self, encrypted_thing: bytes) -> str:
        """Decrypt an encrypted value."""

        if self.key is None:
            raise ValueError("Key has not been derived.")

        return Fernet(self.key).decrypt(
            encrypted_thing
        ).decode("utf-8")

    # -------------------------
    # Password initialization
    # -------------------------

    def create_password_file(self) -> bool:
        """Create a portable password verification file."""

        if self.password_file.exists():
            raise FileExistsError(
                "Password verification file already exists."
            )

        salt = secrets.token_bytes(self.SALT_LENGTH)

        self.derive_key(salt)

        self.secret = self.VERIFICATION_STRING

        encrypted_data = self.encrypt()

        data = (
            self.FILE_MAGIC
            + salt
            + encrypted_data
        )

        self.password_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Exclusive creation prevents overwriting.
        with self.password_file.open("xb") as file:
            file.write(data)

        return True

    # -------------------------
    # Password verification
    # -------------------------

    def verify_password(self) -> bool:
        """Verify the password using the portable .password file."""

        try:
            if not self.password_file.is_file():
                return False

            data = self.password_file.read_bytes()

            if len(data) <= self.HEADER_LENGTH:
                return False

            if data[:4] != self.FILE_MAGIC:
                return False

            salt = data[4:self.HEADER_LENGTH]
            encrypted_data = data[self.HEADER_LENGTH:]

            # Essential: derive the correct key before decryption.
            self.derive_key(salt)

            decrypted = self.decrypt(encrypted_data)

            return decrypted == self.VERIFICATION_STRING

        except (
            InvalidToken,
            OSError,
            ValueError,
            TypeError,
            UnicodeDecodeError,
        ):
            return False
