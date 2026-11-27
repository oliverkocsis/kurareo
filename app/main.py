"""Launcher used by `python main.py`, PyInstaller and pyside6-deploy."""

from src.app import main

if __name__ == "__main__":
    raise SystemExit(main())
