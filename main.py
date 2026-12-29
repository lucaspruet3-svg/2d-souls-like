"""Startet das Spiel: python main.py  [--area=cave|forest|swamp|village|frost|fortress|volcano|sky|custom]"""
import os
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)          # damit "assets/..." immer gefunden wird

from quellcode.hauptspiel import main

if __name__ == "__main__":
    main()
