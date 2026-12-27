"""Open the dashboard when you log in to Windows.

    python autostart.py on
    python autostart.py off
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "TeaScraper.cmd"


def script(python: str, folder: str) -> str:
    python, folder = python.replace("%", "%%"), folder.replace("%", "%%")
    return ("@echo off\n"
            '"%SystemRoot%\\System32\\chcp.com" 65001 >nul\n'
            f'cd /d "{folder}"\n'
            f'start "Tea Scraper" /min "{python}" -m dashboard.app\n')


def startup_folder() -> Path:
    return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup"


def main():
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action not in ("on", "off"):
        sys.exit("Use: python autostart.py on   (or off)")
    if os.name != "nt":
        sys.exit("This works on Windows only.")
    target = startup_folder() / NAME
    if action == "off":
        target.unlink(missing_ok=True)
        print("Autostart is off.")
        return
    # sys.executable is the .venv Python when you run this with .venv active.
    target.write_text(script(sys.executable, str(ROOT)), encoding="utf-8", newline="\r\n")
    print(f"Autostart is on. The dashboard opens at your next login.\nFile: {target}")


if __name__ == "__main__":
    main()
