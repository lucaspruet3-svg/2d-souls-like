"""Startet das Spiel:  python main.py   (auch: --area=cave|forest|custom  oder  --custom)"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)                      # Pfade wie "assets/..." beziehen sich auf den Spielordner
sys.path.insert(0, str(ROOT))

from quellcode.hauptspiel import main

if __name__ == "__main__":
    main()
