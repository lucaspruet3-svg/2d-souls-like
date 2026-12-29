"""
Gemeinsame Daten für den Level-Editor (editor.py) und alle Gebiete im Spiel (custom.py).

Es gibt drei Zonen, jede mit eigener Datei neben diesen Dateien:
    cave    Höhle           level_cave.json
    forest  Wald            level_forest.json
    custom  Eigenes Level   custom_level.json

Gibt es level_cave.json / level_forest.json noch nicht, werden sie beim ersten Start automatisch aus
dem eingebauten Original (cave.py / forest.py) erzeugt. Willst du das Original zurück: Datei löschen
oder im Editor "Original wiederherstellen" klicken.

Aufbau einer Datei:
    w, h        Größe in Kacheln (16x16 Pixel)
    sky         "day" | "dusk" | "night"      (Farbstimmung über das ganze Bild)
    bg          "forest" | "cave" | "cave_img" (Hintergrund: Himmel+Berge / dunkle Höhle / Höhle mit deinen Bildern)
    dark        0 (hell) bis 255 (stockdunkel): Dunkelheit mit Lichtkegeln um Spieler, Feuer, Fackeln ...
    title       Name, der beim Betreten eingeblendet wird
    tiles       eine Textzeile pro Kachelreihe, ein Zeichen pro Kachel (siehe BLOCKS)
    objects     Liste von {"type": ..., "x": ..., "y": ...}; (x, y) ist die Kachel, auf der das Objekt STEHT
                (also die Luftkachel direkt über dem Boden), siehe OBJECTS.
                Ausgänge haben zusätzlich "to": Zone, in die man gelangt.

ZEICHEN: Groß- und Kleinbuchstaben sind verschiedene Blöcke ("H" = Glut, "h" = Strohballen). Das Zeichen "." ist Luft.
Frei sind noch: das große Y und alle Ziffern.

NEUE BLOCKSORTE EINBAUEN: hier in BLOCKS eintragen (Zeichen, Name, fest?) und in BLOCK_GROUPS einsortieren,
dann in blocks.py eine Textur-Funktion schreiben und in TILE_GENERATORS eintragen (Spiel UND Editor
übernehmen sie automatisch). Schaden: HAZARDS.
"""

import json
import shutil
from pathlib import Path


HERE = Path(__file__).resolve().parent.parent      # Projektordner (Spiel/)
DATA_DIR = HERE / "daten"                          # hier liegen die JSON-Dateien
TW = TH = 16
MIN_W, MAX_W = 20, 400
MIN_H, MAX_H = 12, 60

# ----------------------------------------------------------------- Zonen
AREAS = [("cave", "Höhle"), ("forest", "Wald"), ("swamp", "Sumpf"), ("village", "Dorf"), ("frost", "Frostpass"),
         ("fortress", "Festung"), ("volcano", "Feuerreich"), ("sky", "Himmelstempel"), ("custom", "Eigenes")]
AREA_IDS = [a for a, _ in AREAS]
AREA_NAMES = dict(AREAS)
AREA_FILES = {a: DATA_DIR / f"level_{a}.json" for a in AREA_IDS}
AREA_FILES["custom"] = DATA_DIR / "custom_level.json"
AREA_TITLES = {"cave": "Die Höhle", "forest": "Der Wald", "swamp": "Der Sumpf", "village": "Das verlassene Dorf", "frost": "Der Frostpass", "fortress": "Die Festung", "volcano": "Das Feuerreich", "sky": "Der Himmelstempel", "custom": "Mein Level"}
SAVE_FILE = AREA_FILES["custom"]                 # (alter Name, falls andere Dateien ihn noch brauchen)

# ----------------------------------------------------------------- Blöcke
# (Zeichen, Name, fest?)   fest = man kann darauf stehen / dagegen laufen
# Die ersten neun sind im Editor auf den Tasten 1-9, alle anderen per Klick oder Q/E.
BLOCKS = [
    ("D", "Erde + Gras", True),
    ("S", "Fels", True),
    ("C", "Höhlenfels", True),
    ("B", "Ziegel", True),
    ("L", "Holz", True),
    ("O", "Baumstamm", True),
    ("M", "Moosstein", True),
    ("Q", "Sand", True),
    ("N", "Schnee", True),
    ("T", "Dornen !", False),
    ("F", "Felsspitzen !", False),
    ("R", "Lava !", False),
    ("W", "Wasser", False),
    ("V", "Ranken", False),
    ("U", "Höhlenwand", False),
    # --- neu
    ("G", "Burgstein", True),
    ("I", "Eis", True),
    ("K", "Pflaster", True),
    ("A", "Obsidian", True),
    ("X", "Säure !", False),
    ("Z", "Spinnennetz", False),
    ("J", "Kette", False),
    ("E", "Gitter", False),
    # --- noch mehr (fest)
    ("P", "Marmor", True),
    ("m", "Metall", True),
    ("g", "Gold", True),
    ("t", "Dachziegel", True),
    ("e", "Erz", True),
    ("w", "Wolke", True),
    ("k", "Magmastein", True),
    ("h", "Strohballen", True),
    ("y", "Kristallblock", True),
    # --- noch mehr (Schaden)
    ("H", "Glut !", False),
    ("a", "Kaktus !", False),
    # --- noch mehr (Deko)
    ("f", "Hohes Gras", False),
    ("s", "Blumen", False),
    ("l", "Laterne", False),
    ("v", "Knochen", False),
    ("z", "Zaun", False),
    ("u", "Banner", False),
    # --- Weltreise
    ("1", "Schlamm", True),
    ("2", "Schilf", False),
    ("3", "Knochenmauer", True),
    ("4", "Fachwerk", True),
    ("Y", "Buntglas", True),
    ("8", "Teppich", False),
]
# Gruppen für das Panel im Editor (Reihenfolge = Anzeige). Jedes Zeichen aus BLOCKS sollte genau einmal vorkommen.
BLOCK_GROUPS = [
    ("Natur (fest)", ["D", "S", "C", "O", "M", "Q", "N", "I", "A", "k", "e", "w", "y", "1"]),
    ("Bauen (fest)", ["B", "L", "G", "K", "P", "m", "g", "t", "h", "3", "4", "Y"]),
    ("Schaden !", ["T", "F", "R", "X", "H", "a"]),
    ("Flüssigkeit, Wand", ["W", "U"]),
    ("Deko (nicht fest)", ["V", "Z", "J", "E", "f", "s", "l", "v", "z", "u", "2", "8"]),
]
# Kurzinfo in der Statusleiste, wenn der Block gewählt ist
BLOCK_INFO = {
    "I": "Eis: glasig, mit Eiszapfen an freien Unterkanten",
    "X": "Säure: wie Lava, aber giftgrün (20 Schaden pro Berührung)",
    "Z": "Spinnennetz: Deko für obere Ecken (sitzt automatisch in der Ecke an der Wand)",
    "J": "Kette: mehrere untereinander setzen, das unterste Glied bekommt einen Ring",
    "E": "Gitter: Eisengitter vor dunklem Grund, gut als Fenster oder Kerkertor",
    "G": "Burgstein: große Quader für Mauern und Türme",
    "A": "Obsidian: schwarzes Vulkanglas mit violetten Adern",
    "K": "Pflaster: Wege, Plätze und Brücken",
    "P": "Marmor: heller Stein mit Adern, schön für Paläste und Tempel",
    "m": "Metall: genietete Stahlplatten für Labore, Festungen, Maschinen",
    "g": "Gold: glänzender Schatzblock",
    "t": "Dachziegel: versetzte Schindeln für Dächer (am besten schräg stufenweise bauen)",
    "e": "Erz: Fels mit leuchtenden Adern, jede Kachel hat zufällig Gold, Eis, Rubin oder Smaragd",
    "w": "Wolke: fester, weicher Block für Himmelslevel",
    "k": "Magmastein: schwarzer Basalt mit glühenden Rissen (nur Optik, kein Schaden)",
    "h": "Strohballen: Bauernhof, Scheune, Kulisse",
    "y": "Kristallblock: eisblau und facettiert",
    "H": "Glut: heiße Kohlen (10 Schaden pro Berührung)",
    "a": "Kaktus: Wüstenfalle (12 Schaden), auf Sand setzen",
    "f": "Hohes Gras: Deko, auf den Boden setzen (Streuen-Werkzeug S passt gut)",
    "s": "Blumen: Deko, auf den Boden setzen (Streuen-Werkzeug S passt gut)",
    "l": "Laterne: hängend unter Decken oder Balken, mit warmem Schein",
    "v": "Knochen: Schädel und Knochen auf dem Boden, für Höhlen und Gräber",
    "z": "Zaun: mehrere nebeneinander setzen, die Latten schließen nahtlos an",
    "u": "Banner: hängt an Burgwänden, Farbe wechselt je Kachel",
}
SOLID = {c for c, _, solid in BLOCKS if solid}
VALID = {c for c, _, _ in BLOCKS} | {"."}
HAZARDS = {"T": 15, "F": 18, "R": 30, "X": 20, "H": 10, "a": 12}     # Schaden pro Berührung
NO_EXTEND = {"T", "F", "R", "X", "H", "a", "W", "V", "Z", "J", "E",
             "f", "s", "l", "v", "z", "u", "2", "8"}                          # diese Blöcke werden beim Vergrößern nicht fortgesetzt

# ----------------------------------------------------------------- Objekte
# (Typ, Name)
OBJECTS = [
    ("player", "Spielerstart"),
    ("werewolf", "Werwolf"),
    ("enemy", "Gegner 1"),
    ("enemy2", "Gegner 2"),
    ("boss", "Boss (Alpha-Werwolf)"),
    ("fire", "Lagerfeuer"),
    ("tree", "Baum (Deko)"),
    ("exit", "Ausgang"),
    ("torch", "Fackel (Wand)"),
    ("crystal_blue", "Kristall blau"),
    ("crystal_violet", "Kristall lila"),
    ("crystal_teal", "Kristall türkis"),
    ("mushroom", "Pilz (Deko)"),
    ("stalactite", "Stalaktit-Falle"),
    ("dusk", "Dämmerung ab hier"),
]
OBJECT_TYPES = {t for t, _ in OBJECTS}
UNIQUE_OBJECTS = {"player", "dusk"}              # gibt es nur einmal pro Level
OBJECT_INFO = {
    "exit": "Tür 2 Kacheln breit, 3 hoch: Klick auf die Luftkachel am Boden",
    "torch": "Klick auf die Luftkachel direkt neben einer Wand",
    "stalactite": "Klick auf die oberste Luftkachel direkt unter der Decke (fällt, wenn du darunter gehst)",
    "dusk": "ab hier wird es allmählich dämmrig, mit Glühwürmchen (nur eine pro Level)",
}

SKIES = [("day", "Tag"), ("dusk", "Abend"), ("night", "Nacht")]
SKY_IDS = {s for s, _ in SKIES}
BACKGROUNDS = [("forest", "Wald"), ("cave", "Höhle"), ("cave_img", "Höhle (Bilder)")]
BG_IDS = {b for b, _ in BACKGROUNDS}
DARK_STEPS = [0, 90, 140, 175, 210, 235]


def default_level(area="custom", w=120, h=30):
    """Flache Wiese mit Spielerstart: ein guter Anfang zum Weiterbauen."""
    tiles = [["."] * w for _ in range(h)]
    for y in range(h - 8, h):
        tiles[y] = ["D"] * w
    return {"w": w, "h": h, "sky": "day", "bg": "forest", "dark": 0, "title": AREA_TITLES.get(area, ""),
            "tiles": tiles, "objects": [{"type": "player", "x": 4, "y": h - 9}]}


def _clean(raw, area="custom"):
    """Prüft die geladenen Daten und repariert kleine Fehler (zu kurze Zeilen, unbekannte Zeichen)."""
    w = max(MIN_W, min(MAX_W, int(raw["w"])))
    h = max(MIN_H, min(MAX_H, int(raw["h"])))
    rows = raw.get("tiles", [])
    tiles = []
    for y in range(h):
        row = str(rows[y]) if y < len(rows) else ""
        row = (row + "." * w)[:w]
        tiles.append([c if c in VALID else "." for c in row])
    objects, seen = [], set()
    for o in raw.get("objects", []):
        try:
            t, x, y = o["type"], int(o["x"]), int(o["y"])
        except (KeyError, TypeError, ValueError):
            continue
        if t not in OBJECT_TYPES or not (0 <= x < w and 0 <= y < h):
            continue
        if t in UNIQUE_OBJECTS:
            if t in seen:
                continue
            seen.add(t)
        obj = {"type": t, "x": x, "y": y}
        if t == "exit":
            to = o.get("to")
            obj["to"] = to if to in AREA_IDS else "forest"
        objects.append(obj)
    sky, bg = raw.get("sky", "day"), raw.get("bg", "forest")
    try:
        dark = max(0, min(255, int(raw.get("dark", 0))))
    except (TypeError, ValueError):
        dark = 0
    title = str(raw.get("title", AREA_TITLES.get(area, "")))[:40]
    return {"w": w, "h": h, "sky": sky if sky in SKY_IDS else "day", "bg": bg if bg in BG_IDS else "forest",
            "dark": dark, "title": title, "tiles": tiles, "objects": objects}


def area_file(area):
    return AREA_FILES.get(area, AREA_FILES["custom"])


def level_exists(area="custom"):
    return area_file(area).exists()


def load_level(area="custom"):
    """Lädt die Zone. Gibt es die Datei nicht: Höhle/Wald werden aus dem Original erzeugt und gespeichert,
    das eigene Level beginnt mit der Startvorlage. Bei einer kaputten Datei kommt dieselbe Ersatzlösung."""
    f = area_file(area)
    if f.exists():
        try:
            return _clean(json.loads(f.read_text(encoding="utf-8")), area)
        except (ValueError, KeyError, TypeError, OSError) as err:
            print(f"{f.name} konnte nicht gelesen werden, Ersatz wird verwendet:", err)
    if area in ("cave", "forest"):
        try:
            data = import_original(area)
            err = save_level(data, area)
            print(f"{f.name} wurde aus dem eingebauten Original erzeugt" + (f" (Speichern: {err})" if err else ""))
            return data
        except Exception as err:                                  # noqa: BLE001
            print(f"Original '{area}' konnte nicht umgewandelt werden: {type(err).__name__}: {err}")
    return default_level(area)


def save_level(data, area="custom"):
    """Speichert die Zone. Rückgabe: Fehlermeldung oder None."""
    f = area_file(area)
    payload = {
        "w": data["w"], "h": data["h"], "sky": data["sky"], "bg": data.get("bg", "forest"),
        "dark": data.get("dark", 0), "title": data.get("title", ""),
        "tiles": ["".join(row) for row in data["tiles"]],
        "objects": data["objects"],
    }
    try:
        if f.exists():                                           # Sicherheitskopie des letzten Stands
            shutil.copyfile(f, f.with_suffix(".bak"))
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(f)
    except OSError as err:
        return f"Speichern fehlgeschlagen: {err}"
    return None


# ----------------------------------------------------------------- Import der eingebauten Originale
def import_original(area):
    """Wandelt cave.py / forest.py in Leveldaten um."""
    if area == "forest":
        return _from_forest()
    if area == "cave":
        return _from_cave()
    raise ValueError(f"Für '{area}' gibt es kein Original.")


def _objs(lay, mapping):
    out = []
    for key, t in mapping:
        out += [{"type": t, "x": x, "y": y} for x, y in lay.get(key, [])]
    return out


def _from_forest():
    from .gebiete import BASE, LOGS, THORNS, WATER_PITS, WATER_TOP, forest_build_layout
    lay = forest_build_layout()
    grid = lay["grid"]
    h, w = len(grid), len(grid[0])
    tiles = [["D" if c else "." for c in row] for row in grid]
    for x, y in LOGS:
        if 0 <= x < w and 0 <= y < h:
            tiles[y][x] = "O"
    for x0, x1, row in THORNS:
        for x in range(x0, x1 + 1):
            if 0 <= x < w and 0 <= row - 1 < h and tiles[row - 1][x] == ".":
                tiles[row - 1][x] = "T"
    for a, b in WATER_PITS:
        for y in range(WATER_TOP, BASE + 4):
            for x in range(a, b + 1):
                if 0 <= x < w and 0 <= y < h and tiles[y][x] == ".":
                    tiles[y][x] = "W"
    for y in range(19, 22):                                      # dunkler Tunnelmund links
        for x in range(0, 6):
            if tiles[y][x] == ".":
                tiles[y][x] = "U"
    objs = [{"type": "player", "x": lay["player"][0], "y": lay["player"][1]}]
    objs += _objs(lay, (("werewolves", "werewolf"), ("enemies", "enemy"), ("enemies2", "enemy2"),
                        ("fires", "fire"), ("trees", "tree")))
    objs.append({"type": "dusk", "x": 215, "y": BASE - 1})
    return _clean({"w": w, "h": h, "sky": "day", "bg": "forest", "dark": 0, "title": AREA_TITLES["forest"],
                   "tiles": ["".join(r) for r in tiles], "objects": objs}, "forest")


def _from_cave():
    from .gebiete import DARKNESS, cave_build_layout
    lay = cave_build_layout()
    grid = lay["grid"]
    h, w = len(grid), len(grid[0])
    tiles = [["C" if c else "." for c in row] for row in grid]
    for x0, x1, row in lay.get("spikes", []):
        for x in range(x0, x1 + 1):
            if 0 <= x < w and 0 <= row < h and tiles[row][x] == ".":
                tiles[row][x] = "F"
    objs = [{"type": "player", "x": lay["player"][0], "y": lay["player"][1]}]
    objs += _objs(lay, (("werewolves", "werewolf"), ("enemies", "enemy"), ("enemies2", "enemy2"),
                        ("fires", "fire"), ("torches", "torch"), ("mushrooms", "mushroom"),
                        ("traps", "stalactite")))
    for x, y, _kind, color in lay.get("crystals", []):
        objs.append({"type": f"crystal_{color}", "x": x, "y": y})
    objs.append({"type": "exit", "x": w - 2, "y": 21, "to": "forest"})
    return _clean({"w": w, "h": h, "sky": "day", "bg": "cave_img", "dark": DARKNESS,
                   "title": AREA_TITLES["cave"], "tiles": ["".join(r) for r in tiles], "objects": objs}, "cave")