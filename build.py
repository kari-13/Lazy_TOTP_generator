
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "build"

def run(command):
    print("\n>", " ".join(map(str, command)))
    subprocess.run(command, cwd=ROOT, check=True)

def main():
    system = platform.system()

    if system not in ("Windows", "Darwin", "Linux"):
        raise RuntimeError(f"Unsupported OS: {system}")

    print("=" * 40)
    print("          Lazy TOTP Builder")
    print("=" * 40)

    print("\n[1/3] Syncing dependencies...")
    run(["uv", "sync"])

    print("\n[2/3] Building with Nuitka...")

    command = [
        "uv", "run", "python", "-m", "nuitka",
        "--mode=standalone",
        "--output-dir=build",
        "--output-filename=LazyTOTP.exe" if system == "Windows"
        else "--output-filename=LazyTOTP",
        "--include-data-dir=dynamic_libs=dynamic_libs",
        "main.py",
    ]

    run(command)

    print("\n[3/3] Build completed!")
    print(f"Output: {BUILD_DIR}")

if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"\nBuild failed with exit code {exc.returncode}")
        sys.exit(exc.returncode)
    except Exception as exc:
        print(f"\nError: {exc}")
        sys.exit(1)
