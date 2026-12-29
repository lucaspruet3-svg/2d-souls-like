"""
Level: lädt eine Tiled-Karte (.tmx) und die Parallax-Hintergründe.
Keine zusätzliche Bibliothek nötig (die .tmx wird direkt gelesen).

WIE DIE KARTE AUSGEWERTET WIRD
  Kachel-Ebenen
    * Name enthält "collision", "kollision", "hitbox" oder "solid"
      (oder Ebenen-Eigenschaft collision = true)       -> Kollision (wird nicht gezeichnet)
    * Name enthält "vordergrund", "foreground" oder "front"
      (oder Eigenschaft foreground = true)             -> wird VOR dem Spieler gezeichnet
    * alle anderen sichtbaren Ebenen                   -> werden hinter dem Spieler gezeichnet
  Objekt-Ebenen
    * Ebenenname wie bei Kollision (z. B. "Hitboxen")  -> Rechtecke = Kollision
    * Objekt mit "player"/"spieler"/"start" im Namen oder Typ -> Startpunkt des Spielers
    * Objekt mit "enemy"/"gegner" im Namen oder Typ    -> Gegner-Startpunkt
    * Objekt mit "enemy2"/"gegner2" im Namen oder Typ  -> Startpunkt von Gegner 2
      (am besten ein PUNKT-Objekt genau auf den Boden setzen = Position der Füße)
  Zusätzlich zählen Kollisionsformen, die du im Tiled-Tileset (Kachel-Kollisionseditor) gezeichnet hast.

HINTERGRÜNDE
  Dateien backround1 .. backround9 (auch background1.., bg1..), 1 = ganz hinten.
  Gesucht in assets/backgrounds, assets/background, assets/maps, assets und im Spielordner.
"""

import base64
import gzip
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import pygame


# ----------------------------------------------------------------- Einstellungen
COLLISION_WORDS = ("collision", "kollision", "hitbox", "solid")
FRONT_WORDS = ("vordergrund", "foreground", "front")
PLAYER_WORDS = ("player", "spieler", "start")
ENEMY_WORDS = ("enemy", "gegner")

# Welches Level wird geladen?
#   "cave"  = eingebautes Höhlen-Level (cave.py), kein Tiled nötig
#   "tiled" = deine .tmx-Karte aus assets/maps (bei Fehler: Abbruch mit Meldung)
#   "auto"  = .tmx, wenn sie sich laden lässt, sonst die Höhle
LEVEL_SOURCE = "cave"

# Mit welchem Gebiet beginnt das Spiel? "cave" oder "forest" (zum schnellen Testen des Waldes)
# Im Spiel wechselt F1 + F5 zwischen den Gebieten.
START_AREA = "cave"

# Wie stark sich Hintergrund 1, 2, 3, ... mit der Kamera bewegt (0 = steht still, 1 = wie die Welt)
PARALLAX = [0.05, 0.2, 0.4, 0.65, 0.8, 0.9, 0.95, 1.0, 1.0]
BG_COLOR = (25, 28, 40)

IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif")
FLIP_H, FLIP_V, FLIP_D = 0x80000000, 0x40000000, 0x20000000
GID_MASK = 0x0FFFFFFF


# ----------------------------------------------------------------- Dateien finden
GAME_DIR = Path(__file__).resolve().parent.parent   # Projektordner (Spiel/)
_SKIP_DIRS = {".git", "__pycache__", "node_modules", "venv", ".venv", "site-packages"}


def _search_file(name, roots, limit=40000):
    """Sucht eine Datei (Groß-/Kleinschreibung egal) in den Ordnern 'roots' samt Unterordnern."""
    seen, count = set(), 0
    for root in roots:
        root = Path(root)
        if not root.is_dir() or root.resolve() in seen:
            continue
        seen.add(root.resolve())
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d.lower() not in _SKIP_DIRS]
            for fn in filenames:
                if fn.lower() == name:
                    return Path(dirpath) / fn
            count += len(filenames)
            if count > limit:
                return None
    return None

def find_tmx():
    for d in ("assets/maps", "assets/map", "assets", "."):
        files = sorted(Path(d).glob("*.tmx")) if Path(d).is_dir() else []
        if files:
            return files[0]
    return None


def _clean_stem(p: Path) -> str:
    """'Backround1.png.png' -> 'backround1' (Windows blendet Endungen aus, daher oft doppelt)."""
    name = p.name.lower()
    changed = True
    while changed:
        changed = False
        for ext in IMG_EXT:
            if name.endswith(ext):
                name = name[:-len(ext)]
                changed = True
    return re.sub(r"[^a-z0-9]", "", name)


def find_backgrounds():
    """Liefert [(nummer, pfad), ...] für backround1 .. 9, sortiert."""
    dirs = [Path(d) for d in ("assets/backgrounds", "assets/background", "assets/maps", "assets", ".")]
    found = []
    for n in range(1, 10):
        wanted = {f"backround{n}", f"background{n}", f"bg{n}", f"hintergrund{n}"}
        hit = None
        for d in dirs:
            if not d.is_dir():
                continue
            for p in sorted(d.iterdir()):
                if p.is_file() and p.suffix.lower() in IMG_EXT and _clean_stem(p) in wanted:
                    hit = p
                    break
            if hit:
                break
        if hit:
            found.append((n, hit))
    return found


# ----------------------------------------------------------------- TMX-Hilfen
def _props(el):
    """<properties> eines Elements als dict lesen."""
    out = {}
    node = el.find("properties")
    if node is not None:
        for p in node.findall("property"):
            v = p.get("value", p.text or "")
            t = p.get("type", "string")
            if t == "bool":
                v = str(v).lower() == "true"
            elif t == "int":
                v = int(v)
            elif t == "float":
                v = float(v)
            out[p.get("name", "")] = v
    return out


def _decode_layer(el, cols, rows):
    """Gibt eine Liste von Zeilen mit rohen GIDs zurück."""
    data = el.find("data")
    if data is None:
        raise ValueError(f"Ebene '{el.get('name')}' hat keine Daten.")
    if data.findall("chunk"):
        raise ValueError("Unendliche Karten werden nicht unterstützt. In Tiled: Karte > Karteneigenschaften > "
                         "'Unendlich' ausschalten (Karte darf dann nicht mehr unbegrenzt wachsen).")
    enc, comp = data.get("encoding"), data.get("compression")
    if enc == "csv":
        values = [int(v) for v in (data.text or "").replace("\n", "").replace("\r", "").split(",") if v.strip()]
    elif enc == "base64":
        raw = base64.b64decode((data.text or "").strip())
        if comp == "zlib":
            raw = zlib.decompress(raw)
        elif comp == "gzip":
            raw = gzip.decompress(raw)
        elif comp:
            raise ValueError(f"Kompression '{comp}' wird nicht unterstützt. In Tiled: Karteneigenschaften > "
                             "Tile-Layer-Format = CSV (oder Base64 zlib).")
        values = list(struct.unpack(f"<{len(raw) // 4}I", raw))
    else:
        values = [int(t.get("gid", 0)) for t in data.findall("tile")]
    if len(values) != cols * rows:
        raise ValueError(f"Ebene '{el.get('name')}': {len(values)} Kacheln gefunden, erwartet {cols * rows}.")
    return [values[y * cols:(y + 1) * cols] for y in range(rows)]


def _merge_tiles(mask, tw, th):
    """Fasst belegte Kacheln zu möglichst wenigen Rechtecken zusammen."""
    rects, open_runs = [], {}
    for y, row in enumerate(mask):
        runs, x = set(), 0
        while x < len(row):
            if row[x]:
                x0 = x
                while x < len(row) and row[x]:
                    x += 1
                runs.add((x0, x))
            else:
                x += 1
        for key in list(open_runs):
            if key not in runs:
                y0 = open_runs.pop(key)
                rects.append(pygame.Rect(key[0] * tw, y0 * th, (key[1] - key[0]) * tw, (y - y0) * th))
        for key in runs:
            open_runs.setdefault(key, y)
    for key, y0 in open_runs.items():
        rects.append(pygame.Rect(key[0] * tw, y0 * th, (key[1] - key[0]) * tw, (len(mask) - y0) * th))
    return rects


def _object_geometry(obj):
    """-> (x, y, w, h, art)  art: 'point' | 'tile' | 'rect'  (Polygone/Ellipsen = Umgebungsrechteck)"""
    x, y = float(obj.get("x", 0)), float(obj.get("y", 0))
    w, h = float(obj.get("width", 0)), float(obj.get("height", 0))
    if obj.find("point") is not None:
        return x, y, 0.0, 0.0, "point"
    poly = obj.find("polygon")
    if poly is None:
        poly = obj.find("polyline")
    if poly is not None:
        pts = [tuple(float(c) for c in p.split(",")) for p in poly.get("points", "").split()]
        if pts:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            return x + min(xs), y + min(ys), max(xs) - min(xs), max(ys) - min(ys), "rect"
    if obj.get("gid"):
        return x, y, w, h, "tile"
    return x, y, w, h, "rect"


# ----------------------------------------------------------------- Level
class Level:
    def __init__(self, tmx_path, view_w, view_h, backgrounds):
        self.path = Path(tmx_path)
        self.view_w, self.view_h = view_w, view_h
        root = ET.parse(self.path).getroot()
        if root.get("infinite") == "1":
            raise ValueError("Unendliche Karten werden nicht unterstützt. In Tiled: Karte > Karteneigenschaften "
                             "> 'Unendlich' ausschalten.")
        self.cols, self.rows = int(root.get("width")), int(root.get("height"))
        self.tw, self.th = int(root.get("tilewidth")), int(root.get("tileheight"))
        self.world_w, self.world_h = self.cols * self.tw, self.rows * self.th

        self.solids, self.back, self.front = [], [], []
        self.player_spawn = None
        self.enemy_spawns = []
        self.enemy2_spawns = []
        self.werewolf_spawns = []
        self.name, self.title, self.exit_to, self.exit_rect, self.fires = "tiled", "", None, None, []
        self.layer_names = []
        self.collision_layers = []
        self._cache = {}

        self.tilesets = self._load_tilesets(root)
        self._read_layers(root)

        # unsichtbare Wände links und rechts, damit man nicht aus der Welt läuft
        self.solids.append(pygame.Rect(-32, -2000, 32, self.world_h + 4000))
        self.solids.append(pygame.Rect(self.world_w, -2000, 32, self.world_h + 4000))

        self.backgrounds = self._load_backgrounds(backgrounds)
        self._report()

    # ---- Tilesets
    def _resolve(self, base: Path, rel: str) -> Path:
        """Pfad aus der Karte/dem Tileset auflösen. Liegt die Datei nicht dort, wird sie im
        Kartenordner und in 'assets' (auch Unterordner) nach Dateinamen gesucht."""
        p = base / rel
        if p.exists():
            return p
        # 1) Kartenordner + assets, 2) Spielordner und bis zu drei Ordner darüber (dein Tiled-Projekt)
        roots = [self.path.parent, Path("assets"), GAME_DIR] + list(GAME_DIR.parents[:3])
        found = _search_file(Path(rel).name.lower(), roots)
        if found:
            print(f"  '{Path(rel).name}' liegt nicht am angegebenen Ort, gefunden unter: {found}\n"
                  f"  (Tipp: kopiere die Datei nach '{self.path.parent}', dann ist das Spiel unabhängig davon.)")
            return found
        return p

    def _load_image(self, base: Path, rel: str):
        path = self._resolve(base, rel)
        if not path.exists():
            raise FileNotFoundError(f"Bild '{Path(rel).name}' nicht gefunden. Kopiere es nach '{self.path.parent}' "
                                    f"(oder irgendwo unter 'assets').")
        return pygame.image.load(str(path)).convert_alpha()

    def _load_tilesets(self, root):
        result = []
        for ts in root.findall("tileset"):
            firstgid = int(ts.get("firstgid"))
            base = self.path.parent
            if ts.get("source"):
                ts_path = self._resolve(base, ts.get("source"))
                if not ts_path.exists():
                    raise FileNotFoundError(
                        f"Tileset-Datei '{Path(ts.get('source')).name}' nicht gefunden (auch nicht in den Ordnern über "
                        f"dem Spiel). Entweder die Datei suchen und nach '{self.path.parent}' kopieren, oder in "
                        f"Tiled das Tileset in die Karte einbetten (Tileset-Fenster > 'Tileset einbetten') und "
                        f"die Karte neu speichern.")
                ts_el = ET.parse(ts_path).getroot()
                base = ts_path.parent
            else:
                ts_el = ts
            tw, th = int(ts_el.get("tilewidth")), int(ts_el.get("tileheight"))
            spacing, margin = int(ts_el.get("spacing", 0)), int(ts_el.get("margin", 0))
            images, colliders = {}, {}

            img_el = ts_el.find("image")
            if img_el is not None:                                   # ein großes Tileset-Bild
                sheet = self._load_image(base, img_el.get("source"))
                cols = int(ts_el.get("columns", 0)) or max(1, (sheet.get_width() - 2 * margin + spacing) // (tw + spacing))
                rows = max(1, (sheet.get_height() - 2 * margin + spacing) // (th + spacing))
                count = int(ts_el.get("tilecount", 0)) or cols * rows
                for i in range(count):
                    r = pygame.Rect(margin + (i % cols) * (tw + spacing), margin + (i // cols) * (th + spacing), tw, th)
                    if r.right <= sheet.get_width() and r.bottom <= sheet.get_height():
                        images[i] = sheet.subsurface(r).copy()

            for tile in ts_el.findall("tile"):
                tid = int(tile.get("id"))
                im = tile.find("image")
                if im is not None:                                   # Tileset aus Einzelbildern
                    images[tid] = self._load_image(base, im.get("source"))
                og = tile.find("objectgroup")
                if og is not None:                                   # im Kachel-Kollisionseditor gezeichnet
                    rects = []
                    for o in og.findall("object"):
                        x, y, w, h, _ = _object_geometry(o)
                        if w > 0 and h > 0:
                            rects.append(pygame.Rect(int(x), int(y), max(1, round(w)), max(1, round(h))))
                    if rects:
                        colliders[tid] = rects
            result.append({"firstgid": firstgid, "images": images, "colliders": colliders})
        result.sort(key=lambda t: t["firstgid"])
        return result

    def _lookup(self, gid):
        for ts in reversed(self.tilesets):
            if gid >= ts["firstgid"]:
                return ts, gid - ts["firstgid"]
        return None, None

    def _tile_image(self, raw):
        gid = raw & GID_MASK
        if gid == 0:
            return None
        if raw in self._cache:
            return self._cache[raw]
        ts, local = self._lookup(gid)
        img = ts["images"].get(local) if ts else None
        if img is not None:
            if raw & FLIP_D:
                img = pygame.transform.flip(pygame.transform.rotate(img, 90), False, True)
            if raw & FLIP_H or raw & FLIP_V:
                img = pygame.transform.flip(img, bool(raw & FLIP_H), bool(raw & FLIP_V))
        self._cache[raw] = img
        return img

    # ---- Ebenen
    @staticmethod
    def _is_collision(name, props):
        return bool(props.get("collision")) or any(w in name.lower() for w in COLLISION_WORDS)

    def _read_layers(self, parent):
        for el in parent:
            if el.tag == "group":
                self._read_layers(el)
            elif el.tag == "layer":
                self._read_tile_layer(el)
            elif el.tag == "objectgroup":
                self._read_object_group(el)

    def _read_tile_layer(self, el):
        name, props = el.get("name", ""), _props(el)
        self.layer_names.append(f"{name} (Kacheln)")
        grid = _decode_layer(el, self.cols, self.rows)

        if self._is_collision(name, props):
            mask = [[1 if (v & GID_MASK) else 0 for v in row] for row in grid]
            self.solids += _merge_tiles(mask, self.tw, self.th)
            self.collision_layers.append(name)
            return
        if el.get("visible") == "0":
            return

        # im Tileset gezeichnete Kollisionsformen
        for y, row in enumerate(grid):
            for x, raw in enumerate(row):
                gid = raw & GID_MASK
                if gid:
                    ts, local = self._lookup(gid)
                    for r in (ts["colliders"].get(local, []) if ts else []):
                        self.solids.append(r.move(x * self.tw, y * self.th))

        surf = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        for y, row in enumerate(grid):
            for x, raw in enumerate(row):
                img = self._tile_image(raw)
                if img is not None:
                    surf.blit(img, (x * self.tw, (y + 1) * self.th - img.get_height()))
        if el.get("opacity"):
            surf.set_alpha(int(float(el.get("opacity")) * 255))
        is_front = bool(props.get("foreground")) or any(w in name.lower() for w in FRONT_WORDS)
        (self.front if is_front else self.back).append(surf)

    def _read_object_group(self, el):
        lname, lprops = el.get("name", ""), _props(el)
        self.layer_names.append(f"{lname} (Objekte)")
        layer_is_collision = self._is_collision(lname, lprops)
        for obj in el.findall("object"):
            x, y, w, h, kind = _object_geometry(obj)
            props = _props(obj)
            label = " ".join([obj.get("name", ""), obj.get("type", ""), obj.get("class", ""),
                              str(props.get("type", ""))]).lower()

            # Fußposition für Spawns: Punkt = genau dort, Kachel-Objekt = unten Mitte, Rechteck = unten Mitte
            if kind == "point":
                foot = (x, y)
            elif kind == "tile":
                foot = (x + w / 2, y)
            else:
                foot = (x + w / 2, y + h)

            if layer_is_collision or any(wd in label for wd in COLLISION_WORDS):
                if w > 0 and h > 0:
                    self.solids.append(pygame.Rect(int(x), int(y), max(1, round(w)), max(1, round(h))))
            elif any(wd in label for wd in PLAYER_WORDS):
                self.player_spawn = (int(foot[0]), int(foot[1]))
            elif "werewolf" in label or "werwolf" in label:
                self.werewolf_spawns.append((int(foot[0]), int(foot[1])))
            elif "enemy2" in label or "gegner2" in label:
                self.enemy2_spawns.append((int(foot[0]), int(foot[1])))
            elif any(wd in label for wd in ENEMY_WORDS):
                self.enemy_spawns.append((int(foot[0]), int(foot[1])))

    # ---- Hintergründe
    def _load_backgrounds(self, found):
        result = []
        for n, path in found:
            img = pygame.image.load(str(path)).convert_alpha()
            scale = self.view_h / img.get_height()
            size = (max(1, round(img.get_width() * scale)), self.view_h)
            img = pygame.transform.smoothscale(img, size) if scale < 1 else pygame.transform.scale(img, size)
            result.append((img, PARALLAX[min(n - 1, len(PARALLAX) - 1)]))
        return result

    def _report(self):
        print(f"Karte '{self.path.name}': {self.cols}x{self.rows} Kacheln à {self.tw}x{self.th} px "
              f"= {self.world_w}x{self.world_h} px")
        print(f"  Ebenen: {', '.join(self.layer_names) or '(keine)'}")
        print(f"  Kollisions-Rechtecke: {len(self.solids) - 2} | Hintergründe: {len(self.backgrounds)} | "
              f"Spieler-Start: {self.player_spawn} | Gegner: {len(self.enemy_spawns)}")
        if len(self.solids) <= 2:
            print("  ACHTUNG: keine Kollision gefunden! Benenne deine Hitbox-Ebene z. B. 'collision' oder 'Hitboxen'.")
        if self.player_spawn is None:
            print("  Hinweis: kein Spieler-Startpunkt. Lege in Tiled eine Objekt-Ebene an mit einem Punkt-Objekt "
                  "namens 'player'.")
        if not self.enemy_spawns:
            print("  Hinweis: keine Gegner. Punkt-Objekte namens 'enemy' in einer Objekt-Ebene setzen.")

    # ---- Zeichnen
    def draw_background(self, surf, cam_x):
        surf.fill(BG_COLOR)
        for img, factor in self.backgrounds:
            w = img.get_width()
            x = -(int(cam_x * factor) % w)
            while x < self.view_w:
                surf.blit(img, (x, 0))
                x += w

    def draw_layers(self, surf, cam_x, cam_y, front):
        for layer in (self.front if front else self.back):
            surf.blit(layer, (-cam_x, -cam_y))

    def draw_light(self, surf, cam_x, cam_y, player_rect):
        pass                                           # Tiled-Level hat keine eigene Beleuchtung


def load_level(view_w, view_h):
    """Lädt das Level je nach LEVEL_SOURCE (siehe oben). None = einfache Test-Welt aus Rechtecken."""
    if LEVEL_SOURCE != "cave":
        tmx = find_tmx()
        if tmx is not None:
            try:
                return Level(tmx, view_w, view_h, find_backgrounds())
            except Exception as err:                  # verständliche Meldung statt langem Traceback
                msg = f"Karte '{tmx}' konnte nicht geladen werden:\n  {type(err).__name__}: {err}"
                if LEVEL_SOURCE == "tiled":
                    sys.exit(msg)
                print(msg + "\n  -> verwende das eingebaute Höhlen-Level")
        elif LEVEL_SOURCE == "tiled":
            print("Keine .tmx-Karte gefunden (gesucht in assets/maps, assets, Spielordner) -> Test-Welt.")
            return None
    return build_area(START_AREA, view_w, view_h)


def build_area(name, view_w, view_h, came_from=None):
    """Baut ein Gebiet: "cave" (Höhle), "forest" (Wald) oder "custom" (freies Level).
    Alle drei werden aus JSON-Dateien gebaut, die du mit editor.py bearbeitest (siehe leveldata.py).
    came_from = Name des Gebiets, aus dem man kommt (damit man am passenden Ausgang startet).
    Geht das bei Höhle/Wald schief, werden die eingebauten Originale (cave.py / forest.py) verwendet."""
    try:
        from .gebiete import CustomLevel
        from .leveldaten import AREA_IDS
        return CustomLevel(view_w, view_h, area=name if name in AREA_IDS else "cave",
                           came_from=came_from)
    except Exception as err:                       # noqa: BLE001
        if name == "custom":
            raise
        import traceback
        traceback.print_exc()
        print(f"Gebiet '{name}' konnte nicht aus der Datei gebaut werden ({type(err).__name__}: {err})"
              f" -> eingebautes Original")
    if name == "forest":
        from .gebiete import ForestLevel
        return ForestLevel(view_w, view_h)
    from .gebiete import CaveLevel
    return CaveLevel(view_w, view_h, find_backgrounds())
