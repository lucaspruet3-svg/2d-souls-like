"""Einfacher Einstiegspunkt für VS Code: öffnen und mit F5 starten."""

import importlib.util
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


def main():
    if sys.version_info < (3, 11):
        print("Dieses Spiel braucht Python 3.11 oder neuer.")
        raise SystemExit(1)

    missing = [name for module, name in (("pygame", "pygame"), ("PIL", "Pillow"))
               if importlib.util.find_spec(module) is None]
    if missing:
        print("Es fehlen Pakete: " + ", ".join(missing))
        print("Installiere sie im VS-Code-Terminal mit: python -m pip install -r requirements.txt")
        raise SystemExit(1)

    from quellcode.hauptspiel import main as start_game
    start_game()


if __name__ == "__main__":
    main()
