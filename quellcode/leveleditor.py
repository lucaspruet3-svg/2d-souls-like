"""
LEVEL-EDITOR  -  starten mit:  python editor.py   (oder  python editor.py forest)

Hier baust du das ganze Spiel: oben im Panel wählst du die ZONE, die du bearbeitest
    Höhle     level_cave.json     (beim ersten Mal automatisch aus dem eingebauten Original erzeugt)
    Wald      level_forest.json   (dito)
    Eigenes   custom_level.json   (dein freies Level)
Beim Zonenwechsel und beim Beenden wird automatisch gespeichert. Das Spiel lädt diese Dateien direkt,
also siehst du jede Änderung mit F5 (oder im Spiel mit F6 neu laden).

VERBINDUNG DER ZONEN: das Objekt "Ausgang" ist eine Tür (2 Kacheln breit, 3 hoch). Wer hineinläuft, kommt
in die Zone, die du unter "Neuer Ausgang führt zu" eingestellt hast. Kommt man aus einer Zone, die selbst
einen Ausgang zurück hat, startet man an diesem Ausgang, sonst am Spielerstart.

BEDIENUNG
    Linke Maustaste      malen / Objekt setzen
    Rechte Maustaste     löschen (Block und Objekt)
    Mausrad              Zoom (über dem Panel: Panel scrollen)
    Mittlere Maustaste   Ansicht verschieben  (oder Leertaste + ziehen, oder Pfeiltasten, Shift = schneller)
    1-9, 0               Block wählen (0 = Radierer); Q / E oder Alt + Mausrad = vorheriger / nächster Block
    Umschalt+1-9         Objekt wählen; Umschalt+Q / E = vorheriges / nächstes Objekt
    Tab                  Block-Palette: alle Blöcke groß auf einen Blick, Klick wählt (Tab / Esc schließt)
    B / L / R / O        Werkzeug: Pinsel / Linie / Rechteck / Ellipse
    F / I / M            Füllen / Pipette (nimmt auch Objekte auf) / Auswahl
    S                    Streuen: setzt den Block zufällig auf freie Luft (Gras, Blumen, Knochen, Erz ...)
    T                    Ersetzen: Klick auf einen Block, alle gleichen werden durch den gewählten ersetzt
                         (nur in der Auswahl, wenn eine da ist, sonst im ganzen Level)
    Enter                Auswahl mit dem gewählten Block füllen (Umschalt+Enter = nur der Rahmen)
    H / V                Zwischenablage spiegeln: waagerecht / senkrecht (auch während des Einfügens)
    , und .              Pinselgröße kleiner / größer (auch Strg + Mausrad). Gilt für Pinsel, Linie, Radierer.
    Rechteck / Ellipse + Umschalt    nur der Rahmen (hohl), praktisch für Wände, Räume und Bögen
    Auswahl (M)          Bereich aufziehen, dann  Strg+C kopieren, Strg+X ausschneiden, Entf löschen,
                         Strg+V einfügen (Klick setzt, Umschalt = auch Luft mitkopieren, Esc/Rechtsklick = fertig),
                         Strg+A alles auswählen. Die Zwischenablage bleibt beim Zonenwechsel erhalten.
    G / N                Gitter / Minimap an/aus (Minimap unten rechts: anklicken springt dorthin)
    F2                   nächste Zone
    Strg+Z / Strg+Y      Rückgängig / Wiederholen
    Strg+S               Speichern
    F5                   Speichern und diese Zone im Spiel testen
    F6                   Speichern und ab der Kachel unter der Maus testen (im Spiel lädt F6 neu)
    Pos1                 Ansicht zurücksetzen
    Über den Rand malen  das Level wächst automatisch nach links, rechts oder oben
    "Level prüfen"       sucht Fehler (kein Spielerstart, Objekte in Blöcken oder in der Luft ...) und markiert sie rot

BLÖCKE: fest sind Erde, Fels, Höhlenfels, Ziegel, Holz, Baumstamm, Moosstein, Sand, Schnee, Burgstein, Eis,
        Pflaster, Obsidian, Marmor, Metall, Gold, Dachziegel, Erz, Wolke, Magmastein, Strohballen, Kristallblock.
        Schaden (!): Dornen, Felsspitzen, Lava, Säure, Glut, Kaktus.
        Nicht fest (Deko): Wasser, Ranken, Höhlenwand, Spinnennetz, Kette, Gitter, Hohes Gras, Blumen,
        Laterne, Knochen, Zaun, Banner.
PANEL: die Überschriften links lassen sich anklicken und klappen den Abschnitt zu oder auf.
       Unter "Blöcke" stehen die zuletzt benutzten Blöcke zum schnellen Wechseln.

OBJEKTE stehen auf der Kachel, auf die du klickst: klicke die LUFT-Kachel direkt über dem Boden.
Der Spielerstart und die Dämmerungs-Marke sind einmalig; setzt du sie neu, wandern sie.

ZONEN-EINSTELLUNGEN (im Panel): Himmel (Farbstimmung), Hintergrund (Wald / Höhle / Höhle mit deinen
Bildern), Dunkelheit (0 = hell, sonst Lichtkegel um Spieler, Feuer, Fackeln ...) und der Titel.
"""

import random
import subprocess
import sys
from collections import deque
from pathlib import Path

import pygame

from . import leveldaten as ld
from .blocks import MINI_COL, TW, preview_tile
from .leveldaten import (
    AREAS, AREA_IDS, AREA_NAMES, BACKGROUNDS, BLOCKS, BLOCK_GROUPS, BLOCK_INFO, DARK_STEPS, HAZARDS,
    NO_EXTEND, OBJECTS, OBJECT_INFO, SKIES, SOLID, UNIQUE_OBJECTS,
)


HERE = ld.HERE                                  # Projektordner (Spiel/)
WIN_W, WIN_H = 1280, 800
PANEL_W, STATUS_H = 300, 26
MAP_W, MAP_H = WIN_W - PANEL_W, WIN_H - STATUS_H
ZOOMS = (8, 12, 16, 24, 32, 48)

BG_PANEL, TEXT, DIM, GOLD = (30, 33, 44), (226, 226, 232), (130, 134, 150), (235, 195, 90)
BTN, BTN_HOT = (48, 53, 72), (66, 74, 104)
SKY_COL = {"day": (122, 178, 232), "dusk": (206, 132, 112), "night": (20, 24, 48)}
CAVE_COL = (30, 32, 46)
OBJ_COL = {"player": (80, 200, 120), "werewolf": (214, 72, 62), "boss": (150, 30, 160), "enemy": (232, 152, 60),
           "enemy2": (172, 104, 222), "fire": (255, 150, 50), "tree": (58, 140, 70),
           "exit": (80, 220, 140), "torch": (240, 170, 70), "crystal_blue": (90, 150, 255),
           "crystal_violet": (165, 105, 255), "crystal_teal": (70, 225, 195), "mushroom": (200, 56, 50),
           "stalactite": (130, 128, 160), "dusk": (120, 110, 200)}
OBJ_LETTER = {"player": "S", "werewolf": "W", "enemy": "1", "enemy2": "2", "boss": "B"}
BLOCK_ORDER = [c for c, _, _ in BLOCKS] + ["."]
OBJECT_ORDER = [t for t, _ in OBJECTS]
BLOCK_NAMES = {c: n for c, n, _ in BLOCKS}
TOOL_NAMES = {"brush": "Pinsel", "line": "Linie", "rect": "Rechteck", "ellipse": "Ellipse", "fill": "Füllen",
              "pick": "Pipette", "select": "Auswahl", "scatter": "Streuen", "replace": "Ersetzen"}
TOOL_HINT = {"scatter": "Streuen: setzt den Block zufällig auf freie Luft (mindestens Pinselgröße 3)",
             "replace": "Ersetzen: Klick auf einen Block, alle gleichen (in der Auswahl, sonst überall) werden ersetzt"}
RECENT_N = 6                                                       # Plätze in der Leiste "Zuletzt benutzt"
PAL_COLS, PAL_CW, PAL_CH, PAL_GAP = 6, 116, 36, 6                  # Block-Palette (Tab)
BRUSH_MAX = 6


_TILE_CACHE = {}


def draw_block(surf, ch, r, above_solid, x=0, y=0, above_ch=None, alpha=None):
    """Zeichnet einen Block mit den Texturen aus blocks.py (dieselben wie im Spiel). x, y bestimmen die Variante,
    above_ch ist das Zeichen darüber (für Lava-/Säure-Oberfläche). alpha = durchscheinend (Vorschau)."""
    ts = r.width
    var = (x * 7 + y * 13) % 4
    key = (ch, ts, bool(above_solid), above_ch if ch in ("R", "X") else None, var)
    img = _TILE_CACHE.get(key)
    if img is None:
        base = preview_tile(ch, bool(above_solid), var, above_ch)
        img = base if ts == TW else pygame.transform.scale(base, (ts, ts))
        _TILE_CACHE[key] = img
    if alpha is not None:
        akey = key + (alpha,)
        ghost = _TILE_CACHE.get(akey)
        if ghost is None:
            ghost = img.copy()
            ghost.set_alpha(alpha)
            _TILE_CACHE[akey] = ghost
        img = ghost
    surf.blit(img, r.topleft)


class Editor:
    def __init__(self, area="cave"):
        pygame.init()
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Level-Editor")
        self.font = pygame.font.Font(None, 22)
        self.bfont = pygame.font.Font(None, 19)
        self.small = pygame.font.Font(None, 18)
        self.clock = pygame.time.Clock()

        self.area = area if area in AREA_IDS else "cave"
        self.data = ld.load_level(self.area)
        self.sel = ("block", "D")            # ("block", Zeichen) oder ("object", Typ)
        self.last_block = "D"
        self.tool = "brush"                  # brush | rect | fill | pick
        self.zi = 2
        self.cam_x = self.cam_y = 0
        self.undo, self.redo = [], []
        self.stroke = None
        self.pan = None
        self.grid = True
        self.dirty = False
        self.scroll = 0
        self.typing = None                   # Text, der gerade für den Titel getippt wird (sonst None)
        self.exit_to = "forest" if self.area == "cave" else "cave"
        self.msg, self.msg_frames = "", 0
        self.brush = 1                       # Pinselgröße (Kacheln)
        self.selection = None                # (x0, y0, x1, y1) mit dem Auswahl-Werkzeug
        self.clip = None                     # Zwischenablage: {w, h, tiles, objects}
        self.pasting = False                 # Einfügen-Modus: Vorschau hängt an der Maus
        self.minimap = True
        self.folded = set()                  # zugeklappte Abschnitte im Panel
        self.recent = []                     # zuletzt benutzte Blöcke
        self.palette = False                 # Block-Palette (Tab) offen?
        self._caption = ""
        self.mini_surf, self.mini_scale, self.mini_rect, self.mini_drag = None, 1.0, pygame.Rect(0, 0, 0, 0), False
        self._mini_tick = 0
        self.issues = []                     # rot markierte Problemstellen (Level prüfen)
        self._build_ui()
        self.reset_view()

    # ------------------------------------------------------------ Zugriff
    @property
    def ts(self):
        return ZOOMS[self.zi]

    @property
    def tiles(self):
        return self.data["tiles"]

    def say(self, text, frames=300):
        self.msg, self.msg_frames = text, frames

    # ------------------------------------------------------------ Oberfläche (Panel links, scrollbar)
    def _groups(self):
        """Blockgruppen für Panel und Palette. Blöcke ohne Gruppe landen unter 'Weitere'."""
        groups = list(BLOCK_GROUPS)
        known = {c for _, chars in groups for c in chars}
        extra = [c for c, _, _ in BLOCKS if c not in known]
        if extra:
            groups.append(("Weitere", extra))
        return groups

    def _build_ui(self):
        self.buttons, self.labels = [], []
        x, w = 10, PANEL_W - 20
        y = 8

        def head(text, key, col=GOLD):
            """Anklickbare Überschrift. Rückgabe: True, wenn der Abschnitt offen ist."""
            nonlocal y
            is_open = key not in self.folded
            self.buttons.append({"rect": pygame.Rect(x, y, w, 20), "kind": "fold", "value": key,
                                 "label": ("[-] " if is_open else "[+] ") + text, "col": col})
            y += 22
            return is_open

        def add(kind, value, label, col=0, cols=1):
            nonlocal y
            gap = 6
            bw = (w - gap * (cols - 1)) // cols
            self.buttons.append({"rect": pygame.Rect(x + col * (bw + gap), y, bw, 24),
                                 "kind": kind, "value": value, "label": label})
            if col == cols - 1:
                y += 27

        def grid(kind, entries, cols=2):
            nonlocal y
            for i, (value, label) in enumerate(entries):
                add(kind, value, label, i % cols, cols)
            if len(entries) % cols:
                y += 27

        if head("Zone bearbeiten  (F2)", "zone"):
            grid("area", [(a, n) for a, n in AREAS], cols=3)
            y += 4
        if head("Blöcke  (Tab = Palette)", "blocks"):
            self.labels.append(("Zuletzt benutzt", (x, y), DIM))
            y += 18
            for i in range(RECENT_N):
                add("recent", i, "", i, RECENT_N)
            idx = {ch: i for i, (ch, _, _) in enumerate(BLOCKS)}
            for gname, chars in self._groups():
                if head(gname, "g:" + gname, DIM):
                    grid("block", [(ch, (f"{idx[ch] + 1} " if idx[ch] < 9 else "") + BLOCK_NAMES[ch]) for ch in chars])
            grid("block", [(".", "0 Radierer")])
            y += 4
        if head("Objekte  (Umsch+1-9, Umsch+Q/E)", "objects"):
            grid("object", list(OBJECTS))
            y += 4
        if head("Werkzeug", "tools"):
            grid("tool", [("brush", "Pinsel (B)"), ("line", "Linie (L)"), ("rect", "Rechteck (R)"),
                          ("ellipse", "Ellipse (O)"), ("fill", "Füllen (F)"), ("pick", "Pipette (I)"),
                          ("select", "Auswahl (M)"), ("scatter", "Streuen (S)"), ("replace", "Ersetzen (T)")])
            grid("act", [("br-", "Pinsel kleiner ( , )"), ("br+", "")])
            grid("act", [("copy", "Kopieren"), ("cut", "Ausschn."), ("paste", "Einfügen")], cols=3)
            grid("act", [("flipx", "Spiegeln H"), ("flipy", "Spiegeln V"), ("fillsel", "Ausw. füllen")], cols=3)
            y += 4
        if head("Zone: Aussehen und Verbindung", "zone2"):
            for act in ("sky", "bg", "dark", "title", "exit_to"):
                add("act", act, "")
            y += 4
        if head("Größe", "size"):
            grid("act", [("l+", "Links +10"), ("r+", "Rechts +10"), ("l-", "Links -10"), ("r-", "Rechts -10"),
                         ("h+", "Oben +5"), ("h-", "Oben -5")])
            y += 4
        if head("Ansicht und Prüfung", "view"):
            grid("act", [("grid", "Gitter (G)"), ("minimap", "Minimap (N)")])
            add("act", "check", "Level prüfen")
            y += 4
        if head("Datei", "file"):
            add("act", "save", "Speichern (Strg+S)")
            add("act", "test", "Zone testen im Spiel (F5)")
            add("act", "restore", "Original wiederherstellen")
            add("act", "new", "Leeres Level")
        self.content_h = y + 10
        self.scroll = max(0, min(self.scroll, self._max_scroll()))

    def _max_scroll(self):
        return max(0, self.content_h - (WIN_H - STATUS_H))

    def _button_label(self, b):
        v = b["value"]
        if b["kind"] == "act":
            if v == "sky":
                return f"Himmel: {dict(SKIES)[self.data['sky']]}"
            if v == "bg":
                return f"Hintergrund: {dict(BACKGROUNDS)[self.data['bg']]}"
            if v == "dark":
                d = self.data["dark"]
                return f"Dunkelheit: {d if d else 'aus'}"
            if v == "title":
                return f"Titel: {self.data['title'] or '-'}"
            if v == "exit_to":
                return f"Neuer Ausgang -> {AREA_NAMES[self.exit_to]}"
            if v == "br+":
                return f"Pinsel größer ( . )  [{self.brush}]"
        return b["label"]

    def _is_selected(self, b):
        k, v = b["kind"], b["value"]
        if k == "area":
            return self.area == v
        if k == "block":
            return self.sel == ("block", v)
        if k == "recent":
            return v < len(self.recent) and self.sel == ("block", self.recent[v])
        if k == "object":
            return self.sel == ("object", v)
        if k == "tool":
            return self.tool == v and self.sel[0] == "block"
        if k == "act" and v == "grid":
            return self.grid
        if k == "act" and v == "minimap":
            return self.minimap
        return False

    def _click_button(self, b):
        k, v = b["kind"], b["value"]
        if k == "area":
            self.switch_area(v)
        elif k == "fold":
            self.folded ^= {v}
            self._build_ui()
        elif k == "recent":
            if v < len(self.recent):
                self._click_button({"kind": "block", "value": self.recent[v]})
        elif k == "block":
            self.sel = ("block", v)
            self.last_block = v
            if v != "." and v not in self.recent:
                self.recent.insert(0, v)
                del self.recent[RECENT_N:]
            if self.tool == "pick":
                self.tool = "brush"
        elif k == "object":
            self.sel = ("object", v)
        elif k == "tool":
            self.tool = v
            if self.sel[0] == "object":
                self.sel = ("block", self.last_block)
        else:
            self._action(v)

    def _cycle(self, ids, cur, step=1):
        return ids[(ids.index(cur) + step) % len(ids)]

    def _action(self, a):
        if a in ("l+", "l-", "r+", "r-", "h+", "h-"):
            n = {"+": 1, "-": -1}[a[1]]
            self.resize(dl=10 * n if a[0] == "l" else 0, dr=10 * n if a[0] == "r" else 0,
                        dh=5 * n if a[0] == "h" else 0)
        elif a == "sky":
            self.push_undo()
            self.data["sky"] = self._cycle([s for s, _ in SKIES], self.data["sky"])
        elif a == "bg":
            self.push_undo()
            self.data["bg"] = self._cycle([b for b, _ in BACKGROUNDS], self.data["bg"])
        elif a == "dark":
            self.push_undo()
            d = self.data["dark"]
            nxt = next((s for s in DARK_STEPS if s > d), DARK_STEPS[0])
            self.data["dark"] = nxt
        elif a == "title":
            self.typing = self.data["title"]
        elif a == "exit_to":
            self.exit_to = self._cycle(AREA_IDS, self.exit_to)
            self.say(f"Neue Ausgänge führen in: {AREA_NAMES[self.exit_to]}  (klicke einen vorhandenen Ausgang "
                     f"mit dem Ausgang-Objekt an, um sein Ziel zu ändern)", 500)
        elif a == "br-":
            self.set_brush(self.brush - 1)
        elif a == "br+":
            self.set_brush(self.brush + 1)
        elif a == "grid":
            self.grid = not self.grid
        elif a == "minimap":
            self.minimap = not self.minimap
        elif a == "check":
            self.validate()
        elif a == "copy":
            self.copy_selection()
        elif a == "cut":
            self.copy_selection(cut=True)
        elif a == "paste":
            self.start_paste()
        elif a == "flipx":
            self.flip_clip(False)
        elif a == "flipy":
            self.flip_clip(True)
        elif a == "fillsel":
            self.fill_selection()
        elif a == "save":
            self.save()
        elif a == "test":
            self.test()
        elif a == "new":
            self.push_undo()
            self.data = ld.default_level(self.area)
            if self.area == "cave":
                self.data.update(bg="cave_img", dark=175)
            self.reset_view()
            self.say("Leeres Level (Strg+Z holt dein altes zurück)")
        elif a == "restore":
            self.restore_original()

    # ------------------------------------------------------------ Zonen
    def switch_area(self, area):
        if area == self.area:
            return
        if self.dirty and self.save():
            return                                       # Speichern fehlgeschlagen: nicht wechseln
        self.area = area
        self.data = ld.load_level(area)
        self.undo.clear()
        self.redo.clear()
        self.stroke = None
        self.selection, self.pasting, self.issues, self.mini_surf = None, False, [], None
        self.dirty = False
        self.exit_to = "forest" if area == "cave" else "cave"
        self.reset_view()
        self.say(f"Zone: {AREA_NAMES[area]}  ({ld.area_file(area).name})")

    def restore_original(self):
        if self.area not in ("cave", "forest"):
            self.say("Für das eigene Level gibt es kein Original (nutze 'Leeres Level')")
            return
        try:
            data = ld.import_original(self.area)
        except Exception as err:                         # noqa: BLE001
            self.say(f"Import fehlgeschlagen: {type(err).__name__}: {err}", 700)
            return
        self.push_undo()
        self.data = data
        self.reset_view()
        self.say("Original wiederhergestellt (Strg+Z holt deine Version zurück)", 400)

    # ------------------------------------------------------------ Rückgängig
    def snap(self):
        d = self.data
        return (d["w"], d["h"], d["sky"], d["bg"], d["dark"], d["title"],
                ["".join(r) for r in d["tiles"]], [dict(o) for o in d["objects"]])

    def restore(self, s):
        w, h, sky, bg, dark, title, rows, objs = s
        self.data = {"w": w, "h": h, "sky": sky, "bg": bg, "dark": dark, "title": title,
                     "tiles": [list(r) for r in rows], "objects": [dict(o) for o in objs]}

    def push_undo(self):
        self.undo.append(self.snap())
        del self.undo[:-200]
        self.redo.clear()
        self.dirty = True
        self.issues = []

    def do_undo(self):
        if self.undo:
            self.redo.append(self.snap())
            self.restore(self.undo.pop())
            self.dirty = True
            self.say("Rückgängig")

    def do_redo(self):
        if self.redo:
            self.undo.append(self.snap())
            self.restore(self.redo.pop())
            self.dirty = True
            self.say("Wiederholt")

    # ------------------------------------------------------------ Bearbeiten
    def in_bounds(self, x, y):
        return 0 <= x < self.data["w"] and 0 <= y < self.data["h"]

    def remove_objects_at(self, x, y):
        self.data["objects"] = [o for o in self.data["objects"] if not (o["x"] == x and o["y"] == y)]

    def remove_exit_at(self, x, y):
        """Rechtsklick auf irgendeinen Teil der Tür (2 breit, 3 hoch) entfernt den Ausgang."""
        before = len(self.data["objects"])
        self.data["objects"] = [o for o in self.data["objects"]
                                if not (o["type"] == "exit" and o["x"] <= x <= o["x"] + 1 and o["y"] - 2 <= y <= o["y"])]
        return len(self.data["objects"]) != before

    def place_object(self, t, x, y):
        self.remove_objects_at(x, y)
        if t in UNIQUE_OBJECTS:
            self.data["objects"] = [o for o in self.data["objects"] if o["type"] != t]
        obj = {"type": t, "x": x, "y": y}
        if t == "exit":
            obj["to"] = self.exit_to
        self.data["objects"].append(obj)

    def set_tile(self, x, y, ch):
        if self.in_bounds(x, y):
            self.tiles[y][x] = ch
            if ch == ".":
                self.remove_objects_at(x, y)

    def apply_cell(self, x, y, erase):
        ch = "." if erase else (self.sel[1] if self.sel[0] == "block" else None)
        if ch is not None:
            self.set_tile(x, y, ch)

    @staticmethod
    def line_cells(x0, y0, x1, y1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            yield x0, y0
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def flood(self, x, y, ch):
        t = self.tiles
        target = t[y][x]
        if target == ch:
            return
        w, h = self.data["w"], self.data["h"]
        q, n = deque([(x, y)]), 0
        while q and n < 60000:
            cx, cy = q.popleft()
            if t[cy][cx] != target:
                continue
            t[cy][cx] = ch
            n += 1
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if 0 <= nx < w and 0 <= ny < h and t[ny][nx] == target:
                    q.append((nx, ny))

    def fill_rect(self, a, b, erase, hollow=False):
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if hollow and x0 < x < x1 and y0 < y < y1:
                    continue
                self.apply_cell(x, y, erase)

    def resize(self, dl=0, dr=0, dh=0, undo=True):
        """Level vergrößern/verkleinern: links (dl), rechts (dr), oben (dh). Der Boden bleibt unten.
        Neue Spalten setzen die Randspalte fort. Rückgabe: True, wenn sich etwas geändert hat."""
        d = self.data
        w, h = d["w"], d["h"]
        nw = w + dl + dr
        nh = max(ld.MIN_H, min(ld.MAX_H, h + dh))
        dh = nh - h
        if nw > ld.MAX_W or nw < ld.MIN_W:
            self.say(f"Breite am Limit ({ld.MIN_W}-{ld.MAX_W})")
            return False
        if (dl, dr, dh) == (0, 0, 0):
            self.say("Höhe am Limit")
            return False
        if undo:
            self.push_undo()
        else:
            self.dirty = True
        tiles = d["tiles"]
        if dh > 0:
            tiles = [["."] * w for _ in range(dh)] + tiles
        elif dh < 0:
            tiles = tiles[-dh:]
        new = []
        for row in tiles:
            row = list(row)
            if dl > 0:
                row = [("." if row[0] in NO_EXTEND else row[0])] * dl + row
            elif dl < 0:
                row = row[-dl:]
            if dr > 0:
                row = row + [("." if row[-1] in NO_EXTEND else row[-1])] * dr
            elif dr < 0:
                row = row[:dr]
            new.append(row)
        objs = []
        for o in d["objects"]:
            o["x"] += dl
            o["y"] += dh
            if 0 <= o["x"] < nw and 0 <= o["y"] < nh:
                objs.append(o)
        d.update({"w": nw, "h": nh, "tiles": new, "objects": objs})
        self.cam_x += dl * self.ts                      # Ansicht bleibt an derselben Stelle
        self.cam_y += dh * self.ts
        self.say(f"Größe: {nw} x {nh}")
        return True

    def grow_for(self, x, y):
        """Wächst so, dass Kachel (x, y) im Level liegt. Rückgabe: (Verschiebung x, Verschiebung y)."""
        w = self.data["w"]
        dl = (-x + 9) // 10 * 10 if x < 0 else 0
        dr = (x - w + 10) // 10 * 10 if x >= w else 0
        dh = (-y + 4) // 5 * 5 if y < 0 else 0
        if (dl or dr or dh) and self.resize(dl, dr, dh, undo=False):
            return dl, dh
        return 0, 0

    # ------------------------------------------------------------ Pinsel und Formen
    def set_brush(self, n):
        self.brush = max(1, min(BRUSH_MAX, n))
        self.say(f"Pinselgröße {self.brush}", 120)

    def footprint(self, x, y, n=None):
        """Kacheln, die der Pinsel an (x, y) abdeckt (ab Größe 4 rund)."""
        n = n or self.brush
        if n == 1:
            return [(x, y)]
        lo, c = -(n // 2), (n - 1) / 2
        return [(x + lo + i, y + lo + j) for i in range(n) for j in range(n)
                if n < 4 or (i - c) ** 2 + (j - c) ** 2 <= (n / 2) ** 2]

    def paint(self, x, y, erase, scatter=False):
        """scatter: nur ein Teil der Kacheln, und nur dort, wo noch Luft ist (für Gras, Blumen, Knochen ...)."""
        for cx, cy in self.footprint(x, y, max(self.brush, 3) if scatter else None):
            if self.in_bounds(cx, cy):
                if scatter and (self.tiles[cy][cx] != "." or random.random() > 0.3):
                    continue
                if erase:
                    self.remove_exit_at(cx, cy)
                self.apply_cell(cx, cy, erase)

    @staticmethod
    def ellipse_cells(a, b, hollow=False):
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        cx, cy = (x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2
        rx, ry = (x1 - x0 + 1) / 2, (y1 - y0 + 1) / 2

        def inside(x, y, ax, ay):
            return ax > 0 and ay > 0 and ((x + 0.5 - cx) / ax) ** 2 + ((y + 0.5 - cy) / ay) ** 2 <= 1.0

        return [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
                if inside(x, y, rx, ry) and not (hollow and inside(x, y, rx - 1, ry - 1))]

    # ------------------------------------------------------------ Auswahl, Kopieren, Einfügen
    def _in_sel(self, o):
        x0, y0, x1, y1 = self.selection
        return x0 <= o["x"] <= x1 and y0 <= o["y"] <= y1

    def clear_selection_content(self, undo=True):
        if not self.selection:
            self.say("Erst mit dem Auswahl-Werkzeug (M) einen Bereich aufziehen")
            return
        if undo:
            self.push_undo()
        x0, y0, x1, y1 = self.selection
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.tiles[y][x] = "."
        self.data["objects"] = [o for o in self.data["objects"] if not self._in_sel(o)]

    def copy_selection(self, cut=False):
        if not self.selection:
            self.say("Erst mit dem Auswahl-Werkzeug (M) einen Bereich aufziehen")
            return
        x0, y0, x1, y1 = self.selection
        objs = [dict(o, x=o["x"] - x0, y=o["y"] - y0) for o in self.data["objects"]
                if self._in_sel(o) and o["type"] not in UNIQUE_OBJECTS]
        self.clip = {"w": x1 - x0 + 1, "h": y1 - y0 + 1,
                     "tiles": ["".join(self.tiles[y][x0:x1 + 1]) for y in range(y0, y1 + 1)], "objects": objs}
        if cut:
            self.clear_selection_content()
        self.say(f"{'Ausgeschnitten' if cut else 'Kopiert'}: {self.clip['w']} x {self.clip['h']}  (Strg+V zum Einfügen)")

    def start_paste(self):
        if not self.clip:
            self.say("Zwischenablage leer: erst etwas auswählen (M) und mit Strg+C kopieren")
            return
        self.pasting = True
        self.stroke = None
        self.say("Klick setzt den Ausschnitt ein  -  Umschalt = auch Luft  -  Esc / Rechtsklick = fertig", 500)

    def do_paste(self, cx, cy, air=False):
        c = self.clip
        ox, oy = cx - c["w"] // 2, cy - c["h"] // 2
        self.push_undo()
        for j, row in enumerate(c["tiles"]):
            for i, ch in enumerate(row):
                x, y = ox + i, oy + j
                if self.in_bounds(x, y) and (ch != "." or air):
                    self.set_tile(x, y, ch)
        for o in c["objects"]:
            x, y = ox + o["x"], oy + o["y"]
            if self.in_bounds(x, y):
                self.remove_objects_at(x, y)
                self.data["objects"].append(dict(o, x=x, y=y))

    def flip_clip(self, vertical=False):
        """Spiegelt die Zwischenablage (auch während des Einfügens)."""
        c = self.clip
        if not c:
            self.say("Zwischenablage leer: erst etwas auswählen (M) und mit Strg+C kopieren")
            return
        if vertical:
            c["tiles"] = c["tiles"][::-1]
            for o in c["objects"]:
                if o["type"] != "exit":                                  # die Tür steht immer aufrecht
                    o["y"] = c["h"] - 1 - o["y"]
        else:
            c["tiles"] = [row[::-1] for row in c["tiles"]]
            for o in c["objects"]:
                o["x"] = max(0, c["w"] - (2 if o["type"] == "exit" else 1) - o["x"])
        self.say("Zwischenablage " + ("senkrecht" if vertical else "waagerecht") + " gespiegelt")

    def fill_selection(self, hollow=False):
        """Füllt die Auswahl mit dem gewählten Block (hollow: nur der Rahmen)."""
        if not self.selection:
            self.say("Erst mit dem Auswahl-Werkzeug (M) einen Bereich aufziehen")
            return
        if self.sel[0] != "block":
            self.say("Wähle erst einen Block (kein Objekt)")
            return
        self.push_undo()
        x0, y0, x1, y1 = self.selection
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if hollow and x0 < x < x1 and y0 < y < y1:
                    continue
                self.set_tile(x, y, self.sel[1])
        self.say(f"Auswahl gefüllt: {(x1 - x0 + 1) * (y1 - y0 + 1)} Kacheln")

    def replace_tiles(self, x, y):
        """Ersetzt alle Blöcke von der Sorte unter (x, y) durch den gewählten Block."""
        old, new = self.tiles[y][x], self.sel[1]
        if old == new:
            self.say("Das ist schon derselbe Block")
            return
        if self.selection:
            x0, y0, x1, y1 = self.selection
        else:
            x0, y0, x1, y1 = 0, 0, self.data["w"] - 1, self.data["h"] - 1
        cells = [(cx, cy) for cy in range(y0, y1 + 1) for cx in range(x0, x1 + 1) if self.tiles[cy][cx] == old]
        if not cells:
            self.say("In diesem Bereich gibt es den Block nicht (Auswahl mit Esc aufheben für das ganze Level)")
            return
        self.push_undo()
        for cx, cy in cells:
            self.set_tile(cx, cy, new)
        self.say(f"{len(cells)} Kacheln ersetzt ({'in der Auswahl' if self.selection else 'im ganzen Level'})")

    def object_at(self, x, y):
        """Objekt, das auf der Kachel (x, y) steht (Ausgang: irgendein Teil der Tür)."""
        for o in reversed(self.data["objects"]):
            if o["type"] == "exit":
                if o["x"] <= x <= o["x"] + 1 and o["y"] - 2 <= y <= o["y"]:
                    return o
            elif o["x"] == x and o["y"] == y:
                return o
        return None

    # ------------------------------------------------------------ Level prüfen
    def validate(self):
        d, t = self.data, self.tiles
        w, h = d["w"], d["h"]

        def solid(x, y):
            return 0 <= x < w and 0 <= y < h and t[y][x] in SOLID

        issues, notes = [], []

        def bad(o, text):
            issues.append((o["x"], o["y"]))
            if text not in notes:
                notes.append(text)

        if not any(o["type"] == "player" for o in d["objects"]):
            notes.append("kein Spielerstart")
        for o in d["objects"]:
            x, y, typ = o["x"], o["y"], o["type"]
            if typ == "dusk":
                continue
            if typ == "exit":
                if o.get("to") == self.area:
                    bad(o, "Ausgang führt in dieselbe Zone")
                if not (solid(x, y + 1) and solid(x + 1, y + 1)):
                    bad(o, "Ausgang steht nicht auf festem Boden")
                continue
            if solid(x, y) and typ != "torch":
                bad(o, "Objekt steckt in einem Block")
            elif t[y][x] in HAZARDS and typ in ("player", "enemy", "enemy2", "werewolf", "boss", "fire"):
                bad(o, "Objekt steht in Schadensblock")
            elif typ == "torch" and not (solid(x - 1, y) or solid(x + 1, y)):
                bad(o, "Fackel ohne Wand daneben")
            elif typ == "stalactite" and not solid(x, y - 1):
                bad(o, "Stalaktit hängt nicht an einer Decke")
            elif typ in ("player", "enemy", "enemy2", "werewolf", "boss", "fire", "tree", "mushroom") \
                    and not any(solid(x, y + k) for k in range(1, 9)):
                bad(o, "Objekt schwebt (kein Boden darunter)")
        if not notes:
            self.issues = []
            self.say("Prüfung bestanden: keine Probleme gefunden", 300)
            return
        self.issues = issues
        if issues:
            x, y = issues[0]
            self.cam_x = int(x * self.ts - MAP_W / 2)
            self.cam_y = int(y * self.ts - MAP_H / 2)
            self.clamp_cam()
        self.say(f"{len(issues)} Stelle(n) markiert: " + "; ".join(notes[:3]), 700)

    # ------------------------------------------------------------ Minimap
    def _mini_build(self):
        d = self.data
        w, h = d["w"], d["h"]
        s = pygame.Surface((w, h))
        s.fill(SKY_COL[d["sky"]] if d["bg"] == "forest" else CAVE_COL)
        for y, row in enumerate(self.tiles):
            for x, ch in enumerate(row):
                if ch != ".":
                    s.set_at((x, y), MINI_COL.get(ch, (200, 0, 200)))
        for o in d["objects"]:
            if 0 <= o["x"] < w and 0 <= o["y"] < h:
                s.set_at((o["x"], o["y"]), OBJ_COL.get(o["type"], (255, 255, 255)))
        self.mini_scale = min(240 / w, 150 / h)
        self.mini_surf = pygame.transform.scale(s, (max(1, int(w * self.mini_scale)), max(1, int(h * self.mini_scale))))

    def _over_minimap(self, pos):
        return self.minimap and self.mini_surf is not None and self.mini_rect.collidepoint(pos)

    def _mini_jump(self, pos):
        sc = self.mini_scale
        tx, ty = (pos[0] - self.mini_rect.x) / sc, (pos[1] - self.mini_rect.y) / sc
        self.cam_x, self.cam_y = int(tx * self.ts - MAP_W / 2), int(ty * self.ts - MAP_H / 2)
        self.clamp_cam()

    # ------------------------------------------------------------ Datei
    def save(self):
        err = ld.save_level(self.data, self.area)
        if err:
            self.say(err, 600)
        else:
            self.dirty = False
            self.say(f"Gespeichert: {ld.area_file(self.area).name}")
        return err

    def test(self, at_cursor=False):
        args = []
        if at_cursor:
            mx, my = pygame.mouse.get_pos()
            cx, cy = self.cell_at((mx, my))
            if mx < PANEL_W or my >= MAP_H or not self.in_bounds(cx, cy):
                self.say("F6: Maus auf eine Kachel im Level halten")
                return
            if self.tiles[cy][cx] in SOLID:
                self.say("Dort ist ein Block - zeig auf die Luft darüber")
                return
            args = [f"--spawn={cx},{cy}"]
        if self.save():
            return
        main = HERE / "main.py"
        if not main.exists():
            self.say("main.py nicht gefunden (Editor muss im Spielordner liegen)", 600)
            return
        try:
            subprocess.Popen([sys.executable, str(main), f"--area={self.area}", *args], cwd=str(HERE))
        except OSError as err:
            self.say(f"Spiel konnte nicht gestartet werden: {err}", 600)
            return
        warn = "" if (args or any(o["type"] == "player" for o in self.data["objects"])) \
            else "  (Achtung: kein Spielerstart gesetzt)"
        self.say("Spiel gestartet" + warn, 400)

    # ------------------------------------------------------------ Ansicht
    def reset_view(self):
        self.cam_x = 0
        self.cam_y = self.data["h"] * self.ts - MAP_H
        self.clamp_cam()

    def clamp_cam(self):
        ts, d = self.ts, self.data
        m = 320                                          # Platz außerhalb des Levels (zum Erweitern durch Malen)
        max_x = max(-m, d["w"] * ts - MAP_W + m)
        max_y = max(-m, d["h"] * ts - MAP_H + m)
        self.cam_x = max(-m, min(max_x, self.cam_x))
        self.cam_y = max(-m, min(max_y, self.cam_y))

    def zoom(self, step, anchor):
        ni = max(0, min(len(ZOOMS) - 1, self.zi + step))
        if ni == self.zi:
            return
        ax, ay = anchor[0] - PANEL_W, anchor[1]
        wx, wy = (self.cam_x + ax) / self.ts, (self.cam_y + ay) / self.ts
        self.zi = ni
        self.cam_x, self.cam_y = int(wx * self.ts - ax), int(wy * self.ts - ay)
        self.clamp_cam()

    def cell_at(self, pos):
        return (pos[0] - PANEL_W + self.cam_x) // self.ts, (pos[1] + self.cam_y) // self.ts

    # ------------------------------------------------------------ Eingabe
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.quit()
        elif e.type == pygame.KEYDOWN:
            self.on_key(e)
        elif e.type == pygame.MOUSEWHEEL:
            pos = pygame.mouse.get_pos()
            if self.palette:
                return
            if pos[0] < PANEL_W:
                self.scroll = max(0, min(self._max_scroll(), self.scroll - e.y * 40))
            elif e.y:
                mods = pygame.key.get_mods()
                if mods & pygame.KMOD_ALT:                                    # Alt + Rad: Block wechseln
                    cur = self.sel[1] if self.sel[0] == "block" else self.last_block
                    self._click_button({"kind": "block", "value": self._cycle(BLOCK_ORDER, cur, -1 if e.y > 0 else 1)})
                elif mods & (pygame.KMOD_CTRL | pygame.KMOD_META):            # Strg + Rad: Pinselgröße
                    self.set_brush(self.brush + (1 if e.y > 0 else -1))
                else:
                    self.zoom(1 if e.y > 0 else -1, pos)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            self.on_down(e)
        elif e.type == pygame.MOUSEMOTION:
            self.on_motion(e)
        elif e.type == pygame.MOUSEBUTTONUP:
            self.on_up(e)

    def _type_key(self, e):
        """Titel eingeben: Enter = übernehmen, Esc = abbrechen."""
        if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.typing != self.data["title"]:
                self.push_undo()
                self.data["title"] = self.typing
            self.typing = None
        elif e.key == pygame.K_ESCAPE:
            self.typing = None
        elif e.key == pygame.K_BACKSPACE:
            self.typing = self.typing[:-1]
        elif e.unicode and e.unicode.isprintable() and len(self.typing) < 40:
            self.typing += e.unicode

    def on_key(self, e):
        if self.typing is not None:
            self._type_key(e)
            return
        if self.palette:                                                 # Palette offen: nur schließen
            if e.key in (pygame.K_TAB, pygame.K_ESCAPE):
                self.palette = False
            return
        mods = pygame.key.get_mods()
        ctrl = mods & (pygame.KMOD_CTRL | pygame.KMOD_META)
        shift = mods & pygame.KMOD_SHIFT
        if ctrl and e.key == pygame.K_z:
            (self.do_redo if shift else self.do_undo)()
        elif ctrl and e.key == pygame.K_y:
            self.do_redo()
        elif ctrl and e.key == pygame.K_s:
            self.save()
        elif ctrl and e.key == pygame.K_c:
            self.copy_selection()
        elif ctrl and e.key == pygame.K_x:
            self.copy_selection(cut=True)
        elif ctrl and e.key == pygame.K_v:
            self.start_paste()
        elif ctrl and e.key == pygame.K_a:
            self.tool, self.sel = "select", ("block", self.last_block)
            self.selection = (0, 0, self.data["w"] - 1, self.data["h"] - 1)
            self.say("Alles ausgewählt  (Strg+C kopieren, Entf löschen)")
        elif e.key == pygame.K_DELETE:
            self.clear_selection_content()
        elif e.key == pygame.K_TAB:
            self.stroke, self.pasting = None, False
            self.palette = True
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.fill_selection(hollow=bool(shift))
        elif not ctrl and e.key == pygame.K_h:
            self.flip_clip(False)
        elif not ctrl and e.key == pygame.K_v:
            self.flip_clip(True)
        elif e.key == pygame.K_F2:
            self.switch_area(self._cycle(AREA_IDS, self.area))
        elif e.key == pygame.K_F5:
            self.test()
        elif e.key == pygame.K_F6:
            self.test(at_cursor=True)
        elif e.key == pygame.K_HOME:
            self.reset_view()
        elif e.key == pygame.K_g:
            self.grid = not self.grid
        elif e.key == pygame.K_n:
            self.minimap = not self.minimap
        elif e.key in (pygame.K_COMMA, pygame.K_LEFTBRACKET):
            self.set_brush(self.brush - 1)
        elif e.key in (pygame.K_PERIOD, pygame.K_RIGHTBRACKET):
            self.set_brush(self.brush + 1)
        elif e.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
            self.zoom(1, (PANEL_W + MAP_W // 2, MAP_H // 2))
        elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.zoom(-1, (PANEL_W + MAP_W // 2, MAP_H // 2))
        elif e.key == pygame.K_ESCAPE:
            self.stroke = None
            self.pasting = False
            self.selection = None
        elif not ctrl and e.key in (pygame.K_q, pygame.K_e):
            step = -1 if e.key == pygame.K_q else 1
            if shift:
                cur = self.sel[1] if self.sel[0] == "object" else OBJECT_ORDER[0 if step > 0 else -1]
                nxt = self._cycle(OBJECT_ORDER, cur, step if self.sel[0] == "object" else 0)
                self._click_button({"kind": "object", "value": nxt})
            else:
                cur = self.sel[1] if self.sel[0] == "block" else self.last_block
                self._click_button({"kind": "block", "value": self._cycle(BLOCK_ORDER, cur, step)})
        elif not ctrl and shift and pygame.K_1 <= e.key <= pygame.K_9 and e.key - pygame.K_1 < len(OBJECTS):
            self._click_button({"kind": "object", "value": OBJECTS[e.key - pygame.K_1][0]})
        elif not ctrl:
            tools = {pygame.K_b: "brush", pygame.K_l: "line", pygame.K_r: "rect", pygame.K_o: "ellipse",
                     pygame.K_f: "fill", pygame.K_i: "pick", pygame.K_m: "select",
                     pygame.K_s: "scatter", pygame.K_t: "replace"}
            if e.key in tools:
                self._click_button({"kind": "tool", "value": tools[e.key]})
            elif e.key == pygame.K_0:
                self._click_button({"kind": "block", "value": "."})
            elif pygame.K_1 <= e.key <= pygame.K_9 and e.key - pygame.K_1 < len(BLOCKS):
                self._click_button({"kind": "block", "value": BLOCKS[e.key - pygame.K_1][0]})

    def _palette_click(self, e):
        if e.button == 1:
            box, cells, _ = self._palette_layout()
            for r, ch in cells:
                if r.collidepoint(e.pos):
                    self._click_button({"kind": "block", "value": ch})
                    self.palette = False
                    return
            if box.collidepoint(e.pos):
                return
        self.palette = False                                            # Klick daneben oder Rechtsklick schließt

    def on_down(self, e):
        if self.palette:
            self._palette_click(e)
            return
        if e.button == 2 or (e.button == 1 and e.pos[0] >= PANEL_W and pygame.key.get_pressed()[pygame.K_SPACE]):
            self.pan = (e.pos, self.cam_x, self.cam_y)                    # mittlere Maus oder Leertaste + ziehen
            return
        if e.button not in (1, 3):
            return
        if e.pos[0] < PANEL_W:
            if e.button == 1 and e.pos[1] < MAP_H:
                for b in self.buttons:
                    if b["rect"].move(0, -self.scroll).collidepoint(e.pos):
                        self._click_button(b)
                        break
            return
        if e.pos[1] >= MAP_H:
            return
        if e.button == 1 and self._over_minimap(e.pos):
            self.mini_drag = True
            self._mini_jump(e.pos)
            return
        x, y = self.cell_at(e.pos)
        if e.button == 3 and (self.pasting or (self.tool == "select" and self.selection)):
            self.pasting, self.selection, self.stroke = False, None, None  # Rechtsklick: Auswahl / Einfügen beenden
            return
        if self.pasting and e.button == 1:
            self.do_paste(x, y, bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
            return
        pushed = False
        if (e.button == 1 and not self.in_bounds(x, y) and self.tool == "brush"
                and self.sel[0] == "block" and self.sel[1] != "."):      # über den Rand malen = Level wächst
            self.push_undo()
            pushed = True
            ox, oy = self.grow_for(x, y)
            x, y = x + ox, y + oy
        if not self.in_bounds(x, y):
            return
        if e.button == 3:                                              # rechts = löschen
            self.push_undo()
            self.stroke = {"btn": 3, "tool": "brush", "last": (x, y)}
            self.paint(x, y, True)
            return
        if self.sel[0] == "object":
            self.push_undo()
            self.place_object(self.sel[1], x, y)
            return
        if self.tool == "pick":
            obj = self.object_at(x, y)
            if obj:                                                    # Pipette nimmt auch Objekte auf
                self.sel = ("object", obj["type"])
                if obj["type"] == "exit":
                    self.exit_to = obj.get("to", self.exit_to)
                self.say(f"Objekt aufgenommen: {dict(OBJECTS)[obj['type']]}", 150)
            else:
                ch = self.tiles[y][x]
                self._click_button({"kind": "block", "value": ch})
            self.tool = "brush"
        elif self.tool == "replace":
            self.replace_tiles(x, y)
        elif self.tool == "fill":
            self.push_undo()
            self.flood(x, y, self.sel[1])
        elif self.tool in ("rect", "line", "ellipse", "select"):
            self.stroke = {"btn": 1, "tool": self.tool, "start": (x, y), "last": (x, y)}
        else:
            if not pushed:
                self.push_undo()
            self.stroke = {"btn": 1, "tool": self.tool, "last": (x, y)}
            self.paint(x, y, False, scatter=self.tool == "scatter")

    def on_motion(self, e):
        if self.mini_drag:
            self._mini_jump(e.pos)
            return
        if self.pan:
            (px, py), cx, cy = self.pan
            self.cam_x, self.cam_y = cx - (e.pos[0] - px), cy - (e.pos[1] - py)
            self.clamp_cam()
            return
        if not self.stroke:
            return
        x, y = self.cell_at(e.pos)
        if (self.stroke["tool"] == "brush" and self.stroke["btn"] == 1 and not self.in_bounds(x, y)
                and self.sel[0] == "block" and self.sel[1] != "."):
            ox, oy = self.grow_for(x, y)
            lx, ly = self.stroke["last"]
            self.stroke["last"] = (lx + ox, ly + oy)
            x, y = x + ox, y + oy
        if self.stroke["tool"] in ("brush", "scatter"):
            for cx, cy in self.line_cells(*self.stroke["last"], x, y):
                self.paint(cx, cy, self.stroke["btn"] == 3,
                           scatter=self.stroke["tool"] == "scatter" and self.stroke["btn"] == 1)
        self.stroke["last"] = (x, y)

    def on_up(self, e):
        if e.button == 1 and self.mini_drag:
            self.mini_drag = False
            return
        if e.button in (1, 2) and self.pan:
            self.pan = None
            return
        if e.button in (1, 3) and self.stroke:
            s, self.stroke = self.stroke, None
            if e.button != 1 or s["tool"] not in ("rect", "line", "ellipse", "select"):
                return
            x, y = self.cell_at(e.pos)
            a = s["start"]
            if s["tool"] == "select":
                x, y = max(0, min(self.data["w"] - 1, x)), max(0, min(self.data["h"] - 1, y))
                self.selection = (min(a[0], x), min(a[1], y), max(a[0], x), max(a[1], y))
                x0, y0, x1, y1 = self.selection
                self.say(f"Auswahl {x1 - x0 + 1} x {y1 - y0 + 1}:  Strg+C kopieren, Strg+X ausschneiden, Entf löschen", 400)
                return
            self.push_undo()
            if not self.in_bounds(x, y):
                ox, oy = self.grow_for(x, y)
                a, x, y = (a[0] + ox, a[1] + oy), x + ox, y + oy
            b = (max(0, min(self.data["w"] - 1, x)), max(0, min(self.data["h"] - 1, y)))
            hollow = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
            if s["tool"] == "rect":
                self.fill_rect(a, b, False, hollow=hollow)
            elif s["tool"] == "line":
                for cx, cy in self.line_cells(*a, *b):
                    self.paint(cx, cy, False)
            else:
                for cx, cy in self.ellipse_cells(a, b, hollow):
                    self.apply_cell(cx, cy, False)

    def quit(self):
        if self.dirty:
            self.save()
        pygame.quit()
        sys.exit()

    # ------------------------------------------------------------ Zeichnen
    def draw_object(self, surf, o):
        ts = self.ts
        t = o["type"]
        x, y = PANEL_W + o["x"] * ts - self.cam_x, o["y"] * ts - self.cam_y
        col = OBJ_COL[t]
        if t == "tree":
            pygame.draw.rect(surf, (100, 72, 48), (x + int(ts * 0.38), y - ts, max(2, int(ts * 0.24)), 2 * ts))
            pygame.draw.circle(surf, col, (x + ts // 2, y - ts), int(ts * 1.1))
        elif t == "fire":
            pygame.draw.polygon(surf, col, [(x + int(ts * 0.15), y + ts), (x + int(ts * 0.85), y + ts),
                                            (x + ts // 2, y + int(ts * 0.1))])
            pygame.draw.polygon(surf, (255, 226, 120), [(x + int(ts * 0.35), y + ts), (x + int(ts * 0.65), y + ts),
                                                        (x + ts // 2, y + int(ts * 0.45))])
        elif t == "exit":
            w, h = 2 * ts, 3 * ts
            door = pygame.Surface((w, h), pygame.SRCALPHA)
            door.fill((*col, 70))
            surf.blit(door, (x, y - 2 * ts))
            pygame.draw.rect(surf, col, (x, y - 2 * ts, w, h), 2)
            label = self.font.render("-> " + AREA_NAMES.get(o.get("to", ""), "?"), True, (240, 255, 245))
            surf.blit(label, label.get_rect(center=(x + ts, y - ts // 2)))
        elif t == "torch":
            pygame.draw.rect(surf, (110, 76, 46), (x + ts // 2 - 1, y + ts // 3, max(2, ts // 6), ts // 2))
            pygame.draw.polygon(surf, col, [(x + ts // 4, y + ts // 3), (x + ts * 3 // 4, y + ts // 3),
                                            (x + ts // 2, y - ts // 5)])
        elif t.startswith("crystal_"):
            cx = x + ts // 2
            pygame.draw.polygon(surf, col, [(cx, y + 1), (cx + ts // 3, y + ts // 2), (cx, y + ts - 1), (cx - ts // 3, y + ts // 2)])
            pygame.draw.polygon(surf, (225, 240, 255), [(cx, y + 1), (cx - ts // 3, y + ts // 2), (cx, y + ts // 2)])
        elif t == "mushroom":
            pygame.draw.rect(surf, (232, 226, 210), (x + ts // 2 - 1, y + ts // 2, max(2, ts // 5), ts // 2))
            pygame.draw.ellipse(surf, col, (x + ts // 6, y + ts // 5, ts * 2 // 3, ts // 2))
        elif t == "stalactite":
            pygame.draw.polygon(surf, col, [(x + ts // 6, y), (x + ts * 5 // 6, y), (x + ts // 2, y + ts)])
            pygame.draw.polygon(surf, (255, 90, 90), [(x + ts // 2 - 2, y + ts // 2), (x + ts // 2 + 2, y + ts // 2),
                                                      (x + ts // 2, y + ts)], 1)
        elif t == "dusk":
            for yy in range(0, MAP_H, 12):
                pygame.draw.line(surf, col, (x, yy), (x, yy + 6), 2)
            label = self.font.render("Dämmerung ab hier ->", True, (210, 205, 255))
            surf.blit(label, (x + 4, max(6, y)))
        else:
            body = pygame.Rect(x + int(ts * 0.1), y + ts - int(ts * 2.2), int(ts * 0.8), int(ts * 2.2))
            pygame.draw.rect(surf, col, body, border_radius=3)
            pygame.draw.rect(surf, (20, 20, 28), body, 1, border_radius=3)
            if ts >= 12:
                img = self.font.render(OBJ_LETTER[t], True, (20, 20, 28))
                surf.blit(img, img.get_rect(center=(body.centerx, body.y + ts // 2 + 2)))

    def _cell_rect(self, x, y):
        ts = self.ts
        return pygame.Rect(PANEL_W + x * ts - self.cam_x, y * ts - self.cam_y, ts, ts)

    def _ghost_cells(self, surf, cells):
        """Durchscheinende Vorschau des gewählten Blocks auf den Kacheln."""
        if self.sel[0] != "block":
            return
        ch = self.sel[1]
        for x, y in cells[:4000]:
            if self.in_bounds(x, y):
                r = self._cell_rect(x, y)
                if ch == ".":
                    pygame.draw.rect(surf, (220, 90, 90), r, 1)
                else:
                    draw_block(surf, ch, r, False, x, y, None, alpha=150)

    def _draw_selection(self, surf):
        sel = self.selection
        if self.stroke and self.stroke["tool"] == "select":
            a = self.stroke["start"]
            cx, cy = self.cell_at(pygame.mouse.get_pos())
            sel = (min(a[0], cx), min(a[1], cy), max(a[0], cx), max(a[1], cy))
        if not sel:
            return
        x0, y0, x1, y1 = sel
        ts = self.ts
        r = pygame.Rect(PANEL_W + x0 * ts - self.cam_x, y0 * ts - self.cam_y, (x1 - x0 + 1) * ts, (y1 - y0 + 1) * ts)
        vis = r.clip(pygame.Rect(PANEL_W, 0, MAP_W, MAP_H))
        if vis.width > 0 and vis.height > 0:
            ov = pygame.Surface(vis.size, pygame.SRCALPHA)
            ov.fill((*GOLD, 50))
            surf.blit(ov, vis.topleft)
        pygame.draw.rect(surf, GOLD, r, 2)

    def _draw_paste_ghost(self, surf, cx, cy):
        c, ts = self.clip, self.ts
        ox, oy = cx - c["w"] // 2, cy - c["h"] // 2
        if c["w"] * ts <= 6000 and c["h"] * ts <= 3000:
            tmp = pygame.Surface((c["w"] * ts, c["h"] * ts), pygame.SRCALPHA)
            for j, row in enumerate(c["tiles"]):
                for i, ch in enumerate(row):
                    if ch != ".":
                        above = c["tiles"][j - 1][i] if j > 0 else None
                        draw_block(tmp, ch, pygame.Rect(i * ts, j * ts, ts, ts), above in SOLID, ox + i, oy + j, above)
            tmp.set_alpha(180)
            surf.blit(tmp, (PANEL_W + ox * ts - self.cam_x, oy * ts - self.cam_y))
            for o in c["objects"]:
                self.draw_object(surf, dict(o, x=ox + o["x"], y=oy + o["y"]))
        pygame.draw.rect(surf, GOLD, (PANEL_W + ox * ts - self.cam_x, oy * ts - self.cam_y,
                                      c["w"] * ts, c["h"] * ts), 2)

    def _draw_minimap(self, surf):
        if not self.minimap:
            self.mini_rect = pygame.Rect(0, 0, 0, 0)
            return
        self._mini_tick += 1
        if self.mini_surf is None or self._mini_tick % 15 == 0:
            self._mini_build()
        r = self.mini_surf.get_rect(bottomright=(WIN_W - 14, MAP_H - 14))
        self.mini_rect = r
        pygame.draw.rect(surf, (10, 12, 18), r.inflate(8, 8), border_radius=4)
        surf.blit(self.mini_surf, r)
        sc, ts = self.mini_scale, self.ts
        vr = pygame.Rect(int(r.x + self.cam_x / ts * sc), int(r.y + self.cam_y / ts * sc),
                         max(2, int(MAP_W / ts * sc)), max(2, int(MAP_H / ts * sc)))
        surf.set_clip(r)
        pygame.draw.rect(surf, (255, 255, 255), vr, 1)
        surf.set_clip(pygame.Rect(PANEL_W, 0, MAP_W, MAP_H))
        pygame.draw.rect(surf, GOLD, r.inflate(8, 8), 1, border_radius=4)

    def draw_map(self, surf):
        ts, d = self.ts, self.data
        w, h = d["w"], d["h"]
        surf.set_clip(pygame.Rect(PANEL_W, 0, MAP_W, MAP_H))
        surf.fill((22, 24, 32), (PANEL_W, 0, MAP_W, MAP_H))
        bg = SKY_COL[d["sky"]] if d["bg"] == "forest" else CAVE_COL
        surf.fill(bg, (PANEL_W - self.cam_x, -self.cam_y, w * ts, h * ts))
        x0, x1 = max(0, self.cam_x // ts), min(w, (self.cam_x + MAP_W) // ts + 1)
        y0, y1 = max(0, self.cam_y // ts), min(h, (self.cam_y + MAP_H) // ts + 1)
        tiles = self.tiles
        for y in range(y0, y1):
            row = tiles[y]
            for x in range(x0, x1):
                ch = row[x]
                if ch != ".":
                    above = tiles[y - 1][x] if y > 0 else None
                    draw_block(surf, ch, self._cell_rect(x, y), above in SOLID, x, y, above)
        if self.grid and ts >= 12:
            for x in range(x0, x1 + 1):
                px = PANEL_W + x * ts - self.cam_x
                pygame.draw.line(surf, (255, 255, 255) if x % 10 == 0 else (70, 90, 120),
                                 (px, 0), (px, MAP_H), 1)
            for y in range(y0, y1 + 1):
                py = y * ts - self.cam_y
                pygame.draw.line(surf, (255, 255, 255) if y % 10 == 0 else (70, 90, 120),
                                 (PANEL_W, py), (WIN_W, py), 1)
        for o in d["objects"]:
            self.draw_object(surf, o)
        pygame.draw.rect(surf, GOLD, (PANEL_W - self.cam_x, -self.cam_y, w * ts, h * ts), 2)
        self._draw_selection(surf)
        if self.issues:                                                      # rot markierte Problemstellen
            pulse = 150 + int(100 * abs(pygame.time.get_ticks() % 800 - 400) / 400)
            for x, y in self.issues:
                pygame.draw.rect(surf, (pulse, 50, 50), self._cell_rect(x, y).inflate(8, 8), 3)

        mx, my = pygame.mouse.get_pos()
        if mx >= PANEL_W and my < MAP_H and not self._over_minimap((mx, my)) and not self.mini_drag:
            cx, cy = self.cell_at((mx, my))
            tool = self.stroke["tool"] if self.stroke else None
            if self.pasting and self.clip:
                self._draw_paste_ghost(surf, cx, cy)
            elif tool == "rect":
                a = self.stroke["start"]
                ax, bx = sorted((a[0], cx))
                ay, by = sorted((a[1], cy))
                pygame.draw.rect(surf, GOLD, (PANEL_W + ax * ts - self.cam_x, ay * ts - self.cam_y,
                                              (bx - ax + 1) * ts, (by - ay + 1) * ts), 2)
            elif tool == "line":
                cells = {c for p in self.line_cells(*self.stroke["start"], cx, cy) for c in self.footprint(*p)}
                self._ghost_cells(surf, sorted(cells))
            elif tool == "ellipse":
                shift = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
                self._ghost_cells(surf, self.ellipse_cells(self.stroke["start"], (cx, cy), shift))
            elif tool != "select" and self.in_bounds(cx, cy):
                if self.sel[0] == "object":
                    self.draw_object(surf, {"type": self.sel[1], "x": cx, "y": cy, "to": self.exit_to})
                    pygame.draw.rect(surf, (255, 255, 255), self._cell_rect(cx, cy), 2)
                else:
                    cells = (self.footprint(cx, cy, max(self.brush, 3) if self.tool == "scatter" else None)
                             if self.tool in ("brush", "scatter") else [(cx, cy)])
                    self._ghost_cells(surf, cells)
                    xs, ys = [c[0] for c in cells], [c[1] for c in cells]
                    tl = self._cell_rect(min(xs), min(ys))
                    pygame.draw.rect(surf, (255, 255, 255), (tl.x, tl.y, (max(xs) - min(xs) + 1) * ts,
                                                              (max(ys) - min(ys) + 1) * ts), 2)
            elif self.in_bounds(cx, cy):
                pygame.draw.rect(surf, (255, 255, 255), self._cell_rect(cx, cy), 2)
        self._draw_minimap(surf)
        surf.set_clip(None)

    def draw_panel(self, surf):
        pygame.draw.rect(surf, BG_PANEL, (0, 0, PANEL_W, WIN_H))
        surf.set_clip(pygame.Rect(0, 0, PANEL_W, MAP_H))
        for text, (lx, ly), col in self.labels:
            surf.blit(self.font.render(text, True, col), (lx, ly - self.scroll))
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            r = b["rect"].move(0, -self.scroll)
            if r.bottom < 0 or r.top > MAP_H:
                continue
            sel = self._is_selected(b)
            hot = r.collidepoint(mouse) and mouse[1] < MAP_H
            if b["kind"] == "fold":                                           # faltbare Überschrift
                col = b.get("col", GOLD)
                surf.blit(self.font.render(b["label"], True, TEXT if hot else col), (r.x, r.y + 2))
                continue
            pygame.draw.rect(surf, BTN_HOT if (sel or hot) else BTN, r, border_radius=5)
            pygame.draw.rect(surf, GOLD if sel else DIM, r, 2 if sel else 1, border_radius=5)
            label, tx = self._button_label(b), r.centerx
            if b["kind"] == "recent":                                         # nur ein Muster, kein Text
                if b["value"] < len(self.recent):
                    sw = pygame.Rect(r.centerx - 9, r.y + 3, 18, 18)
                    pygame.draw.rect(surf, (74, 98, 130), sw)
                    draw_block(surf, self.recent[b["value"]], sw, False)
                continue
            if b["kind"] == "block":
                sw = pygame.Rect(r.x + 4, r.y + 4, 16, 16)
                if b["value"] == ".":
                    pygame.draw.rect(surf, (60, 64, 80), sw)
                    pygame.draw.line(surf, (220, 90, 90), sw.topleft, sw.bottomright, 2)
                    pygame.draw.line(surf, (220, 90, 90), sw.topright, sw.bottomleft, 2)
                else:
                    pygame.draw.rect(surf, (74, 98, 130), sw)
                    draw_block(surf, b["value"], sw, False)
                tx = r.x + 24 + (r.width - 24) // 2
            elif b["kind"] == "object":
                pygame.draw.rect(surf, OBJ_COL[b["value"]], (r.x + 4, r.y + 4, 16, 16), border_radius=3)
                tx = r.x + 24 + (r.width - 24) // 2
            img = self.bfont.render(label, True, GOLD if sel else TEXT)
            surf.blit(img, img.get_rect(center=(tx, r.centery)))
        surf.set_clip(None)
        if self._max_scroll() > 0:                                           # Scrollbalken
            frac = (MAP_H) / self.content_h
            bar_h = max(30, int(MAP_H * frac))
            bar_y = int((MAP_H - bar_h) * self.scroll / self._max_scroll())
            pygame.draw.rect(surf, (90, 96, 120), (PANEL_W - 5, bar_y, 4, bar_h), border_radius=2)

    # ------------------------------------------------------------ Block-Palette (Tab)
    @staticmethod
    def _fit(text, font, maxw):
        if font.size(text)[0] <= maxw:
            return text
        while text and font.size(text + "..")[0] > maxw:
            text = text[:-1]
        return text + ".."

    def _palette_layout(self):
        """Rechtecke der Palette: (Gesamtrahmen, [(Rechteck, Zeichen)], [(Gruppenname, Position)])."""
        pad = 14
        width = pad * 2 + PAL_COLS * PAL_CW + (PAL_COLS - 1) * PAL_GAP
        y = pad + 26
        cells, heads = [], []
        for gname, chars in self._groups() + [("Radierer", ["."])]:
            heads.append((gname, (pad, y)))
            y += 22
            for i, ch in enumerate(chars):
                cells.append((pygame.Rect(pad + (i % PAL_COLS) * (PAL_CW + PAL_GAP),
                                          y + (i // PAL_COLS) * (PAL_CH + PAL_GAP), PAL_CW, PAL_CH), ch))
            y += -(-len(chars) // PAL_COLS) * (PAL_CH + PAL_GAP) + 4
        box = pygame.Rect(0, 0, width, y + 24 + pad)
        box.center = (PANEL_W + MAP_W // 2, MAP_H // 2)
        box.top = max(8, box.top)
        return (box, [(r.move(box.topleft), ch) for r, ch in cells],
                [(t, (p[0] + box.x, p[1] + box.y)) for t, p in heads])

    def draw_palette(self, surf):
        if not self.palette:
            return
        box, cells, heads = self._palette_layout()
        dim = pygame.Surface((MAP_W, MAP_H), pygame.SRCALPHA)
        dim.fill((8, 10, 16, 170))
        surf.blit(dim, (PANEL_W, 0))
        pygame.draw.rect(surf, BG_PANEL, box, border_radius=8)
        pygame.draw.rect(surf, GOLD, box, 2, border_radius=8)
        surf.blit(self.font.render("Block wählen   (Klick wählt, Tab oder Esc schließt)", True, GOLD),
                  (box.x + 14, box.y + 12))
        for text, pos in heads:
            surf.blit(self.font.render(text, True, DIM), pos)
        mouse, hover = pygame.mouse.get_pos(), None
        for r, ch in cells:
            hot = r.collidepoint(mouse)
            sel = self.sel == ("block", ch)
            pygame.draw.rect(surf, BTN_HOT if (hot or sel) else BTN, r, border_radius=5)
            pygame.draw.rect(surf, GOLD if sel else DIM, r, 2 if sel else 1, border_radius=5)
            sw = pygame.Rect(r.x + 5, r.y + 5, 26, 26)
            if ch == ".":
                pygame.draw.rect(surf, (60, 64, 80), sw)
                pygame.draw.line(surf, (220, 90, 90), sw.topleft, sw.bottomright, 2)
                pygame.draw.line(surf, (220, 90, 90), sw.topright, sw.bottomleft, 2)
            else:
                pygame.draw.rect(surf, (74, 98, 130), sw)
                draw_block(surf, ch, sw, False)
            name = "Radierer" if ch == "." else BLOCK_NAMES[ch]
            txt = self.small.render(self._fit(name, self.small, r.w - 42), True, GOLD if sel else TEXT)
            surf.blit(txt, txt.get_rect(midleft=(r.x + 37, r.centery)))
            if hot:
                hover = ch
        if hover in BLOCK_INFO:
            img = self.small.render(self._fit(BLOCK_INFO[hover], self.small, box.w - 28), True, (160, 168, 200))
            surf.blit(img, (box.x + 14, box.bottom - 14 - img.get_height()))

    def draw_status(self, surf):
        pygame.draw.rect(surf, (22, 24, 32), (0, WIN_H - STATUS_H, WIN_W, STATUS_H))
        if self.typing is not None:
            img = self.font.render(f"Titel: {self.typing}|    (Enter = übernehmen, Esc = abbrechen)", True, GOLD)
            surf.blit(img, (10, WIN_H - STATUS_H + 5))
            return
        mx, my = pygame.mouse.get_pos()
        cell = ""
        if mx >= PANEL_W and my < MAP_H:
            cx, cy = self.cell_at((mx, my))
            if self.in_bounds(cx, cy):
                under = self.tiles[cy][cx]
                cell = f"Kachel {cx}, {cy}" + (f" ({BLOCK_NAMES[under]})" if under in BLOCK_NAMES else "") + "   "
            else:
                cell = "Außerhalb: Malen erweitert das Level   "
        sel = dict(OBJECTS).get(self.sel[1], "") if self.sel[0] == "object" else \
            ("Radierer" if self.sel[1] == "." else BLOCK_NAMES[self.sel[1]])
        tool = "" if self.sel[0] == "object" else f"   {TOOL_NAMES[self.tool]}" + (f" {self.brush}" if self.brush > 1 else "")
        info = (f"{AREA_NAMES[self.area]}   {cell}{self.data['w']} x {self.data['h']}   Zoom {self.ts}px{tool}   Auswahl: {sel}"
                f"{'   *ungespeichert*' if self.dirty else ''}"
                f"{'' if any(o['type'] == 'player' for o in self.data['objects']) else '   (kein Spielerstart!)'}")
        info_img = self.small.render(info, True, DIM)
        surf.blit(info_img, (10, WIN_H - STATUS_H + 6))
        if self.msg_frames > 0:
            img = self.small.render(self.msg, True, GOLD)
        elif self.sel[0] == "object" and self.sel[1] in OBJECT_INFO:
            img = self.small.render(OBJECT_INFO[self.sel[1]], True, (160, 168, 200))
        elif self.sel[0] == "block" and self.sel[1] in BLOCK_INFO:
            img = self.small.render(BLOCK_INFO[self.sel[1]], True, (160, 168, 200))
        elif self.sel[0] == "block" and self.tool in TOOL_HINT:
            img = self.small.render(TOOL_HINT[self.tool], True, (160, 168, 200))
        else:
            img = self.small.render("Rechtsklick: löschen   Rad: Zoom   Mitte/Leertaste: verschieben   F5/F6: testen",
                                    True, (90, 94, 110))
        if info_img.get_width() + img.get_width() + 40 < WIN_W or self.msg_frames > 0:
            surf.blit(img, img.get_rect(midright=(WIN_W - 12, WIN_H - STATUS_H // 2)))

    def run(self):
        while True:
            for e in pygame.event.get():
                self.handle(e)
            if self.typing is None:
                keys = pygame.key.get_pressed()
                speed = 36 if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 12
                self.cam_x += (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * speed
                self.cam_y += (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * speed
                self.clamp_cam()
            if self.msg_frames > 0:
                self.msg_frames -= 1
            self.draw_map(self.screen)
            self.draw_panel(self.screen)
            self.draw_status(self.screen)
            self.draw_palette(self.screen)
            cap = f"Level-Editor - {AREA_NAMES[self.area]}" + (" *" if self.dirty else "")
            if cap != self._caption:
                self._caption = cap
                pygame.display.set_caption(cap)
            pygame.display.flip()
            self.clock.tick(60)