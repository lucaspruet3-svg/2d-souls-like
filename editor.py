"""Startet den Level-Editor:  python editor.py   (oder  python editor.py forest | custom)"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)                      # Pfade wie "assets/..." beziehen sich auf den Spielordner
sys.path.insert(0, str(ROOT))

from quellcode.leveleditor import Editor

if __name__ == "__main__":
    Editor(sys.argv[1] if len(sys.argv) > 1 else "cave").run()
