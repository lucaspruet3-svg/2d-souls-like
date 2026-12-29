"""Level-Editor: python editor.py [zone]   (zone z. B. cave, swamp, sky, custom)"""
import os
import sys
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)

from quellcode.leveleditor import Editor

if __name__ == "__main__":
    Editor(sys.argv[1] if len(sys.argv) > 1 else "cave").run()
