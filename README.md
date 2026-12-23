# Lazy_TOTP_generator

> A lightweight, local-first TOTP authenticator for the terminal.

LazyTOTP is an open-source desktop authenticator designed for people who want a simple, privacy-friendly way to generate TOTP codes without relying on a smartphone.

It uses **liboath** as its TOTP backend and provides a clean Python interface with an encrypted local vault.

---

## Why?

Many authenticators assume you have a smartphone.

LazyTOTP exists for users who:

* Prefer desktop authentication.
* Don't always have access to a phone.
* Want an open-source solution.
* Want full control over where their encrypted vault is stored.

---

## Features

* 🔐 Local encrypted vault
* 🔢 RFC 6238 compliant TOTP generation
* ⚡ Native `liboath` backend
* 🖥️ Terminal-first interface
* 📁 Bring Your Own Sync (OneDrive, Syncthing, Dropbox, Google Drive, etc.)**(planned)**
* 🌍 Cross-platform design(planned)
* 🔓 Fully open source

---

## Project Status

> **Stable version**

Current progress:

* [x] Native `liboath` integration
* [x] TOTP generation
* [X] Encrypted vault


* [x] Terminal UI


---

## Installation

```bash
git clone https://github.com/kari-13/Lazy_TOTP_generator.git

cd Lazy_TOTP_generator

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
uv sync
```

Build the native library (instructions coming soon):

```bash
python build.py #this is a placeholder
```

---

## Usage

```bash
python main.py
```

---

## Security

LazyTOTP stores secrets locally in an encrypted vault.

Planned design:

* Argon2id for key derivation
* AES-GCM or ChaCha20-Poly1305 encryption
* Random salt per vault
* Authentication tags for integrity

Secrets never leave your computer unless **you** choose to synchronize the encrypted vault using your preferred storage provider.

---

## Philosophy

LazyTOTP is built around a few simple principles:

* Your secrets belong to you.
* Offline should be the default.
* No mandatory cloud service.
* No account required.

* Be transparent.

---

## Roadmap

* Native library wrapper
* Vault encryption
* QR code import
* Multiple account support
* Search
* Clipboard integration
* Automatic updates
* Plugin-based sync providers

---
## ⚠️ Compatibility Issues

### Linux
**Known issue:** On Arch Linux, the application may fail to initialize the credential storage backend if a supported keyring service is unavailable.

Ensure that you have a compatible keyring service installed and running, such as:
- **GNOME:** GNOME Keyring
- **KDE:** KDE Wallet (KWallet)

### macOS
**Platform support:** The application is currently built exclusively for **macOS on Apple Silicon (ARM64)**. Intel-based Macs are not supported by this build.

**Gatekeeper warning:** Since the application is not notarized by Apple, macOS Gatekeeper may prevent it from opening.

#### How to bypass Gatekeeper (only if you trust the source)

1. Attempt to open the application once. macOS should display a security warning.
2. Open **System Settings → Privacy & Security**.
3. Scroll down to the **Security** section.
4. Click **Open Anyway** next to the application security warning.
5. Confirm the prompt and authenticate using an administrator password or Touch ID, if requested.

**Note:** Bypassing Gatekeeper disables this particular security restriction for the application. Only proceed if you have verified and trust the source of the software.
 
+**note**: there is no known bugs in windows during runtime , if you face any bug please report it# Contributing

Bug reports, suggestions, and pull requests are welcome.

Please open an issue before making major changes so the design can be discussed first.

---

## License

This project is open source.

License: GNU AFFERO GENERAL PUBLIC LICENSE
