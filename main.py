
import sys
import getpass
import base64
import time

from ansi_ec import ANSI
import ansi_ec

from lazytotp import storage
from lazytotp import oath
from lazytotp import crypto


class LazyTOTPUI:

    def __init__(self):
        self.store = storage.Storage()
        self.running = True
        self.crypto = None

    # -------------------------
    # Vault utilities
    # -------------------------

    def _prepare_vault(self):
        """Migrate old vault structures without changing account values."""

        if not isinstance(self.store.data, dict):
            raise ValueError("Invalid vault structure.")

        if "accounts" not in self.store.data:
            old_data = {
                key: value
                for key, value in self.store.data.items()
                if key not in ("timestamp", "last_modified")
            }

            self.store.data = {"accounts": old_data}
            self.store.write()

        elif not isinstance(self.store.data["accounts"], dict):
            raise ValueError("Invalid vault accounts structure.")

    @property
    def accounts(self):
        return self.store.data["accounts"]

    def save(self):
        self.store.write()

    def check_account(self, name):
        return name in self.accounts

    def get_secret(self, name):
        return self.accounts.get(name)

    # -------------------------
    # Encryption utilities
    # -------------------------

    def encrypt_secret(self, secret: str) -> str:
        """Encrypt a TOTP secret and return a Base64 string."""

        if self.crypto is None or self.crypto.key is None:
            raise RuntimeError("Encryption key is not initialized.")

        self.crypto.secret = secret
        encrypted = self.crypto.encrypt()

        return base64.b64encode(encrypted).decode("utf-8")

    def decrypt_secret(self, encrypted_secret: str) -> str:
        """Decrypt a stored TOTP secret."""

        if self.crypto is None or self.crypto.key is None:
            raise RuntimeError("Encryption key is not initialized.")

        if not isinstance(encrypted_secret, str):
            raise ValueError("Invalid encrypted secret.")

        encrypted_bytes = base64.b64decode(
            encrypted_secret,
            validate=True
        )

        return self.crypto.decrypt(encrypted_bytes)

    # -------------------------
    # Terminal utilities
    # -------------------------

    def clear(self):
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

    def header(self, subtitle="Local TOTP Authenticator"):
        self.clear()
        ansi_ec.banner()

        sys.stdout.write(
            f"\n  {ANSI.FG_CYAN}{subtitle}{ANSI.RESET}\n"
        )

        sys.stdout.write("  " + "-" * 35 + "\n")
        sys.stdout.flush()

    def pause(self):
        try:
            input(
                f"\n{ANSI.FG_CYAN}Press ENTER to continue..."
                f"{ANSI.RESET}"
            )

        except (EOFError, KeyboardInterrupt):
            self.running = False

    def message(self, text, error=False):
        self.header()

        color = ANSI.FG_RED if error else ANSI.FG_GREEN

        sys.stdout.write(
            f"\n  {color}{text}{ANSI.RESET}\n"
        )

        sys.stdout.flush()
        self.pause()

    # -------------------------
    # First-time initialization
    # -------------------------

    def first_login(self):

        self.header("Create Your Vault")

        sys.stdout.write("\n  No vault found.")

        try:
            password = getpass.getpass(
                "\n  Enter master password: "
            )

            confirm = getpass.getpass(
                "  Confirm master password: "
            )

        except (EOFError, KeyboardInterrupt):
            self.running = False
            return

        if not password:
            self.message("Password cannot be empty.", True)
            return

        if password != confirm:
            self.message("Passwords do not match.", True)
            return

        try:
            self.crypto = crypto.Crypto(password, "")

            # Create verification file and derive encryption key.
            self.crypto.create_password_file()

            # Initialize empty vault.
            self.store.data = {"accounts": {}}
            self.store.write()

            self.message("Vault initialized successfully.")

            if self.running:
                self.menu()

        except Exception as exc:
            self.message(
                f"Vault initialization failed: {exc}",
                True
            )

    # -------------------------
    # Login
    # -------------------------

    def login(self):

        self.header("Welcome Back")

        try:
            password = getpass.getpass(
                "\n  Enter master password: "
            )

        except (EOFError, KeyboardInterrupt):
            self.running = False
            return

        try:
            self.crypto = crypto.Crypto(password, "")

            # Authenticate before modifying vault data.
            if not self.crypto.verify_password():
                self.message("Incorrect password.", True)
                return

            # verify_password() already derives the key.
            self._prepare_vault()

            self.message("Login successful.")

            if self.running:
                self.menu()

        except Exception as exc:
            self.message(
                f"Login failed: {exc}",
                True
            )

    # -------------------------
    # Main menu
    # -------------------------

    def menu(self):

        actions = {
            "1": self.view_accounts,
            "2": self.add_account,
            "3": self.delete_account,
            "4": self.generate_otp,
            "5": self.exit,
        }

        while self.running:

            try:
                self.header()

                sys.stdout.write(f"""
  {ANSI.BG_BRIGHT_CYAN}{ANSI.FG_BLUE} [1] View Accounts   {ANSI.RESET}
  {ANSI.BG_BLUE}{ANSI.FG_MAGENTA} [2] Add Account     {ANSI.RESET}
  {ANSI.BG_BRIGHT_RED}{ANSI.FG_BRIGHT_YELLOW} [3] Delete Account  {ANSI.RESET}
  {ANSI.BG_MAGENTA}{ANSI.FG_BRIGHT_YELLOW} [4] Generate OTP    {ANSI.RESET}
  {ANSI.BG_RED}{ANSI.FG_BRIGHT_YELLOW} [5] Exit            {ANSI.RESET}

""")

                sys.stdout.flush()

                choice = input(
                    "  Select an option: "
                ).strip()

                action = actions.get(choice)

                if action:
                    action()

                else:
                    self.message("Invalid menu option.", True)

            except (KeyboardInterrupt, EOFError):
                self.exit()

            except Exception as exc:
                self.message(
                    f"Unexpected error: {exc}",
                    True
                )

    # -------------------------
    # View accounts
    # -------------------------

    def view_accounts(self):

        self.header("Your Accounts")

        accounts = self.accounts

        if not accounts:
            sys.stdout.write("\n  No accounts found.\n")

        else:
            sys.stdout.write(
                f"\n  Total accounts: {len(accounts)}\n\n"
            )

            for index, name in enumerate(accounts, start=1):
                sys.stdout.write(
                    f"  {index:02}. {name:<22} {'*' * 8}\n"
                )

        sys.stdout.flush()
        self.pause()

    # -------------------------
    # Add account
    # -------------------------

    def add_account(self):

        self.header("Add Account")

        try:
            name = input(
                "\n  Account name: "
            ).strip()

            if not name:
                self.message("Account name cannot be empty.", True)
                return

            if name in self.accounts:
                self.message(
                    "An account with that name already exists.",
                    True
                )
                return

            secret = getpass.getpass(
                "  TOTP secret: "
            ).strip().replace(" ", "").upper()

            if not secret:
                self.message("Secret cannot be empty.", True)
                return

            # Validate the Base32 secret.
            oath._sanitize_and_decode_base32(secret)

            # Encrypt the original Base32 string.
            encrypted_secret = self.encrypt_secret(secret)

            # Store encrypted data.
            self.accounts[name] = encrypted_secret

            self.save()

            self.message("Account added successfully.")

        except (EOFError, KeyboardInterrupt):
            self.running = False

        except Exception as exc:
            self.message(
                f"Could not add account: {exc}",
                True
            )

    # -------------------------
    # Delete account
    # -------------------------

    def delete_account(self):

        self.header("Delete Account")

        try:
            name = input(
                "\n  Account name: "
            ).strip()

            if not name:
                self.message("Account name cannot be empty.", True)
                return

            if not self.check_account(name):
                self.message("Account does not exist.", True)
                return

            confirm = input(
                f"\n  Delete '{name}'? (y/N): "
            ).strip().lower()

            if confirm != "y":
                self.message("Deletion cancelled.")
                return

            del self.accounts[name]

            self.save()

            self.message("Account deleted successfully.")

        except (EOFError, KeyboardInterrupt):
            self.running = False

        except Exception as exc:
            self.message(
                f"Deletion failed: {exc}",
                True
            )

    # -------------------------
    # Generate OTP
    # -------------------------

    def generate_otp(self):

        self.header("Generate OTP")

        try:
            name = input(
                "\n  Account name: "
            ).strip()

            if not name:
                self.message("Account name cannot be empty.", True)
                return

            if not self.check_account(name):
                self.message("Account does not exist.", True)
                return

            # Retrieve encrypted secret.
            encrypted_secret = self.get_secret(name)

            if not encrypted_secret:
                self.message(
                    "Account has no valid secret.",
                    True
                )
                return

            # Decrypt the stored Base32 string.
            secret = self.decrypt_secret(encrypted_secret)

            # Decode Base32 secret.
            sanitized_secret = oath._sanitize_and_decode_base32(
                secret
            )

            # Display instructions once.
            sys.stdout.write(
                "\n  Press Ctrl+C to return to the main menu.\n\n"
            )

            # Initial display.
            sys.stdout.write(
                f"  Account : {name}\n"
                f"  OTP     : \n"
                f"  Expires in: \n"
            )

            sys.stdout.flush()

            try:
                while True:

                    otp = oath.totp_generate(sanitized_secret)

                    now = int(time.time())
                    remaining = 30 - (now % 30)

                    # Move up three lines and redraw them.
                    sys.stdout.write(
                        "\033[3A"
                        "\r\033[2K"
                        f"  Account : {name}\n"
                        "\r\033[2K"
                        f"  OTP     : {ANSI.FG_GREEN}{otp}{ANSI.RESET}\n"
                        "\r\033[2K"
                        f"  Expires in: {remaining}s\n"
                    )

                    sys.stdout.flush()

                    time.sleep(1)

            except KeyboardInterrupt:
                sys.stdout.write(
                    f"\n  {ANSI.FG_BRIGHT_RED}"
                    f"OTP generation stopped."
                    f"{ANSI.RESET}\n"
                )
                sys.stdout.flush()

        except (EOFError, KeyboardInterrupt):
            sys.stdout.write("\n")
            sys.stdout.flush()

        except Exception as exc:
            self.message(
                f"OTP generation failed: {exc}",
                True
            )

    # -------------------------
    # Exit
    # -------------------------

    def exit(self):

        self.running = False

        self.header()

        sys.stdout.write(
            f"\n  {ANSI.FG_GREEN}Vault session closed."
            f"{ANSI.RESET}\n\n"
        )

        sys.stdout.flush()


# -------------------------
# Application entry point
# -------------------------

if __name__ == "__main__":

    try:
        ui = LazyTOTPUI()

        # Check existence before modifying storage.
        if ui.store.does_vault_exists():
            ui.login()

        else:
            ui.first_login()

    except KeyboardInterrupt:
        sys.stdout.write("\n\nSession interrupted.\n")
        sys.stdout.flush()

    except Exception as exc:
        sys.stdout.write(
            f"\nFatal error: {exc}\n"
        )

        sys.stdout.flush()
        sys.exit(1)
