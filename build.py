
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "build"

LIBRARIES = {
    "Windows": "liboath-0.dll",
    "Darwin": "liboath.dylib",
    "Linux": "liboath.so.0",
}


def run(command):
    print("\n>", " ".join(map(str, command)))
    subprocess.run(command, cwd=ROOT, check=True)


def main():
    system = platform.system()

    if system not in LIBRARIES:
        raise RuntimeError(f"Unsupported OS: {system}")

    library = ROOT / "dynamic_libs" / LIBRARIES[system]

    if not library.is_file():
        raise FileNotFoundError(
            f"Required library not found: {library}"
        )

    print("=" * 40)
    print("          Lazy TOTP Builder")
    print("=" * 40)

    print(f"\nTarget platform: {system}")
    print(f"Shared library: {library.name}")

    print("\n[1/3] Syncing dependencies...")
    run(["uv", "sync"])

    print("\n[2/3] Building with Nuitka...")

    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    command = [
        "uv", "run", "python", "-m", "nuitka",
        "--mode=standalone",
        f"--output-dir={BUILD_DIR}",
        "--output-filename=LazyTOTP",
        f"--include-data-files={library}=dynamic_libs/{library.name}",
        "main.py",
    ]

    run(command)

    print("\n[3/3] Build completed!")
    print(f"Output directory: {BUILD_DIR}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"\nBuild failed with exit code {exc.returncode}")
        sys.exit(exc.returncode)
    except Exception as exc:
        print(f"\nError: {exc}")
        sys.exit(1)
