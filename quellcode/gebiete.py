"""
Gebiete: Höhle, Wald (eingebaute Originale) und datengetriebenes Gebiet (CustomLevel)

Zusammengelegt aus: cave.py, forest.py, custom.py
"""

import math
import random
import sys
import traceback

import pygame

from .blocks import EDGE_DARK, EDGE_HL, TILE_GENERATORS, chain_tile, cobweb_tile, grate_tile
from .level import PARALLAX, _merge_tiles, find_backgrounds
from .leveldaten import HAZARDS, SOLID, TH, TW, load_level


# ==================================================================================================
# ehemals cave.py
# ==================================================================================================
# Eingebautes Höhlen-Level (kein Tiled nötig). Alle Grafiken werden beim Start im Code erzeugt.
#
# LEVEL-AUFBAU (von links nach rechts), 16x16-Pixel-Kacheln, Welt 150 x 28 Kacheln
#     1. Eingangshöhle        sicherer Start mit Lagerfeuer
#     2. Niedriger Tunnel     nur 2 Kacheln hoch: ducken, rollen oder rutschen
#     3. Kampfhalle           der erste Gegner
#     4. Grube + Plattformen  springen / Dash; am Boden der Grube lauern Dornen
#     5. Vorraum + Aufstieg   Gegner bewachen den Schacht; Plattformen wechseln links/rechts nach oben
#     6. Hoher Gang           oben, mit Lagerfeuer, herabfallende Stalaktiten, danach der Sprung in die Tiefe
#     7. Arena                Wächter + Werwolf als Endgegner, Lagerfeuer
# Fallen: Dornen (spikes) und Stalaktiten, die herabstürzen, wenn man darunter durchläuft (traps).
#     8. Ausgang              ein kurzer Gang am rechten Ende führt hinaus in den Wald (cave.exit_to = "forest")
#
# DEN GRUNDRISS ÄNDERN: build_layout() weiter unten. air(x0, y0, x1, y1) gräbt Luft aus dem Fels,
# rock(...) setzt Fels. Fackeln, Feuer, Kristalle und Gegner stehen als Listen direkt darunter.
# Maße deines Charakters: stehend ca. 2,4 Kacheln hoch, geduckt 1,5 -> 2 Kacheln hohe Tunnel
# lassen sich nur geduckt passieren. Gegner brauchen mind. 4 Kacheln Höhe.

# ----------------------------------------------------------------- Einstellungen
CAVE_W, CAVE_H = 156, 28

LIGHTING = True            # Dunkelheit mit Lichtkegeln. Bei Problemen oder zu dunkel: False
DARKNESS = 175             # 0 (hell) bis 255 (stockdunkel)
PLAYER_LIGHT = 150         # Radius des Lichts um den Spieler (Pixel)
USE_BACKGROUNDS = True     # deine backround1-4-Bilder verwenden, wenn vorhanden

SPIKE_DAMAGE = 18          # Schaden durch Dornen
TRAP_DAMAGE = 25           # Schaden durch einen herabfallenden Stalaktiten
TRAP_SHAKE = 24            # Frames, die der Stalaktit wackelt, bevor er fällt
TRAP_LEN = 18              # Länge des Stalaktiten in Pixeln

# Farben
ROCK = {1: [(60, 58, 78), (55, 54, 72), (64, 62, 82)],        # Fels direkt an der Luft (heller)
        2: [(45, 44, 60), (42, 41, 57)],
        3: [(33, 33, 47), (30, 30, 43)]}                       # tiefer Fels (dunkel)
EDGE_LIGHT, EDGE_MID, CAVE_EDGE_DARK = (104, 101, 128), (78, 76, 100), (20, 20, 30)
MOSS, MOSS_DARK = (62, 98, 68), (42, 72, 50)
STAL, STAL_EDGE = (54, 53, 70), (86, 84, 108)
CRYSTALS = {"blue": ((90, 150, 255), (170, 210, 255)),
            "violet": ((165, 105, 255), (215, 180, 255)),
            "teal": ((70, 225, 195), (170, 250, 235))}


# ----------------------------------------------------------------- Grundriss
def cave_build_layout():
    """Erzeugt das Raster und alle Marker. Reine Datenberechnung (ohne Grafik)."""
    rnd = random.Random(7)
    g = [[True] * CAVE_W for _ in range(CAVE_H)]                 # True = Fels

    def air(x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = False

    def rock(x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = True

    def jag(x0, x1, base, max_up):
        """Unregelmäßige Decke: gräbt oberhalb von 'base' zusätzlich Luft aus."""
        x = x0
        while x <= x1:
            w, up = rnd.randint(2, 5), rnd.randint(0, max_up)
            if up:
                air(x, base - up, min(x + w - 1, x1), base - 1)
            x += w

    # 1 Eingangshöhle
    air(3, 12, 30, 21); jag(3, 30, 12, 3)
    rock(20, 21, 21, 21)                               # kleiner Felsbrocken zum Überspringen
    # 2 Tunnel (nur zwei Kacheln hoch)
    air(31, 20, 46, 21)
    # 3 Kampfhalle
    air(47, 14, 75, 21); jag(47, 75, 14, 3)
    # 4 Grube mit Plattformen und Dornen am Boden (Halle geht weiter)
    air(76, 14, 108, 21); jag(76, 103, 14, 2)
    air(77, 22, 95, 25)
    rock(79, 19, 80, 19); rock(84, 18, 86, 18); rock(90, 19, 91, 19)
    # 5 Aufstieg: Plattformen wechseln links/rechts, jede 3 Kacheln höher (ohne Klettern, nur springen)
    air(105, 4, 108, 21)
    rock(105, 19, 106, 19); rock(107, 16, 108, 16); rock(105, 13, 106, 13); rock(107, 10, 108, 10)
    # 6 hoher Gang und Sprung in die Tiefe
    air(109, 5, 126, 8)
    air(127, 5, 133, 21)
    # 7 Arena
    air(112, 12, 148, 21); jag(112, 126, 12, 2); jag(134, 148, 12, 2)
    # 8 Ausgang: Gang durch die rechte Felswand bis zum Weltrand
    air(149, 19, CAVE_W - 1, 21)

    def solid(x, y):
        return not (0 <= x < CAVE_W and 0 <= y < CAVE_H) or g[y][x]

    def find_floor(x, y0):
        y = y0
        while solid(x, y) and y < CAVE_H - 1:
            y += 1
        while not solid(x, y + 1):
            y += 1
        return y

    def find_ceiling(x, y0):
        y = y0
        while solid(x, y) and y < CAVE_H - 1:
            y += 1
        while not solid(x, y - 1):
            y -= 1
        return y

    return {
        "grid": g,
        "player": (8, find_floor(8, 12)),
        # Gegner 1: Kampfhalle + Grube. Gegner 2 (stärker): Wächter vor dem Schacht + Arena
        "enemies": [(56, find_floor(56, 12)), (66, find_floor(66, 12)), (88, find_floor(88, 22))],
        "enemies2": [(101, find_floor(101, 12)), (136, find_floor(136, 12))],
        # Werwolf als Endgegner der Arena
        "werewolves": [(146, find_floor(146, 12))],
        # Dornen: (x von, x bis, Zeile der Luftkachel direkt über dem Boden)
        "spikes": [(77, 85, 25), (91, 95, 25)],
        # Stalaktiten-Fallen: (x, Zeile der obersten Luftkachel unter der Decke)
        "traps": [(57, find_ceiling(57, 21)), (66, find_ceiling(66, 21)), (98, find_ceiling(98, 21)),
                  (115, find_ceiling(115, 8)), (121, find_ceiling(121, 8)),
                  (139, find_ceiling(139, 21)), (144, find_ceiling(144, 21))],
        # Fackeln an Wänden: (x, Zeile) der Luftkachel neben der Wand
        "torches": [(3, 15), (30, 15), (47, 16), (105, 10), (108, 14), (112, 16), (148, 16)],
        # Lagerfeuer (Rastplatz): auf dem Boden
        "fires": [(13, find_floor(13, 12)), (75, find_floor(75, 12)), (118, find_floor(118, 5)), (117, find_floor(117, 12))],
        "crystals": [(36, find_floor(36, 12), "floor", "blue"), (62, find_floor(62, 12), "floor", "teal"),
                     (88, find_floor(88, 22), "floor", "violet"), (100, find_floor(100, 12), "floor", "blue"),
                     (121, find_floor(121, 5), "floor", "violet"), (140, find_floor(140, 12), "floor", "teal"),
                     (41, find_ceiling(41, 21), "ceil", "violet"), (69, find_ceiling(69, 14), "ceil", "blue"),
                     (24, find_ceiling(24, 12), "ceil", "teal"), (122, find_ceiling(122, 6), "ceil", "blue"),
                     (94, find_ceiling(94, 14), "ceil", "violet")],
        "mushrooms": [(15, find_floor(15, 12)), (26, find_floor(26, 12)), (52, find_floor(52, 12)),
                      (99, find_floor(99, 12)), (124, find_floor(124, 5)), (138, find_floor(138, 12))],
    }


def _shade(c, d):
    return tuple(max(0, min(255, v + d)) for v in c)


# ----------------------------------------------------------------- Level
class CaveLevel:
    """Gleiche Schnittstelle wie level.Level (Tiled), damit main.py nichts unterscheiden muss."""

    def __init__(self, view_w, view_h, backgrounds):
        self.view_w, self.view_h = view_w, view_h
        self.tw, self.th = TW, TH
        self.world_w, self.world_h = CAVE_W * TW, CAVE_H * TH

        layout = cave_build_layout()
        self.grid = layout["grid"]
        self.layout = layout
        mask = [[1 if cell else 0 for cell in row] for row in self.grid]
        self.solids = _merge_tiles(mask, TW, TH)
        self.solids.append(pygame.Rect(-32, -2000, 32, self.world_h + 4000))          # Sicherheitswände
        self.solids.append(pygame.Rect(self.world_w, -2000, 32, self.world_h + 4000))

        px, py = layout["player"]
        self.name, self.title = "cave", "Die Höhle"
        self.exit_to = "forest"                                              # Ziel des Ausgangs
        self.exit_rect = pygame.Rect(self.world_w - 24, 19 * TH, 24, 3 * TH)   # Auslöser ganz am Weltrand
        self.werewolf_spawns = [(x * TW + TW // 2, (y + 1) * TH) for x, y in layout["werewolves"]]
        self.player_spawn = (px * TW + TW // 2, (py + 1) * TH)
        self.enemy_spawns = [(x * TW + TW // 2, (y + 1) * TH) for x, y in layout["enemies"]]
        self.enemy2_spawns = [(x * TW + TW // 2, (y + 1) * TH) for x, y in layout["enemies2"]]

        # Lichtquellen: (x, y, Radius, Farbe)
        self.lights = []
        self.torches = [(x * TW + TW // 2, y * TH + 4, x - 1 if self._solid(x - 1, y) else x + 1)
                        for x, y in layout["torches"]]
        for tx, ty, _ in self.torches:
            self.lights.append((tx, ty, 125, (255, 170, 80)))
        self.fires = [(x * TW + TW // 2, (y + 1) * TH - 6) for x, y in layout["fires"]]
        for fx, fy in self.fires:
            self.lights.append((fx, fy - 6, 150, (255, 150, 60)))
        for x, y, kind, color in layout["crystals"]:
            cx = x * TW + TW // 2
            cy = y * TH + (TH - 6 if kind == "floor" else 6)
            self.lights.append((cx, cy, 62, CRYSTALS[color][0]))
        self.lights.append((self.world_w - 20, 20 * TH, 170, (255, 245, 205)))   # Tageslicht am Ausgang
        for x, y in layout["mushrooms"]:
            self.lights.append((x * TW + TW // 2, y * TH + TH - 4, 34, (80, 220, 200)))

        self._glow_cache, self._tint_cache = {}, {}
        self._light_ok = LIGHTING
        self._dark = pygame.Surface((view_w, view_h), pygame.SRCALPHA)
        rnd = random.Random(3)
        self._dust = [(rnd.random() * view_w, rnd.random() * view_h, rnd.uniform(-0.004, 0.004),
                       rnd.uniform(-0.006, 0.002), rnd.random() * 6.28) for _ in range(40)]

        self.spikes = [pygame.Rect(x0 * TW + 2, row * TH + 6, (x1 - x0 + 1) * TW - 4, TH - 6)
                       for x0, x1, row in layout["spikes"]]
        self.traps = [{"x": x * TW + TW // 2, "y": y * TH, "state": "idle", "t": 0, "tip": 0.0, "vy": 0.0}
                      for x, y in layout["traps"]]
        self._drip_spots = []                                          # Tropfen von den Stalaktiten
        self._world = self._safe_render()
        self.backgrounds = self._load_backgrounds(backgrounds) if USE_BACKGROUNDS else []
        self._bg_base, self._bg_layers = (None, []) if self.backgrounds else self._make_procedural_bg()
        print(f"Höhlen-Level: {CAVE_W}x{CAVE_H} Kacheln = {self.world_w}x{self.world_h} px | "
              f"Gegner 1: {len(self.enemy_spawns)} | Gegner 2: {len(self.enemy2_spawns)} | Werwölfe: {len(self.werewolf_spawns)} | Hintergründe: {len(self.backgrounds) or 'eigene (prozedural)'}")

    # ---- Hilfen
    def _solid(self, x, y):
        return not (0 <= x < CAVE_W and 0 <= y < CAVE_H) or self.grid[y][x]

    def _depth(self, x, y):
        for r in (1, 2):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if not self._solid(x + dx, y + dy):
                        return r
        return 3

    def _air_below(self, x, y):
        n = 0
        while not self._solid(x, y + 1 + n) and n < 8:
            n += 1
        return n

    # ---- Welt rendern
    def _safe_render(self):
        try:
            return self._render_world()
        except Exception as err:                       # lieber einfache Optik als ein Absturz
            print(f"Höhlen-Optik konnte nicht erzeugt werden ({type(err).__name__}: {err}) -> einfache Darstellung")
            surf = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
            for y in range(CAVE_H):
                for x in range(CAVE_W):
                    if self.grid[y][x]:
                        pygame.draw.rect(surf, ROCK[2][0], (x * TW, y * TH, TW, TH))
            return surf

    def _tile_variant(self, base, rnd):
        s = pygame.Surface((TW, TH))
        s.fill(base)
        for _ in range(14):
            s.set_at((rnd.randrange(TW), rnd.randrange(TH)), _shade(base, rnd.randint(-14, 14)))
        for _ in range(2):
            x0, y0 = rnd.randrange(TW), rnd.randrange(TH)
            pygame.draw.line(s, _shade(base, -16), (x0, y0), (x0 + rnd.randint(-4, 4), y0 + rnd.randint(2, 5)))
        return s

    def _render_world(self):
        rnd = random.Random(11)
        surf = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        variants = {d: [self._tile_variant(c, rnd) for c in cols for _ in range(2)] for d, cols in ROCK.items()}

        for y in range(CAVE_H):
            for x in range(CAVE_W):
                if self.grid[y][x]:
                    surf.blit(rnd.choice(variants[self._depth(x, y)]), (x * TW, y * TH))
        for y in range(CAVE_H):
            for x in range(CAVE_W):
                if self.grid[y][x]:
                    self._edges(surf, x, y, rnd)
        self._decor(surf, rnd)
        x0 = (CAVE_W - 5) * TW                                              # Tageslicht im Ausgangsgang
        for i in range(5 * TW):
            a = int(255 * (i / (5 * TW)) ** 1.6)
            pygame.draw.line(surf, (236, 246, 255, a), (x0 + i, 19 * TH), (x0 + i, 22 * TH - 1))
        return surf

    def _edges(self, surf, x, y, rnd):
        X, Y = x * TW, y * TH
        if not self._solid(x, y - 1):                                  # Oberseite frei: Boden
            moss = rnd.random() < 0.4
            for px in range(TW):
                h = rnd.choice((1, 1, 2, 2, 3))
                pygame.draw.line(surf, EDGE_LIGHT if h < 3 else EDGE_MID, (X + px, Y), (X + px, Y + h - 1))
                if moss and rnd.random() < 0.7:
                    pygame.draw.line(surf, MOSS if h < 3 else MOSS_DARK, (X + px, Y), (X + px, Y + rnd.choice((1, 2))))
            if rnd.random() < 0.18:                                    # kleiner Stein auf dem Boden
                pygame.draw.ellipse(surf, EDGE_MID, (X + rnd.randint(1, 9), Y - 2, rnd.randint(3, 6), 3))
        if not self._solid(x, y + 1):                                  # Unterseite frei: Decke
            for px in range(TW):
                h = rnd.choice((1, 2, 2, 3))
                pygame.draw.line(surf, CAVE_EDGE_DARK, (X + px, Y + TH - h), (X + px, Y + TH - 1))
        if not self._solid(x - 1, y):
            pygame.draw.line(surf, EDGE_LIGHT, (X, Y), (X, Y + TH - 1))
        if not self._solid(x + 1, y):
            pygame.draw.line(surf, CAVE_EDGE_DARK, (X + TW - 1, Y), (X + TW - 1, Y + TH - 1))

    # ---- Dekoration
    def _decor(self, surf, rnd):
        for y in range(CAVE_H):
            for x in range(CAVE_W):
                if self._solid(x, y):
                    continue
                X, Y = x * TW, y * TH
                if self._solid(x, y - 1) and self._air_below(x, y) >= 3 and rnd.random() < 0.32:
                    w, length = rnd.randint(6, 10), rnd.randint(6, 26)
                    px = X + rnd.randint(0, TW - w)
                    pts = [(px, Y), (px + w, Y), (px + w // 2 + rnd.randint(-1, 1), Y + length)]
                    pygame.draw.polygon(surf, STAL, pts)
                    pygame.draw.line(surf, STAL_EDGE, pts[0], pts[2])
                    if len(self._drip_spots) < 60:
                        self._drip_spots.append((px + w // 2, Y + length, Y + (self._air_below(x, y) + 1) * TH))
                elif self._solid(x, y + 1) and self._air_below(x, y - 5) >= 4 and rnd.random() < 0.10:
                    w, hh = rnd.randint(5, 9), rnd.randint(4, 11)
                    px = X + rnd.randint(0, TW - w)
                    pts = [(px, Y + TH), (px + w, Y + TH), (px + w // 2, Y + TH - hh)]
                    pygame.draw.polygon(surf, STAL, pts)
                    pygame.draw.line(surf, STAL_EDGE, pts[0], pts[2])
                elif x > 44 and self._solid(x, y + 1) and rnd.random() < 0.012:
                    self._bones(surf, X + rnd.randint(4, 11), Y + TH)

        for r in self.spikes:
            self._spikes(surf, r)
        for x, y, kind, color in self.layout["crystals"]:
            self._crystal(surf, x * TW + TW // 2, y * TH + (TH if kind == "floor" else 0), kind == "floor", color, rnd)
        for x, y in self.layout["mushrooms"]:
            self._mushroom(surf, x * TW + TW // 2, (y + 1) * TH, rnd)
        for tx, ty, wall_x in self.torches:                            # Fackelhalter
            side = -1 if wall_x < tx // TW else 1
            pygame.draw.rect(surf, (70, 50, 34), (tx - 1, ty + 4, 3, 9))
            pygame.draw.rect(surf, (40, 40, 52), (tx - 3, ty + 3, 7, 2))
            pygame.draw.line(surf, (50, 50, 62), (tx + side * 7, ty + 8), (tx, ty + 8), 2)
        for fx, fy in self.fires:                                      # Lagerfeuer: Steine + Holz
            for i in range(-2, 3):
                pygame.draw.circle(surf, (58, 56, 70), (fx + i * 4, fy + 5), 3)
            pygame.draw.line(surf, (92, 62, 38), (fx - 7, fy + 4), (fx + 5, fy - 1), 3)
            pygame.draw.line(surf, (110, 74, 44), (fx + 7, fy + 4), (fx - 5, fy - 1), 3)

    def _crystal(self, surf, cx, base, up, color, rnd):
        main, light = CRYSTALS[color]
        d = -1 if up else 1
        for ox, w, h in ((-5, 3, rnd.randint(7, 12)), (0, 4, rnd.randint(11, 18)), (5, 3, rnd.randint(6, 10))):
            x = cx + ox
            pts = [(x, base), (x - w, base + d * int(h * 0.45)), (x, base + d * h), (x + w, base + d * int(h * 0.45))]
            pygame.draw.polygon(surf, main, pts)
            pygame.draw.polygon(surf, light, [pts[0], pts[1], pts[2]])
            pygame.draw.polygon(surf, _shade(main, -45), [pts[0], pts[2], pts[3]])

    @staticmethod
    def _bones(surf, cx, base):
        col, dark = (190, 184, 168), (112, 106, 96)
        pygame.draw.line(surf, col, (cx - 6, base - 2), (cx + 2, base - 3), 2)
        pygame.draw.line(surf, col, (cx - 3, base - 1), (cx + 6, base - 2), 2)
        pygame.draw.circle(surf, col, (cx + 2, base - 6), 4)
        pygame.draw.rect(surf, dark, (cx, base - 7, 2, 2))
        pygame.draw.rect(surf, dark, (cx + 3, base - 7, 2, 2))

    @staticmethod
    def _spikes(surf, r):
        base = r.bottom
        pygame.draw.rect(surf, (36, 36, 48), (r.x - 2, base - 2, r.width + 4, 2))
        for x in range(r.x + 1, r.right - 3, 5):
            pygame.draw.polygon(surf, (120, 120, 146), [(x, base - 2), (x + 4, base - 2), (x + 2, r.top)])
            pygame.draw.line(surf, (214, 214, 232), (x + 2, r.top), (x + 1, base - 5))

    def _mushroom(self, surf, cx, base, rnd):
        for ox in (-4, 3):
            h = rnd.randint(4, 7)
            pygame.draw.rect(surf, (150, 170, 160), (cx + ox, base - h, 2, h))
            pygame.draw.ellipse(surf, (70, 200, 185), (cx + ox - 3, base - h - 3, 8, 5))
            pygame.draw.line(surf, (170, 250, 235), (cx + ox - 1, base - h - 2), (cx + ox + 2, base - h - 2))

    # ---- Fallen (main.py ruft update / hazard_rects / reset_traps auf)
    def hazard_rects(self):
        out = [(r, SPIKE_DAMAGE) for r in self.spikes]
        for tr in self.traps:
            if tr["state"] == "fall":
                out.append((pygame.Rect(tr["x"] - 4, int(tr["tip"]) - TRAP_LEN, 8, TRAP_LEN), TRAP_DAMAGE))
        return out

    def update(self, player):
        for tr in self.traps:
            st = tr["state"]
            if st == "idle":
                dx = abs(player.rect.centerx - tr["x"])
                dy = player.rect.top - tr["y"]
                if dx <= 26 and 0 < dy < 260 and player.state != "dead":
                    tr["state"], tr["t"] = "shake", 0
            elif st == "shake":
                tr["t"] += 1
                if tr["t"] >= TRAP_SHAKE:
                    tr["state"], tr["tip"], tr["vy"] = "fall", float(tr["y"] + TRAP_LEN), 1.0
            elif st == "fall":
                tr["vy"] = min(tr["vy"] + 0.5, 9.0)
                tr["tip"] += tr["vy"]
                body = pygame.Rect(tr["x"] - 4, int(tr["tip"]) - TRAP_LEN, 8, TRAP_LEN)
                if any(body.colliderect(s) for s in self.solids):
                    tr["state"] = "broken"

    def reset_traps(self):
        for tr in self.traps:
            tr["state"], tr["t"] = "idle", 0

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

    def _make_procedural_bg(self):
        rnd = random.Random(5)
        base = pygame.Surface((self.view_w, self.view_h))
        for y in range(0, self.view_h, 6):
            k = y / self.view_h
            pygame.draw.rect(base, (int(12 + 14 * k), int(12 + 12 * k), int(22 + 16 * k)), (0, y, self.view_w, 6))
        layers = []
        for factor, color, count in ((0.15, (22, 22, 34), 16), (0.4, (30, 30, 46), 14)):
            w = 960
            s = pygame.Surface((w, self.view_h), pygame.SRCALPHA)
            for _ in range(count):
                x, bw, ln = rnd.randint(0, w), rnd.randint(30, 70), rnd.randint(40, 130)
                pygame.draw.polygon(s, color, [(x, 0), (x + bw, 0), (x + bw // 2, ln)])
                x, bw, ln = rnd.randint(0, w), rnd.randint(30, 70), rnd.randint(30, 90)
                pygame.draw.polygon(s, color, [(x, self.view_h), (x + bw, self.view_h), (x + bw // 2, self.view_h - ln)])
            layers.append((s, factor))
        return base, layers

    # ---- Zeichnen
    def draw_background(self, surf, cam_x):
        if self.backgrounds:
            surf.fill((14, 14, 22))
            layers = self.backgrounds
        else:
            surf.blit(self._bg_base, (0, 0))
            layers = self._bg_layers
        for img, factor in layers:
            w = img.get_width()
            x = -(int(cam_x * factor) % w)
            while x < self.view_w:
                surf.blit(img, (x, 0))
                x += w

    def draw_layers(self, surf, cam_x, cam_y, front):
        if front:
            return
        surf.blit(self._world, (-cam_x, -cam_y))
        t = pygame.time.get_ticks()
        for i, (tx, ty, _) in enumerate(self.torches):
            self._flame(surf, tx - cam_x, ty + 4 - cam_y, 7, t, i)
        for i, (fx, fy) in enumerate(self.fires):
            self._flame(surf, fx - cam_x, fy - cam_y + 2, 13, t, i + 10)
        for tr in self.traps:                                          # wackelnde / fallende Stalaktiten
            if tr["state"] == "broken":
                continue
            jitter = (1 if (t // 50) % 2 else -1) if tr["state"] == "shake" else 0
            top = int(tr["tip"]) - TRAP_LEN if tr["state"] == "fall" else tr["y"]
            x, y = tr["x"] - cam_x + jitter, top - cam_y
            pts = [(x - 5, y), (x + 5, y), (x, y + TRAP_LEN)]
            pygame.draw.polygon(surf, (74, 72, 96), pts)
            pygame.draw.line(surf, (136, 134, 166), pts[0], pts[2])
        for i, (dx, dy, fy) in enumerate(self._drip_spots[:24]):      # Wassertropfen
            cyc = 1800 + (i * 211) % 1400
            k = ((t + i * 523) % cyc) / cyc
            if k < 0.55:
                continue
            f = (k - 0.55) / 0.45
            sx, sy = dx - cam_x, int(dy + f * f * (fy - dy)) - cam_y
            if 0 <= sx < self.view_w and 0 <= sy < self.view_h:
                surf.fill((150, 190, 230), (sx, sy, 1, 2))

    @staticmethod
    def _flame(surf, x, y, size, t, seed):
        h = size * (1.0 + 0.18 * math.sin(t * 0.013 + seed * 1.7))
        sway = size * 0.25 * math.sin(t * 0.021 + seed * 2.9)
        outer = [(x - size * 0.45, y), (x - size * 0.3, y - h * 0.55), (x + sway, y - h * 1.25),
                 (x + size * 0.3, y - h * 0.55), (x + size * 0.45, y)]
        inner = [(x - size * 0.22, y), (x - size * 0.12, y - h * 0.4), (x + sway * 0.6, y - h * 0.85),
                 (x + size * 0.12, y - h * 0.4), (x + size * 0.22, y)]
        pygame.draw.polygon(surf, (235, 110, 30), [(int(a), int(b)) for a, b in outer])
        pygame.draw.polygon(surf, (255, 215, 110), [(int(a), int(b)) for a, b in inner])

    # ---- Licht
    def _glow(self, r):
        s = self._glow_cache.get(r)
        if s is None:
            s = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
            for i in range(r, 0, -1):
                k = i / r
                pygame.draw.circle(s, (255, 255, 255, int(255 * (1 - k * k))), (r, r), i)
            self._glow_cache[r] = s
        return s

    def _tint(self, r, color):
        key = (r, color)
        s = self._tint_cache.get(key)
        if s is None:
            s = pygame.Surface((2 * r, 2 * r))
            s.fill((0, 0, 0))
            for i in range(r, 0, -1):
                f = (1 - i / r) ** 2 * 0.42
                pygame.draw.circle(s, (int(color[0] * f), int(color[1] * f), int(color[2] * f)), (r, r), i)
            self._tint_cache[key] = s
        return s

    def draw_light(self, surf, cam_x, cam_y, player_rect):
        """Dunkelheit mit Lichtkegeln um Spieler, Fackeln, Feuer und Kristalle + Staubpartikel."""
        if not self._light_ok:
            return
        try:
            t = pygame.time.get_ticks()
            dark = self._dark
            dark.fill((0, 0, 0, DARKNESS))
            px, py = player_rect.centerx - cam_x, player_rect.centery - cam_y
            dark.blit(self._glow(PLAYER_LIGHT), (px - PLAYER_LIGHT, py - PLAYER_LIGHT),
                      special_flags=pygame.BLEND_RGBA_SUB)
            visible = []
            for i, (lx, ly, lr, col) in enumerate(self.lights):
                sx, sy = lx - cam_x, ly - cam_y
                if -lr < sx < self.view_w + lr and -lr < sy < self.view_h + lr:
                    r = lr + (-4, 0, 5)[((t // 110) + i) % 3]
                    dark.blit(self._glow(r), (sx - r, sy - r), special_flags=pygame.BLEND_RGBA_SUB)
                    visible.append((sx, sy, r, col))
            surf.blit(dark, (0, 0))
            for sx, sy, r, col in visible:
                surf.blit(self._tint(r, col), (sx - r, sy - r), special_flags=pygame.BLEND_RGB_ADD)
            for bx, by, vx, vy, ph in self._dust:                     # schwebender Staub
                x = (bx + t * vx * 60 + math.sin(t * 0.0007 + ph) * 12) % self.view_w
                y = (by + t * vy * 60) % self.view_h
                surf.set_at((int(x), int(y)), (150, 150, 175))
        except Exception as err:
            self._light_ok = False
            print(f"Beleuchtung abgeschaltet ({type(err).__name__}: {err}). "
                  f"Du kannst LIGHTING = False in cave.py setzen und mir die Meldung schicken.")


# ==================================================================================================
# ehemals forest.py
# ==================================================================================================
# Eingebautes Wald-Level (grasbewachsene Waldlandschaft). Alle Grafiken entstehen beim Start im Code.
# Hierhin gelangst du durch den Ausgang der Höhle.
#
# AUFBAU (von links nach rechts), 16x16-Pixel-Kacheln, Welt 300 x 30 Kacheln
#     1. Höhlenausgang    du kommst aus dem Tunnel links, Lagerfeuer
#     2. Wiese            erster Werwolf, ein Baumstamm zum Überspringen
#     3. Bachbett         breite Grube mit zwei Baumstämmen als Plattformen
#     4. Terrassen        drei Stufen nach oben, ein Werwolf lauert auf der mittleren
#     5. Felsen           hohe Felswand mit Treppe aus Plattformen; oben ein Steg mit Lagerfeuer
#     6. Lichtung         zwei Werwölfe, Lagerfeuer
#     7. Waldrand         ebene Strecke
#     8. Hügelland        sanfte Erhebungen, ein Werwolf, Lagerfeuer
#     9. Dornenschlucht   breite Schlucht mit drei Baumstämmen, am Grund Dornenranken
#    10. Zweiter Fels     Treppe, oben Lagerfeuer, dahinter Abstieg über Plattformen
#    11. Dunkler Hain     wird zum Ende hin dämmrig, Glühwürmchen, drei Werwölfe, Lagerfeuer
#
# GEFAHREN: Dornenranken (THORNS) richten Schaden an, wenn du sie berührst. Springe darüber.
#
# DEN GRUNDRISS ÄNDERN: build_layout() unten. fill(x0, y0, x1, y1) setzt Erde, clear(...) macht Luft.

# ----------------------------------------------------------------- Einstellungen
FOREST_W, FOREST_H = 300, 30
BASE = 22                      # Zeile der Wiesenoberkante

SOIL_TOP, SOIL_DEEP = (132, 94, 60), (56, 41, 32)      # Erdfarbe oben -> tief unten
SOIL_LEVELS = 6
GRASS = [(88, 158, 64), (76, 142, 56), (98, 170, 72)]
GRASS_LIGHT = (140, 205, 98)
GRASS_DARK = (50, 106, 46)
GRASS_MID = (64, 128, 52)
LEAVES = [(214, 150, 54), (190, 110, 44), (226, 190, 80), (160, 84, 40)]
STONE = [(126, 124, 116), (106, 104, 98), (146, 144, 134)]
WATER = (70, 140, 190)
PITS = [(44, 54), (200, 214)]                          # Gruben (x-Bereich in Kacheln)
WATER_PITS = [(44, 54)]                                # nur hier gibt es Wasser (die zweite Schlucht hat Dornen)
THORN_DAMAGE = 15
# Dornenranken: (x0, x1, Zeile des Bodens darunter)
THORNS = [(36, 37, 22), (110, 111, 22), (133, 134, 22), (158, 159, 22), (172, 173, 22),
          (203, 211, 26), (274, 275, 22)]
WATER_TOP = 24                                         # Wasseroberfläche (Zeile)
LOGS = [(24, 21), (25, 21), (46, 19), (47, 19), (50, 18), (51, 18),
        (203, 19), (204, 19), (207, 18), (208, 18), (211, 19), (212, 19)]
ROOT = (52, 38, 27)
POLLEN = [(255, 246, 190), (230, 255, 200), (255, 230, 170)]


# ----------------------------------------------------------------- Grundriss
def forest_build_layout():
    g = [[False] * FOREST_W for _ in range(FOREST_H)]                # True = Erde/Fels

    def fill(x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = True

    def clear(x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = False

    def solid(x, y):
        return x < 0 or x >= FOREST_W or y >= FOREST_H or (y >= 0 and g[y][x])

    def find_floor(x, y0):
        y = y0
        while solid(x, y) and y < FOREST_H - 1:
            y += 1
        while not solid(x, y + 1):
            y += 1
        return y

    fill(0, BASE, FOREST_W - 1, FOREST_H - 1)                        # Boden
    fill(FOREST_W - 1, 0, FOREST_W - 1, FOREST_H - 1)                       # rechter Rand
    # 1 Höhlenausgang (Felsmasse mit Tunnelmund)
    fill(0, 8, 5, BASE - 1); clear(0, 19, 5, 21)
    # 2 Wiese: Baumstamm als Hindernis
    fill(24, 21, 25, 21)
    # 3 Bachbett mit zwei Baumstämmen
    clear(44, BASE, 54, 25); fill(46, 19, 47, 19); fill(50, 18, 51, 18)
    # 4 Terrassen
    fill(56, 20, 63, 21); fill(64, 18, 71, 21); fill(72, 16, 79, 21)
    # 5 Felsen mit Treppe und Steg
    fill(96, 8, 99, 21); fill(100, 8, 109, 8)
    fill(83, 19, 84, 19); fill(86, 16, 87, 16); fill(89, 13, 90, 13); fill(92, 10, 93, 10)   # schräge Treppe (Stufen 3 Kacheln höher, Lücken 1-2 Kacheln: alles ersprungen, kein Klettern nötig)

    # 8 Hügelland
    fill(176, 21, 181, 21); fill(182, 20, 189, 21); fill(190, 21, 193, 21)
    # 9 Dornenschlucht: breit, drei Baumstämme (4 Kacheln tief wie das erste Bachbett), Dornen am Grund
    clear(200, BASE, 214, 25); fill(203, 19, 204, 19); fill(207, 18, 208, 18); fill(211, 19, 212, 19)
    # 10 Zweiter Fels: Treppe, Wand, Steg, Abstieg
    fill(230, 8, 233, 21); fill(234, 8, 243, 8)
    fill(217, 19, 218, 19); fill(220, 16, 221, 16); fill(223, 13, 224, 13); fill(226, 10, 227, 10)
    fill(246, 11, 247, 11); fill(249, 14, 250, 14); fill(252, 17, 253, 17)
    # 11 Dunkler Hain: kleiner Hügel am Ende
    fill(284, 20, 291, 21); fill(288, 19, 291, 19)

    trees = [9, 15, 20, 29, 35, 40, 57, 66, 74, 80, 98, 112, 123, 131, 137, 144, 150, 156, 163,
             169, 175, 183, 188, 196, 198, 236, 241, 257, 261, 268, 274, 280, 286, 294, 297]
    return {
        "grid": g,
        "player": (7, find_floor(7, 10)),
        "werewolves": [(32, find_floor(32, 10)), (68, find_floor(68, 8)),
                       (120, find_floor(120, 10)), (128, find_floor(128, 10)),
                       (186, find_floor(186, 10)), (262, find_floor(262, 10)),
                       (271, find_floor(271, 10)), (279, find_floor(279, 10))],
        "fires": [(10, find_floor(10, 10)), (104, find_floor(104, 2)), (116, find_floor(116, 10)),
                  (194, find_floor(194, 10)), (219, find_floor(219, 10)), (239, find_floor(239, 2)),
                  (266, find_floor(266, 10))],
        "enemies2": [(150, find_floor(150, 10)), (257, find_floor(257, 10))],
        "trees": [(x, find_floor(x, 0)) for x in trees if not any(a <= x <= b for a, b in PITS)],
    }


# ----------------------------------------------------------------- Level
class ForestLevel:
    """Gleiche Schnittstelle wie level.Level / cave.CaveLevel."""

    def __init__(self, view_w, view_h):
        self.view_w, self.view_h = view_w, view_h
        self.tw, self.th = TW, TH
        self.world_w, self.world_h = FOREST_W * TW, FOREST_H * TH
        self.name, self.title = "forest", "Der Wald"
        self.exit_to, self.exit_rect = None, None        # (hier endet dieser Abschnitt)

        layout = forest_build_layout()
        self.grid, self.layout = layout["grid"], layout
        mask = [[1 if c else 0 for c in row] for row in self.grid]
        self.solids = _merge_tiles(mask, TW, TH)
        self.solids.append(pygame.Rect(-32, -2000, 32, self.world_h + 4000))
        self.solids.append(pygame.Rect(self.world_w, -2000, 32, self.world_h + 4000))

        px, py = layout["player"]
        self.player_spawn = (px * TW + TW // 2, (py + 1) * TH)
        self.enemy_spawns = []
        self.enemy2_spawns = [(x * TW + TW // 2, (y + 1) * TH) for x, y in layout["enemies2"]]
        self.werewolf_spawns = [(x * TW + TW // 2, (y + 1) * TH) for x, y in layout["werewolves"]]
        self.fires = [(x * TW + TW // 2, (y + 1) * TH - 6) for x, y in layout["fires"]]

        self.thorns = [pygame.Rect(x0 * TW + 2, row * TH - 12, (x1 - x0 + 1) * TW - 4, 12) for x0, x1, row in THORNS]
        self._back, self._front = self._safe_render()
        self._sky, self._layers = self._make_background()
        rnd = random.Random(2)
        self._pollen = [(rnd.random() * view_w, rnd.random() * view_h, rnd.uniform(0.004, 0.012),
                         rnd.uniform(0.004, 0.010), rnd.random() * 6.28, rnd.choice(POLLEN)) for _ in range(45)]
        rnd2 = random.Random(5)
        self._leaves = [(rnd2.random() * view_w, rnd2.random() * view_h, rnd2.uniform(0.010, 0.022),
                         rnd2.uniform(0.012, 0.026), rnd2.random() * 6.28, rnd2.choice(LEAVES)) for _ in range(22)]
        self._birds = [(rnd2.random() * 2000, rnd2.uniform(20, 90), rnd2.uniform(0.012, 0.03), rnd2.random() * 6.28)
                       for _ in range(5)]
        self._tints = {}
        self._shade = pygame.Surface((view_w, view_h), pygame.SRCALPHA)
        rf = random.Random(9)
        self._fireflies = [(rf.randint(236 * TW, (FOREST_W - 4) * TW), rf.randint((BASE - 7) * TH, (BASE - 1) * TH),
                            rf.random() * 6.28, rf.uniform(0.7, 1.4)) for _ in range(34)]
        print(f"Wald-Level: {FOREST_W}x{FOREST_H} Kacheln = {self.world_w}x{self.world_h} px | Werwölfe: {len(self.werewolf_spawns)} "
              f"| Gegner 2: {len(self.enemy2_spawns)} | Dornen: {len(self.thorns)}")

    # ---- Gefahren (main.py ruft hazard_rects auf)
    def hazard_rects(self):
        return [(r, THORN_DAMAGE) for r in self.thorns]

    # ---- Hilfen
    def _solid(self, x, y):
        return x < 0 or x >= FOREST_W or y >= FOREST_H or (y >= 0 and self.grid[y][x])

    def _depth(self, x, y):
        for r in (1, 2):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if not self._solid(x + dx, y + dy):
                        return r
        return 3

    def _above(self, x, y):
        """Wie viele Erdkacheln liegen direkt über (x, y)?"""
        n = 0
        while n < 8 and self._solid(x, y - 1 - n):
            n += 1
        return n

    @staticmethod
    def _soil_color(level):
        t = level / (SOIL_LEVELS - 1)
        return tuple(int(a + (b - a) * t) for a, b in zip(SOIL_TOP, SOIL_DEEP))

    def _level(self, x, y):
        """Helligkeitsstufe der Erde: oben und an Rändern hell, tief im Inneren dunkel."""
        t = min(1.0, self._above(x, y) / 5)
        d = self._depth(x, y)
        if d == 1:
            t = min(t, 0.3)
        elif d == 2:
            t = min(t, 0.65)
        return round(t * (SOIL_LEVELS - 1))

    @staticmethod
    def _px(surf, x, y, color):
        if 0 <= x < surf.get_width() and 0 <= y < surf.get_height():
            surf.set_at((x, y), color)

    # ---- Welt rendern
    def _safe_render(self):
        try:
            return self._render()
        except Exception as err:
            print(f"Wald-Optik konnte nicht erzeugt werden ({type(err).__name__}: {err}) -> einfache Darstellung")
            back = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
            for y in range(FOREST_H):
                for x in range(FOREST_W):
                    if self.grid[y][x]:
                        pygame.draw.rect(back, self._soil_color(3), (x * TW, y * TH, TW, TH))
            return back, pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)

    def _tile_variant(self, base, rnd):
        s = pygame.Surface((TW, TH))
        s.fill(base)
        for _ in range(14):                                          # feines Rauschen
            c = tuple(max(0, min(255, v + rnd.randint(-12, 12))) for v in base)
            s.set_at((rnd.randrange(TW), rnd.randrange(TH)), c)
        for _ in range(2):                                           # winzige Kiesel
            x0, y0 = rnd.randrange(1, TW - 3), rnd.randrange(1, TH - 2)
            pygame.draw.rect(s, tuple(max(0, v - 16) for v in base), (x0, y0, rnd.randint(1, 3), rnd.randint(1, 2)))
            s.set_at((x0, y0), tuple(min(255, v + 14) for v in base))
        return s

    def _render(self):
        rnd = random.Random(21)
        back = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        front = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        variants = {lv: [self._tile_variant(self._soil_color(lv), rnd) for _ in range(5)]
                    for lv in range(SOIL_LEVELS)}
        mask = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)   # wo ist Erde? (für Steine usw.)
        cells = []

        for y in range(FOREST_H):
            for x in range(FOREST_W):
                if self.grid[y][x]:
                    lv = self._level(x, y)
                    cells.append((x, y, lv))
                    back.blit(rnd.choice(variants[lv]), (x * TW, y * TH))
                    mask.fill((255, 255, 255, 255), (x * TW, y * TH, TW, TH))
        self._soil_details(back, mask, cells, rnd)
        for y in range(FOREST_H):
            for x in range(FOREST_W):
                if self.grid[y][x]:
                    self._edges(back, x, y, rnd)
        self._cave_mouth(back, rnd)
        for x, y in self.layout["trees"]:
            self._tree(back, x * TW + TW // 2, (y + 1) * TH, rnd)
        self._decor(back, front, rnd)
        for fx, fy in self.fires:
            self._campfire(back, fx, fy)
        for x0, x1, row in THORNS:
            self._thorns(back, x0 * TW, (x1 - x0 + 1) * TW, row * TH, rnd)
        for a, b in WATER_PITS:
            self._water(front, a * TW, WATER_TOP * TH, (b - a + 1) * TW, (BASE + 4 - WATER_TOP) * TH, rnd)
        for sx in range(40, self.world_w, rnd.randint(190, 260)):    # Lichtstrahlen
            w = rnd.randint(26, 44)
            pygame.draw.polygon(front, (255, 246, 205, 20), [(sx, 0), (sx + w, 0), (sx + w + 120, BASE * TH), (sx + 120, BASE * TH)])
        return back, front

    def _soil_details(self, back, mask, cells, rnd):
        """Weiche Flecken, eingebettete Steine und Wurzelfasern, nur dort, wo Erde ist."""
        deco = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        for _ in range(len(cells) // 2):                             # helle/dunkle Flecken
            x, y, _lv = rnd.choice(cells)
            col = rnd.choice(((0, 0, 0, 22), (255, 226, 170, 14), (30, 18, 8, 28)))
            pygame.draw.ellipse(deco, col, (x * TW + rnd.randrange(TW) - 8, y * TH + rnd.randrange(TH) - 4,
                                            rnd.randint(10, 26), rnd.randint(6, 14)))
        deep = [c for c in cells if c[2] >= 1]
        for _ in range(len(deep) // 9):                              # Steine
            x, y, _lv = rnd.choice(deep)
            px, py = x * TW + rnd.randrange(2, TW - 4), y * TH + rnd.randrange(2, TH - 3)
            w, h = rnd.randint(5, 11), rnd.randint(4, 7)
            base = rnd.choice(STONE)
            pygame.draw.ellipse(deco, (40, 32, 26, 255), (px - 1, py, w + 2, h + 1))
            pygame.draw.ellipse(deco, base, (px, py, w, h))
            pygame.draw.ellipse(deco, tuple(min(255, v + 34) for v in base), (px + 1, py + 1, max(2, w // 2), max(1, h // 3)))
        for _ in range(len(deep) // 7):                              # Wurzelfasern
            x, y, _lv = rnd.choice(deep)
            px, py = x * TW + rnd.randrange(TW), y * TH + rnd.randrange(TH)
            for _k in range(rnd.randint(2, 3)):
                nx, ny = px + rnd.randint(-4, 4), py + rnd.randint(1, 4)
                pygame.draw.line(deco, (46, 32, 24, 190), (px, py), (nx, ny))
                px, py = nx, ny
        deco.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        back.blit(deco, (0, 0))

    @staticmethod
    def _band(wx):
        """Dicke des Grasstreifens an Pixelspalte wx: weich wechselnd, ohne Kanten an Kachelgrenzen."""
        v = 4.5 + 1.2 * math.sin(wx * 0.29) + 0.9 * math.sin(wx * 0.11 + 1.3)
        return max(3, min(7, int(round(v))))

    def _edges(self, surf, x, y, rnd):
        X, Y = x * TW, y * TH
        top_open = not self._solid(x, y - 1)
        left_open = not self._solid(x - 1, y)
        right_open = not self._solid(x + 1, y)

        if left_open:                                                # dunkle Kontur an den Seiten
            pygame.draw.line(surf, ROOT, (X, Y), (X, Y + TH - 1))
        if right_open:
            pygame.draw.line(surf, ROOT, (X + TW - 1, Y), (X + TW - 1, Y + TH - 1))

        if top_open:                                                 # Oberseite: Gras mit Lichtkante und Tropfsaum
            for px in range(TW):
                wx = X + px
                band = self._band(wx)
                col = GRASS[(wx // 3 + wx // 7) % 3]
                self._px(surf, wx, Y, GRASS_LIGHT)
                pygame.draw.line(surf, col, (wx, Y + 1), (wx, Y + band - 1))
                drip = band + rnd.choice((0, 1, 1, 2, 3))
                pygame.draw.line(surf, GRASS_DARK, (wx, Y + band), (wx, Y + drip))
                pygame.draw.line(surf, (74, 52, 36), (wx, Y + drip + 1), (wx, Y + drip + 2))
            for _ in range(rnd.randint(3, 6)):                       # einzelne Halme
                gx, h, lean = X + rnd.randrange(TW), rnd.randint(2, 6), rnd.randint(-1, 1)
                pygame.draw.line(surf, rnd.choice(GRASS), (gx, Y), (gx + lean, Y - h))
                self._px(surf, gx + lean, Y - h, GRASS_LIGHT)
            if left_open:                                            # Grasüberhang an der Ecke
                self._px(surf, X - 1, Y + 1, GRASS_LIGHT)
                pygame.draw.line(surf, GRASS_MID, (X - 1, Y + 2), (X - 1, Y + 5))
            if right_open:
                self._px(surf, X + TW, Y + 1, GRASS_LIGHT)
                pygame.draw.line(surf, GRASS_MID, (X + TW, Y + 2), (X + TW, Y + 5))

        if left_open or right_open:                                  # Seitenwand: Moos
            for py in range(0, TH, 2):
                if top_open or rnd.random() < 0.35:
                    col = rnd.choice((GRASS_DARK, GRASS_MID))
                    if left_open:
                        pygame.draw.line(surf, col, (X, Y + py), (X + rnd.randint(1, 2), Y + py))
                    if right_open:
                        pygame.draw.line(surf, col, (X + TW - 1 - rnd.randint(1, 2), Y + py), (X + TW - 1, Y + py))

        if not self._solid(x, y + 1):                                # Unterseite: Wurzeln
            for px in range(0, TW, 2):
                pygame.draw.line(surf, ROOT, (X + px, Y + TH - 1), (X + px, Y + TH - 1 - rnd.choice((0, 1, 2))))
            if rnd.random() < 0.35:
                rx = X + rnd.randint(3, 12)
                pygame.draw.line(surf, (74, 54, 36), (rx, Y + TH), (rx + rnd.randint(-1, 1), Y + TH + rnd.randint(4, 10)))

    def _thorns(self, surf, X, w, base, rnd):
        """Dornenranke: verschlungene Zweige mit hellen Spitzen."""
        pygame.draw.rect(surf, (58, 34, 50), (X + 2, base - 4, w - 4, 4))
        for px in range(X + 2, X + w - 2, 3):
            tip = (px + rnd.randint(-4, 4), base - rnd.randint(7, 13))
            pygame.draw.line(surf, (88, 48, 70), (px, base - 2), tip, 2)
            self._px(surf, tip[0], tip[1], (214, 190, 205))
            if rnd.random() < 0.5:
                mid = (px + rnd.randint(-5, 5), base - rnd.randint(3, 7))
                pygame.draw.line(surf, (70, 40, 60), (px, base - 2), mid)
                self._px(surf, mid[0], mid[1], (190, 120, 140))
        for _ in range(w // 12):                                     # ein paar rote Beeren
            self._px(surf, X + rnd.randrange(2, w - 2), base - rnd.randint(3, 6), (206, 52, 60))

    def _water(self, front, X, Y, w, h, rnd):
        """Flaches, durchscheinendes Wasser im Bachbett (Vordergrund)."""
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for k in range(h):                                           # nach unten etwas dunkler/dichter
            s.fill((*WATER, 84 + int(50 * k / h)), (0, k, w, 1))
        pygame.draw.line(s, (215, 240, 255, 190), (0, 0), (w, 0))
        pygame.draw.line(s, (150, 205, 240, 110), (0, 1), (w, 1))
        for _ in range(w // 10):                                     # Wellenstriche
            rx, ry = rnd.randrange(w - 10), rnd.randint(4, h - 4)
            pygame.draw.line(s, (220, 242, 255, 110), (rx, ry), (rx + rnd.randint(4, 9), ry))
        front.blit(s, (X, Y))

    # ---- Dekoration
    def _decor(self, back, front, rnd):
        fire_x = [fx for fx, _ in self.fires]
        for y in range(FOREST_H):
            for x in range(FOREST_W):
                if not (self.grid[y][x] and not self._solid(x, y - 1)):
                    continue
                X, Y = x * TW, y * TH
                if any(abs(X + 8 - fx) < 28 for fx in fire_x) or (x <= 6 and y >= 19) or any(a <= x <= b for a, b in PITS) or any(a - 1 <= x <= b + 1 for a, b, _ in THORNS):
                    continue
                r = rnd.random()
                if r < 0.07:
                    self._bush(back, X + rnd.randint(4, 12), Y + 2, rnd)
                elif r < 0.18:
                    self._flowers(back, X, Y, rnd)
                elif r < 0.22:
                    self._mushroom(back, X + rnd.randint(3, 12), Y + 1, rnd)
                elif r < 0.27:
                    pygame.draw.ellipse(back, (118, 116, 108), (X + rnd.randint(0, 8), Y - 3, rnd.randint(5, 9), 5))
                if rnd.random() < 0.4:                               # hohes Gras im Vordergrund
                    for _ in range(rnd.randint(2, 4)):
                        gx, tip = X + rnd.randrange(TW), rnd.randint(-2, 2)
                        top = Y - rnd.randint(5, 9)
                        pygame.draw.line(front, rnd.choice(((60, 124, 50), (46, 100, 42))), (gx, Y + 1), (gx + tip, top))
                        self._px(front, gx + tip, top, (120, 190, 86))
                if rnd.random() < 0.22:                              # Laub am Boden
                    for _ in range(rnd.randint(1, 3)):
                        pygame.draw.rect(front, rnd.choice(LEAVES), (X + rnd.randrange(TW - 1), Y + rnd.randint(0, 2), 2, 1))
        for x, y in LOGS:                                                           # Baumstämme als Plattformen
            self._log(back, x * TW, y * TH)

    def _log(self, surf, X, Y):
        pygame.draw.rect(surf, (104, 74, 48), (X, Y, TW, TH - 2), border_radius=3)
        pygame.draw.line(surf, (136, 100, 66), (X + 1, Y + 3), (X + TW - 2, Y + 3))
        pygame.draw.line(surf, (70, 48, 32), (X + 1, Y + TH - 4), (X + TW - 2, Y + TH - 4))

    def _tree(self, surf, cx, base, rnd):
        h, w = rnd.randint(64, 104), rnd.randint(8, 12)
        top = base - h
        pygame.draw.rect(surf, (88, 62, 42), (cx - w // 2, top, w, h))
        pygame.draw.rect(surf, (108, 78, 52), (cx - w // 2, top, max(2, w // 3), h))
        pygame.draw.rect(surf, (62, 42, 28), (cx + w // 2 - max(2, w // 4), top, max(2, w // 4), h))
        for _ in range(6):
            by = rnd.randint(top + 6, base - 6)
            pygame.draw.line(surf, (58, 40, 28), (cx - w // 2 + 1, by), (cx - w // 2 + rnd.randint(2, w - 2), by + 2))
        pygame.draw.polygon(surf, (88, 62, 42), [(cx - w, base), (cx - w // 2, base - 9), (cx - 1, base)])
        pygame.draw.polygon(surf, (88, 62, 42), [(cx + w, base), (cx + w // 2, base - 9), (cx + 1, base)])
        s = rnd.uniform(0.9, 1.25)
        spots = [(-18, 6), (18, 6), (0, -8), (-10, -18), (10, -18), (0, 10), (-24, -4), (24, -4)]
        for col, dy in (((38, 90, 46), 4), ((52, 114, 56), -2), ((74, 142, 68), -8)):
            for ox, oy in spots:
                pygame.draw.circle(surf, col, (cx + int(ox * s), top + int(oy * s) + dy), int(rnd.randint(17, 22) * s))

    def _bush(self, surf, cx, base, rnd):
        for col, dy in (((40, 96, 48), 0), ((60, 124, 58), -2)):
            for ox in (-6, 0, 6):
                pygame.draw.ellipse(surf, col, (cx + ox - 6, base - 10 + dy, 12, 10))

    def _flowers(self, surf, X, Y, rnd):
        for _ in range(rnd.randint(1, 3)):
            fx = X + rnd.randint(2, TW - 3)
            pygame.draw.line(surf, (60, 124, 50), (fx, Y + 1), (fx, Y - 4))
            pygame.draw.circle(surf, rnd.choice(((250, 240, 120), (255, 255, 255), (240, 130, 170), (150, 170, 255))),
                               (fx, Y - 5), 2)

    def _mushroom(self, surf, cx, base, rnd):
        pygame.draw.rect(surf, (232, 226, 210), (cx - 1, base - 5, 3, 5))
        pygame.draw.ellipse(surf, (200, 56, 50), (cx - 4, base - 9, 9, 6))
        pygame.draw.circle(surf, (255, 240, 230), (cx - 1, base - 7), 1)

    def _campfire(self, surf, fx, fy):
        for i in range(-2, 3):
            pygame.draw.circle(surf, (118, 116, 108), (fx + i * 4, fy + 5), 3)
        pygame.draw.line(surf, (92, 62, 38), (fx - 7, fy + 4), (fx + 5, fy - 1), 3)
        pygame.draw.line(surf, (110, 74, 44), (fx + 7, fy + 4), (fx - 5, fy - 1), 3)

    def _cave_mouth(self, surf, rnd):
        y0 = 19 * TH
        pygame.draw.rect(surf, (14, 12, 18), (0, y0, 6 * TW, 3 * TH))
        pygame.draw.rect(surf, (8, 7, 11), (0, y0, 3 * TW, 3 * TH))
        for i in range(8):                                           # Efeu am Eingang
            x = rnd.randint(2, 6 * TW - 4)
            pygame.draw.line(surf, GRASS_DARK, (x, y0 - 2), (x + rnd.randint(-2, 2), y0 + rnd.randint(6, 18)))

    # ---- Hintergrund
    def _make_background(self):
        rnd = random.Random(8)
        vw, vh = self.view_w, self.view_h
        sky = pygame.Surface((vw, vh))
        for y in range(0, vh, 4):
            k = y / vh
            pygame.draw.rect(sky, (int(92 + 110 * k), int(164 + 62 * k), int(228 + 12 * k)), (0, y, vw, 4))
        for r, a in ((70, 40), (46, 70), (26, 140)):                 # Sonne mit Schein
            s = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 244, 200, a), (r, r), r)
            sky.blit(s, (int(vw * 0.78) - r, 46 - r))
        pygame.draw.circle(sky, (255, 252, 230), (int(vw * 0.78), 46), 13)

        base_y, width = int(vh * 0.68), 960
        layers = []
        clouds = pygame.Surface((width, vh), pygame.SRCALPHA)
        for _ in range(7):
            cx, cy = rnd.randint(0, width), rnd.randint(20, int(vh * 0.35))
            for ox, oy, rw in ((-26, 4, 40), (0, -3, 52), (28, 4, 38), (0, 6, 70)):
                pygame.draw.ellipse(clouds, (255, 255, 255, 190), (cx + ox - rw // 2, cy + oy - 10, rw, 20))
        layers.append((clouds, 0.07, "cloud"))
        for factor, color, amp in ((0.15, (132, 166, 200), 1.0), (0.3, (98, 146, 124), 0.7)):   # Berge, Hügel
            s = pygame.Surface((width, vh), pygame.SRCALPHA)
            pts = [(0, vh)]
            for x in range(0, width + 1, 8):
                hh = (54 + 26 * math.sin(2 * math.pi * 2 * x / width + 1) + 16 * math.sin(2 * math.pi * 5 * x / width + 2)
                      + 7 * math.sin(2 * math.pi * 11 * x / width)) * amp
                pts.append((x, base_y - int(hh)))
            pts.append((width, vh))
            pygame.draw.polygon(s, color, pts)
            layers.append((s, factor, ""))
        for factor, color, size, count in ((0.5, (58, 104, 72), 1.0, 26), (0.75, (40, 84, 58), 1.5, 16)):   # Nadelwald
            s = pygame.Surface((width, vh), pygame.SRCALPHA)
            for _ in range(count):
                tx = rnd.randint(0, width)
                for off in (-width, 0, width):
                    x, ph = tx + off, int(rnd.randint(40, 70) * size)
                    for k in range(3):
                        wd = int((16 + k * 6) * size)
                        yy = base_y + 20 - ph + k * int(ph * 0.28)
                        pygame.draw.polygon(s, color, [(x - wd, yy + int(ph * 0.4)), (x + wd, yy + int(ph * 0.4)), (x, yy)])
                    pygame.draw.rect(s, color, (x - 2, base_y + 12, 4, vh))
            pygame.draw.rect(s, color, (0, base_y + 18, width, vh))
            layers.append((s, factor, ""))
        return sky, layers

    # ---- Zeichnen
    def draw_background(self, surf, cam_x):
        surf.blit(self._sky, (0, 0))
        t = pygame.time.get_ticks()
        for img, factor, kind in self._layers:
            w = img.get_width()
            shift = cam_x * factor + (t * 0.006 if kind == "cloud" else 0)
            x = -(int(shift) % w)
            while x < self.view_w:
                surf.blit(img, (x, 0))
                x += w
            if kind == "cloud":                                      # Vögel ziehen vor den Wolken vorbei
                for bx, by, sp, ph in self._birds:
                    x = int((bx + t * sp - cam_x * 0.1) % (self.view_w + 80)) - 40
                    y = int(by + math.sin(t * 0.002 + ph) * 6)
                    flap = 2 if int(t * 0.008 + ph) % 2 else -1
                    pygame.draw.lines(surf, (60, 70, 90), False, [(x - 4, y + flap), (x, y), (x + 4, y + flap)])

    def draw_layers(self, surf, cam_x, cam_y, front):
        if front:
            surf.blit(self._front, (-cam_x, -cam_y))
            return
        surf.blit(self._back, (-cam_x, -cam_y))
        t = pygame.time.get_ticks()
        for i, (fx, fy) in enumerate(self.fires):
            CaveLevel._flame(surf, fx - cam_x, fy - cam_y + 2, 13, t, i + 20)

    def _tint(self, r, color):
        key = (r, color)
        img = self._tints.get(key)
        if img is None:
            img = pygame.Surface((2 * r, 2 * r))
            img.fill((0, 0, 0))
            for i in range(r, 0, -1):
                f = (1 - i / r) ** 2 * 0.34
                pygame.draw.circle(img, (int(color[0] * f), int(color[1] * f), int(color[2] * f)), (r, r), i)
            self._tints[key] = img
        return img

    def draw_light(self, surf, cam_x, cam_y, player_rect):
        """Blütenstaub und Blätter; im Dunklen Hain (ab Kachel ~215) wird es dämmrig, Glühwürmchen erscheinen."""
        t = pygame.time.get_ticks()
        k = max(0.0, min(1.0, (cam_x - 215 * TW) / (60 * TW)))
        if k > 0:
            self._shade.fill((6, 14, 34, int(115 * k)))
            surf.blit(self._shade, (0, 0))
        for fx, fy in self.fires:                                    # warmer Schein um die Lagerfeuer
            sx, sy = fx - cam_x, fy - cam_y
            if -110 < sx < self.view_w + 110 and -110 < sy < self.view_h + 110:
                r = 86 + int(4 * math.sin(t * 0.012 + fx))
                surf.blit(self._tint(r, (255, 150, 60)), (sx - r, sy - 8 - r), special_flags=pygame.BLEND_RGB_ADD)
        if k > 0.12:
            a = (k - 0.12) / 0.88
            for wx, wy, ph, sp in self._fireflies:
                x = wx + math.sin(t * 0.0007 * sp + ph) * 16 - cam_x
                y = wy + math.sin(t * 0.0011 * sp + ph * 2) * 9 - cam_y
                if 8 <= x < self.view_w - 8 and 8 <= y < self.view_h - 8:
                    b = (math.sin(t * 0.003 * sp + ph * 3) + 1) / 2
                    if b * a > 0.25:
                        surf.blit(self._tint(7, (210, 240, 90)), (int(x) - 7, int(y) - 7),
                                  special_flags=pygame.BLEND_RGB_ADD)
                        surf.set_at((int(x), int(y)), (255, 250, 170))
        for bx, by, vx, vy, ph, col in self._pollen:
            x = (bx + t * vx * 60 + math.sin(t * 0.0009 + ph) * 18) % self.view_w
            y = (by + t * vy * 60) % self.view_h
            pygame.draw.rect(surf, col, (int(x), int(y), 2, 2))
        for bx, by, vx, vy, ph, col in self._leaves:                 # fallende Blätter
            x = (bx + t * vx * 60 + math.sin(t * 0.0013 + ph) * 26 - cam_x * 0.25) % self.view_w
            y = (by + t * vy * 60) % self.view_h
            pygame.draw.rect(surf, col, (int(x), int(y), 3, 2))


# ==================================================================================================
# ehemals custom.py
# ==================================================================================================
# Datengetriebenes Gebiet: Höhle, Wald und dein eigenes Level werden alle aus JSON-Dateien gebaut,
# die du mit editor.py bearbeitest (siehe leveldata.py).
#
#     CustomLevel(view_w, view_h, area="cave" | "forest" | "custom", came_from=None)
#
# Starten:  im Startmenü "Eigenes Level", oder  python main.py --area=forest  (cave | forest | custom),
#           oder mit F1 + F5 im Spiel durch die Gebiete schalten. Im Editor startet F5 das Spiel direkt
#           in der Zone, die du gerade bearbeitest, F6 an der Kachel unter der Maus (--spawn=x,y).
# Im Spiel lädt F6 das Gebiet neu, wenn du im Editor gespeichert hast.
#
# Die Optik von Erde, Gras, Bäumen, Dornen, Wasser und Lagerfeuern kommt aus forest.py, die von Höhlenfels,
# Kristallen, Felsspitzen, Pilzen und Beleuchtung aus cave.py (beides wird von dort ausgeliehen).
# Die Texturen aller weiteren Blöcke (Ziegel, Holz, Moos, Sand, Schnee, Lava, Eis, Burgstein ...) stehen in blocks.py,
# Ranken, Spinnennetze, Ketten und Gitter werden hier gezeichnet.

# Himmelsstimmung: mit dieser Farbe wird das ganze Bild multipliziert (None = unverändert)
SKY_TINT = {"day": None, "dusk": (255, 178, 140), "night": (86, 104, 168)}

# Diese Zeichenfunktionen werden aus dem Wald übernommen (gleiche Optik wie dort).
_FOREST = ("_depth", "_above", "_soil_color", "_level", "_px", "_tile_variant", "_soil_details",
           "_band", "_edges", "_thorns", "_water", "_tree", "_bush", "_flowers", "_mushroom",
           "_campfire", "_make_background", "_log")
# ... und diese aus der Höhle (neuer Name hier, alter Name dort), weil sie im Wald gleich heißen.
_CAVE = {"_cave_edges": "_edges", "_cave_mushroom": "_mushroom", "_crystal": "_crystal", "_bones": "_bones",
         "_spikes": "_spikes", "_flame": "_flame", "_glow": "_glow",
         "_make_procedural_bg": "_make_procedural_bg", "_load_backgrounds": "_load_backgrounds"}

def _requested_area():
    """Welche Zone wurde auf der Kommandozeile verlangt (--area=... oder --custom)?"""
    area = None
    for a in sys.argv[1:]:
        if a.startswith("--area="):
            area = a[len("--area="):]
        elif a == "--custom":
            area = "custom"
    return area


class CustomLevel:
    def __init__(self, view_w, view_h, area="custom", came_from=None):
        self.view_w, self.view_h = view_w, view_h
        data = load_level(area)
        self.area = area
        self.data_driven = True
        self.came_from = came_from
        self.w, self.h = data["w"], data["h"]
        self.tiles = data["tiles"]
        self.sky_mode, self.bg, self.dark = data["sky"], data["bg"], data["dark"]
        self.tw, self.th = TW, TH
        self.world_w, self.world_h = self.w * TW, self.h * TH
        self.name, self.title = area, data["title"]
        self.exit_to, self.exit_rect = None, None

        mask = [[1 if self.tiles[y][x] in SOLID else 0 for x in range(self.w)] for y in range(self.h)]
        self.solids = _merge_tiles(mask, TW, TH)
        self.solids += [pygame.Rect(-TW, -TH * 4, TW, self.world_h + TH * 40),            # unsichtbare Seitenwände
                        pygame.Rect(self.world_w, -TH * 4, TW, self.world_h + TH * 40)]

        objs = data["objects"]

        def foot(o):
            return o["x"] * TW + TW // 2, (o["y"] + 1) * TH

        def of(*types):
            return [o for o in objs if o["type"] in types]

        # ---- Start, Gegner, Lagerfeuer
        players = of("player")
        self.player_spawn = foot(players[0]) if players else self._default_spawn()
        self.enemy_spawns = [foot(o) for o in of("enemy")]
        self.enemy2_spawns = [foot(o) for o in of("enemy2")]
        self.werewolf_spawns = [foot(o) for o in of("werewolf")]
        self.boss_spawns = [foot(o) for o in of("boss")]
        self.fires = [(foot(o)[0], foot(o)[1] - 6) for o in of("fire")]
        self.trees = [(o["x"], o["y"]) for o in of("tree")]

        # ---- Ausgänge (Tür 2 Kacheln breit, 3 hoch). Ankunft von dort: Start an dem Ausgang, der zurückführt.
        self.exits = [(pygame.Rect(o["x"] * TW, (o["y"] - 2) * TH, 2 * TW, 3 * TH), o.get("to", "forest"))
                      for o in of("exit")]
        self._armed = True
        if came_from and came_from != area:
            for o in of("exit"):
                if o.get("to") == came_from:
                    self.player_spawn = ((o["x"] + 1) * TW, (o["y"] + 1) * TH)
                    self._armed = False                      # erst wieder scharf, wenn man die Tür verlassen hat
                    break
        want = _requested_area()
        if came_from is None and want == area:               # --spawn=x,y (Editor F6)
            for a in sys.argv[1:]:
                if a.startswith("--spawn="):
                    try:
                        sx, sy = a[len("--spawn="):].split(",")
                        self.player_spawn = (int(sx) * TW + TW // 2, (int(sy) + 1) * TH)
                    except ValueError:
                        pass

        # ---- Höhlen-Objekte
        self.torches = []
        for o in of("torch"):
            wall = o["x"] - 1 if self._solid(o["x"] - 1, o["y"]) else o["x"] + 1
            self.torches.append((o["x"] * TW + TW // 2, o["y"] * TH + 4, wall))
        self.crystals = []
        for o in of("crystal_blue", "crystal_violet", "crystal_teal"):
            floor = self._solid(o["x"], o["y"] + 1) or not self._solid(o["x"], o["y"] - 1)
            self.crystals.append((o["x"], o["y"], "floor" if floor else "ceil", o["type"][len("crystal_"):]))
        self.mushrooms = [(o["x"], o["y"]) for o in of("mushroom")]
        self.traps = [{"x": o["x"] * TW + TW // 2, "y": o["y"] * TH, "state": "idle", "t": 0, "tip": 0.0, "vy": 0.0}
                      for o in of("stalactite")]
        dusk = of("dusk")
        self.dusk_x = dusk[0]["x"] if dusk else None
        self._drip_spots = []

        # ---- Gefahren: Dornen, Felsspitzen, Lava, Säure
        self.hazards, self._lava_tops, self._acid_tops = [], [], []
        for y in range(self.h):
            for x in range(self.w):
                c = self.tiles[y][x]
                if c == "T":
                    self.hazards.append((pygame.Rect(x * TW + 2, y * TH + 5, TW - 4, TH - 5), HAZARDS[c]))
                elif c == "F":
                    self.hazards.append((pygame.Rect(x * TW + 2, y * TH + 6, TW - 4, TH - 6), HAZARDS[c]))
                elif c == "R":
                    self.hazards.append((pygame.Rect(x * TW + 1, y * TH + 4, TW - 2, TH - 4), HAZARDS[c]))
                    if y == 0 or self.tiles[y - 1][x] != "R":
                        self._lava_tops.append((x, y))
                elif c == "X":
                    self.hazards.append((pygame.Rect(x * TW + 1, y * TH + 4, TW - 2, TH - 4), HAZARDS[c]))
                    if y == 0 or self.tiles[y - 1][x] != "X":
                        self._acid_tops.append((x, y))
                elif c in HAZARDS:                          # Glut, Kaktus und künftige Gefahren
                    self.hazards.append((pygame.Rect(x * TW + 2, y * TH + 5, TW - 4, TH - 5), HAZARDS[c]))

        # ---- Lichtquellen (nur sichtbar, wenn dark > 0): (x, y, Radius, Farbe)
        self.lights = [(tx, ty, 125, (255, 170, 80)) for tx, ty, _ in self.torches]
        self.lights += [(fx, fy - 6, 150, (255, 150, 60)) for fx, fy in self.fires]
        for x, y, kind, color in self.crystals:
            self.lights.append((x * TW + TW // 2, y * TH + (TH - 6 if kind == "floor" else 6), 62, CRYSTALS[color][0]))
        if self.bg != "forest":
            self.lights += [(x * TW + TW // 2, y * TH + TH - 4, 34, (80, 220, 200)) for x, y in self.mushrooms]
        self.lights += [(x * TW + TW // 2, y * TH + 6, 46, (255, 110, 30)) for i, (x, y) in enumerate(self._lava_tops)]
        self.lights += [(x * TW + TW // 2, y * TH + 6, 40, (110, 255, 60)) for x, y in self._acid_tops]
        for rect, _to in self.exits:                                   # Tageslicht am Ausgang
            self.lights.append((rect.centerx, rect.centery, 170, (255, 245, 205)))

        # ---- Partikel und Caches
        self._tints, self._glow_cache = {}, {}
        self._light_ok = True
        self._dusk_surf = pygame.Surface((view_w, view_h), pygame.SRCALPHA)
        self._dark = pygame.Surface((view_w, view_h), pygame.SRCALPHA)
        rnd = random.Random(4)
        self._pollen = [(rnd.random() * view_w, rnd.random() * view_h, rnd.uniform(0.004, 0.012),
                         rnd.uniform(0.002, 0.006), rnd.random() * 6.28,
                         rnd.choice(POLLEN)) for _ in range(40)]
        rnd2 = random.Random(5)
        self._leaves = [(rnd2.random() * view_w, rnd2.random() * view_h, rnd2.uniform(0.010, 0.022),
                         rnd2.uniform(0.012, 0.026), rnd2.random() * 6.28, rnd2.choice(LEAVES)) for _ in range(22)]
        self._birds = [(rnd2.random() * 2000, rnd2.uniform(20, 90), rnd2.uniform(0.012, 0.03), rnd2.random() * 6.28)
                       for _ in range(5)]
        rnd3 = random.Random(3)
        self._dust = [(rnd3.random() * view_w, rnd3.random() * view_h, rnd3.uniform(-0.004, 0.004),
                       rnd3.uniform(-0.006, 0.002), rnd3.random() * 6.28) for _ in range(40)]
        self._fireflies = self._make_fireflies()

        self._sky = self._bg_base = None
        self._layers, self._bg_layers, self._bgimgs = [], [], []
        self._safe_background()
        self._back, self._front = self._safe_render()
        print(f"Gebiet '{area}': {self.w}x{self.h} Kacheln, {len(self.enemy_spawns)} Gegner 1, "
              f"{len(self.enemy2_spawns)} Gegner 2, {len(self.werewolf_spawns)} Werwölfe, "
              f"{len(self.fires)} Lagerfeuer, {len(self.exits)} Ausgänge")

    # ------------------------------------------------------------ Hilfen
    def _default_spawn(self):
        """Kein Spielerstart gesetzt: oberster fester Block in der Nähe des linken Rands."""
        for x in range(2, self.w):
            for y in range(self.h):
                if self.tiles[y][x] in SOLID:
                    return x * TW + TW // 2, y * TH
        return 3 * TW, 2 * TH

    def _solid(self, x, y):
        return x < 0 or x >= self.w or y >= self.h or (y >= 0 and self.tiles[y][x] in SOLID)

    def _air_below(self, x, y):
        n = 0
        while not self._solid(x, y + 1 + n) and n < 8:
            n += 1
        return n

    def _ground_row(self, x):
        for y in range(self.h):
            if self.tiles[y][x] in SOLID:
                return y
        return self.h - 1

    def _make_fireflies(self):
        out = []
        if self.dusk_x is None:
            return out
        x0, x1 = (self.dusk_x + 21) * TW, (self.w - 4) * TW
        if x1 <= x0:
            return out
        rf = random.Random(9)
        for _ in range(34):
            wx = rf.randint(x0, x1)
            gy = self._ground_row(min(self.w - 1, wx // TW))
            out.append((wx, gy * TH - rf.randint(TH, 7 * TH), rf.random() * 6.28, rf.uniform(0.7, 1.4)))
        return out

    # ------------------------------------------------------------ Gefahren, Fallen, Ausgänge (main.py ruft sie auf)
    def hazard_rects(self):
        out = list(self.hazards)
        for tr in self.traps:
            if tr["state"] == "fall":
                out.append((pygame.Rect(tr["x"] - 4, int(tr["tip"]) - TRAP_LEN, 8, TRAP_LEN), TRAP_DAMAGE))
        return out

    def update(self, player):
        for tr in self.traps:                                         # Stalaktiten-Fallen
            st = tr["state"]
            if st == "idle":
                dx = abs(player.rect.centerx - tr["x"])
                dy = player.rect.top - tr["y"]
                if dx <= 26 and 0 < dy < 260 and player.state != "dead":
                    tr["state"], tr["t"] = "shake", 0
            elif st == "shake":
                tr["t"] += 1
                if tr["t"] >= TRAP_SHAKE:
                    tr["state"], tr["tip"], tr["vy"] = "fall", float(tr["y"] + TRAP_LEN), 1.0
            elif st == "fall":
                tr["vy"] = min(tr["vy"] + 0.5, 9.0)
                tr["tip"] += tr["vy"]
                body = pygame.Rect(tr["x"] - 4, int(tr["tip"]) - TRAP_LEN, 8, TRAP_LEN)
                if any(body.colliderect(s) for s in self.solids):
                    tr["state"] = "broken"

        self.exit_rect = self.exit_to = None                          # Ausgänge: main.py wertet exit_rect/exit_to aus
        hit = None
        for rect, to in self.exits:
            if player.rect.colliderect(rect):
                hit = (rect, to)
        if hit is None:
            self._armed = True
        elif self._armed and hit[1] != self.area:
            self.exit_rect, self.exit_to = hit

    def reset_traps(self):
        for tr in self.traps:
            tr["state"], tr["t"] = "idle", 0

    # ------------------------------------------------------------ Hintergrund
    def _safe_background(self):
        try:
            if self.bg == "forest":
                self._sky, self._layers = self._make_background()
            else:
                found = find_backgrounds() if self.bg == "cave_img" else []
                self._bgimgs = self._load_backgrounds(found) if found else []
                if not self._bgimgs:
                    self._bg_base, self._bg_layers = self._make_procedural_bg()
        except Exception as err:                                      # noqa: BLE001
            print(f"Hintergrund konnte nicht erzeugt werden ({type(err).__name__}: {err}) -> einfarbig")
            self.bg = "cave"
            self._bgimgs, self._bg_layers = [], []
            self._bg_base = pygame.Surface((self.view_w, self.view_h))
            self._bg_base.fill((122, 178, 232))

    # ------------------------------------------------------------ Welt rendern
    def _safe_render(self):
        try:
            return self._render()
        except Exception as err:                                      # noqa: BLE001
            print(f"Level-Optik konnte nicht erzeugt werden ({type(err).__name__}: {err}) -> einfache Darstellung")
            traceback.print_exc()
            back = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
            for y in range(self.h):
                for x in range(self.w):
                    if self.tiles[y][x] in SOLID:
                        pygame.draw.rect(back, (110, 80, 54), (x * TW, y * TH, TW, TH))
            return back, pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)

    def _render(self):
        rnd = random.Random(31)
        back = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        front = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        soil = {lv: [self._tile_variant(self._soil_color(lv), rnd) for _ in range(5)] for lv in range(SOIL_LEVELS)}
        rock = {d: [self._tile_variant(c, rnd) for c in cols for _ in range(2)] for d, cols in ROCK.items()}
        trnd = random.Random(77)                                       # eigene Zufallsreihe: Blockvarianten
        variants = {c: [gen(trnd) for _ in range(n)] for c, (gen, n) in TILE_GENERATORS.items()}
        dirt_mask = pygame.Surface((self.world_w, self.world_h), pygame.SRCALPHA)
        cells = []

        for y in range(self.h):
            for x in range(self.w):
                c = self.tiles[y][x]
                pos = (x * TW, y * TH)
                if c == "D":
                    lv = self._level(x, y)
                    cells.append((x, y, lv))
                    back.blit(rnd.choice(soil[lv]), pos)
                    dirt_mask.fill((255, 255, 255, 255), (x * TW, y * TH, TW, TH))
                elif c == "C":
                    back.blit(rnd.choice(rock[self._depth(x, y)]), pos)
                elif c == "O":
                    self._log(back, x * TW, y * TH)
                elif c in variants:
                    back.blit(rnd.choice(variants[c]), pos)
        self._soil_details(back, dirt_mask, cells, rnd)
        for y in range(self.h):
            for x in range(self.w):
                c = self.tiles[y][x]
                if c == "D":
                    self._edges(back, x, y, rnd)
                elif c == "C":
                    self._cave_edges(back, x, y, rnd)
                elif c in EDGE_HL:
                    self._block_edges(back, x, y, c, rnd)
                elif c == "R" and (y == 0 or self.tiles[y - 1][x] != "R"):
                    pygame.draw.line(back, (255, 214, 110), (x * TW, y * TH), (x * TW + TW - 1, y * TH))
                    pygame.draw.line(back, (255, 160, 60), (x * TW, y * TH + 1), (x * TW + TW - 1, y * TH + 1))
                elif c == "X" and (y == 0 or self.tiles[y - 1][x] != "X"):
                    pygame.draw.line(back, (214, 255, 130), (x * TW, y * TH), (x * TW + TW - 1, y * TH))
                    pygame.draw.line(back, (130, 220, 60), (x * TW, y * TH + 1), (x * TW + TW - 1, y * TH + 1))

        # Jeder Teil einzeln abgesichert: geht einer schief, bleibt der Rest (Boden, Gras ...) trotzdem schön.
        self._try("Bäume", self._trees, back, rnd)
        self._try("Dekoration", self._decor, back, front, rnd)
        if self.bg != "forest":
            self._try("Höhlendeko", self._cave_decor, back, rnd)
        self._try("Ranken", self._vines, back)
        self._try("Block-Deko", self._block_deco, back, rnd)
        self._try("Dornen", self._thorn_tiles, back, rnd)
        self._try("Felsspitzen", self._spike_tiles, back)
        self._try("Kristalle", self._draw_crystals, back, rnd)
        self._try("Pilze", self._draw_mushrooms, back, rnd)
        self._try("Fackeln", self._torch_holders, back)
        self._try("Lagerfeuer", self._fire_sprites, back)
        self._try("Wasser", self._water_tiles, front, rnd)
        if self.bg == "forest":
            self._try("Lichtstrahlen", self._light_rays, front, rnd)
        self._try("Ausgang", self._exit_glow, back)
        return back, front

    @staticmethod
    def _try(name, fn, *args):
        try:
            fn(*args)
        except Exception as err:                                      # noqa: BLE001
            print(f"[Level] {name} konnten nicht gezeichnet werden: {type(err).__name__}: {err}")
            traceback.print_exc()

    def _trees(self, back, rnd):
        for tx, ty in self.trees:
            self._tree(back, tx * TW + TW // 2, (ty + 1) * TH, rnd)

    def _fire_sprites(self, back):
        for fx, fy in self.fires:
            self._campfire(back, fx, fy)

    def _thorn_tiles(self, back, rnd):
        """Nebeneinanderliegende Dornen-Kacheln einer Zeile werden zu einer Ranke verbunden."""
        for y in range(self.h):
            x = 0
            while x < self.w:
                if self.tiles[y][x] == "T":
                    x0 = x
                    while x < self.w and self.tiles[y][x] == "T":
                        x += 1
                    self._thorns(back, x0 * TW, (x - x0) * TW, (y + 1) * TH, rnd)
                else:
                    x += 1

    def _spike_tiles(self, back):
        """Nebeneinanderliegende Felsspitzen einer Zeile werden zu einer Reihe verbunden."""
        for y in range(self.h):
            x = 0
            while x < self.w:
                if self.tiles[y][x] == "F":
                    x0 = x
                    while x < self.w and self.tiles[y][x] == "F":
                        x += 1
                    self._spikes(back, pygame.Rect(x0 * TW + 2, y * TH + 6, (x - x0) * TW - 4, TH - 6))
                else:
                    x += 1

    def _draw_crystals(self, back, rnd):
        for x, y, kind, color in self.crystals:
            self._crystal(back, x * TW + TW // 2, y * TH + (TH if kind == "floor" else 0), kind == "floor", color, rnd)

    def _draw_mushrooms(self, back, rnd):
        draw = self._mushroom if self.bg == "forest" else self._cave_mushroom
        for x, y in self.mushrooms:
            draw(back, x * TW + TW // 2, (y + 1) * TH, rnd)

    def _torch_holders(self, back):
        for tx, ty, wall_x in self.torches:
            side = -1 if wall_x < tx // TW else 1
            pygame.draw.rect(back, (70, 50, 34), (tx - 1, ty + 4, 3, 9))
            pygame.draw.rect(back, (40, 40, 52), (tx - 3, ty + 3, 7, 2))
            pygame.draw.line(back, (50, 50, 62), (tx + side * 7, ty + 8), (tx, ty + 8), 2)

    def _exit_glow(self, back):
        """Tageslicht vor dem Ausgang einer dunklen Zone (heller Verlauf auf den letzten 5 Kacheln)."""
        if self.dark <= 0:
            return
        n = 5 * TW
        for rect, _to in self.exits:
            right = rect.centerx > self.world_w / 2
            x0 = rect.right - n if right else rect.left
            for i in range(n):
                k = i / n if right else 1 - i / n
                pygame.draw.line(back, (236, 246, 255, int(255 * k ** 1.6)),
                                 (x0 + i, rect.top), (x0 + i, rect.bottom - 1))

    def _light_rays(self, front, rnd):
        for sx in range(40, self.world_w, rnd.randint(190, 260)):
            w = rnd.randint(26, 44)
            bottom = int(self.world_h * 0.73)
            pygame.draw.polygon(front, (255, 246, 205, 20),
                                [(sx, 0), (sx + w, 0), (sx + w + 120, bottom), (sx + 120, bottom)])

    def _vines(self, back):
        """Ranken: hängende Fäden, die über mehrere Kacheln untereinander durchlaufen."""
        for y in range(self.h):
            for x in range(self.w):
                if self.tiles[y][x] != "V":
                    continue
                X, Y = x * TW, y * TH
                x0 = X + 4 + (x * 7) % 9
                a = int(2 * math.sin(x * 1.7 + y * 0.8))
                b = int(2 * math.sin(x * 1.7 + (y + 1) * 0.8))
                col = ((46, 100, 52), (60, 124, 58))[(x + y) % 2]
                pygame.draw.line(back, col, (x0 + a, Y), (x0 + b, Y + TH))
                for k in range(2):
                    ly = Y + 3 + k * 7
                    lx = x0 + int(2 * math.sin(x * 1.7 + ly / TH * 0.8)) + (3 if (x + y + k) % 2 else -4)
                    pygame.draw.ellipse(back, (74, 142, 68), (lx, ly, 4, 3))

    # ---- eigene Blöcke (Texturen: blocks.py)
    @staticmethod
    def _shade(base, d):
        return tuple(max(0, min(255, v + d)) for v in base)

    def _block_edges(self, surf, x, y, c, rnd):
        X, Y = x * TW, y * TH
        if not self._solid(x, y - 1):
            pygame.draw.line(surf, EDGE_HL[c], (X, Y), (X + TW - 1, Y))
            if c in ("S", "M", "G") and rnd.random() < (0.6 if c != "G" else 0.25):   # Moos auf dem Fels
                for px in range(TW):
                    if rnd.random() < 0.5:
                        h = rnd.randint(1, 3)
                        pygame.draw.line(surf, rnd.choice(((64, 104, 70), (52, 88, 60), (78, 120, 80))),
                                         (X + px, Y), (X + px, Y + h - 1))
            if c == "N":                                              # Schneehaube
                for px in range(TW):
                    pygame.draw.line(surf, (250, 252, 255), (X + px, Y), (X + px, Y + rnd.choice((1, 2, 2, 3))))
            elif c == "I":                                            # Frost und Glanzpunkte
                for _ in range(3):
                    surf.set_at((X + rnd.randrange(TW), Y + rnd.randint(1, 2)), (255, 255, 255))
            elif c == "A":                                            # violetter Glanz
                pygame.draw.line(surf, (190, 150, 255), (X + 2, Y), (X + 2 + rnd.randint(3, 6), Y))
            elif c == "Q":                                            # Sandkörner obenauf
                for _ in range(2):
                    surf.set_at((X + rnd.randrange(TW), Y - 1), (232, 208, 150))
        dark = EDGE_DARK[c]
        if not self._solid(x - 1, y):
            pygame.draw.line(surf, dark, (X, Y), (X, Y + TH - 1))
        if not self._solid(x + 1, y):
            pygame.draw.line(surf, dark, (X + TW - 1, Y), (X + TW - 1, Y + TH - 1))
        if not self._solid(x, y + 1):
            pygame.draw.line(surf, dark, (X, Y + TH - 1), (X + TW - 1, Y + TH - 1))
            if c == "I":                                              # Eiszapfen
                px = 1
                while px < TW - 2:
                    ln = rnd.randint(2, 6)
                    pygame.draw.polygon(surf, (206, 238, 255), [(X + px, Y + TH - 1), (X + px + 2, Y + TH - 1),
                                                                (X + px + 1, Y + TH - 1 + ln)])
                    surf.set_at((X + px + 1, Y + TH), (255, 255, 255))
                    px += rnd.randint(3, 6)
            elif c == "A":                                            # Glühen unter dem Obsidian
                pygame.draw.line(surf, (70, 40, 120), (X + 1, Y + TH - 1), (X + TW - 2, Y + TH - 1))

    # ---- Deko-Blöcke: Spinnennetz (Z), Kette (J), Gitter (E)
    def _block_deco(self, back, rnd):
        for y in range(self.h):
            for x in range(self.w):
                c = self.tiles[y][x]
                if c == "Z":
                    left, right = self._solid(x - 1, y), self._solid(x + 1, y)
                    corner = "tl" if (left and not right) else "tr" if (right and not left) \
                        else ("tl" if (x * 31 + y) % 2 else "tr")
                    back.blit(cobweb_tile(corner), (x * TW, y * TH))
                elif c == "J":
                    back.blit(chain_tile(last=y + 1 >= self.h or self.tiles[y + 1][x] != "J"), (x * TW, y * TH))
                elif c == "E":
                    back.blit(grate_tile(), (x * TW, y * TH))

    # ---- Dekoration auf Erde
    def _decor(self, back, front, rnd):
        fire_x = [fx for fx, _ in self.fires]
        for y in range(self.h):
            for x in range(self.w):
                if self.tiles[y][x] != "D" or self._solid(x, y - 1):
                    continue
                if y > 0 and self.tiles[y - 1][x] in ("T", "W", "F", "R", "X", "V", "Z", "J", "E"):
                    continue
                X, Y = x * TW, y * TH
                if any(abs(X + 8 - fx) < 28 for fx in fire_x):
                    continue
                r = rnd.random()
                if r < 0.07:
                    self._bush(back, X + rnd.randint(4, 12), Y + 2, rnd)
                elif r < 0.18:
                    self._flowers(back, X, Y, rnd)
                elif r < 0.22:
                    self._mushroom(back, X + rnd.randint(3, 12), Y + 1, rnd)
                elif r < 0.27:
                    pygame.draw.ellipse(back, (118, 116, 108), (X + rnd.randint(0, 8), Y - 3, rnd.randint(5, 9), 5))
                if rnd.random() < 0.4:                                # hohes Gras im Vordergrund
                    for _ in range(rnd.randint(2, 4)):
                        gx, tip = X + rnd.randrange(TW), rnd.randint(-2, 2)
                        top = Y - rnd.randint(5, 9)
                        pygame.draw.line(front, rnd.choice(((60, 124, 50), (46, 100, 42))), (gx, Y + 1), (gx + tip, top))
                        self._px(front, gx + tip, top, (120, 190, 86))
                if rnd.random() < 0.22:                               # Laub am Boden
                    for _ in range(rnd.randint(1, 3)):
                        pygame.draw.rect(front, rnd.choice(LEAVES), (X + rnd.randrange(TW - 1), Y + rnd.randint(0, 2), 2, 1))

    # ---- Dekoration in Höhlen: Stalaktiten, Stalagmiten, Knochen
    def _cave_decor(self, back, rnd):
        stal, stal_edge = (54, 53, 70), (86, 84, 108)
        for y in range(self.h):
            for x in range(self.w):
                if self.tiles[y][x] != ".":
                    continue
                X, Y = x * TW, y * TH
                if self._solid(x, y - 1) and self._air_below(x, y) >= 3 and rnd.random() < 0.32:
                    w, length = rnd.randint(6, 10), rnd.randint(6, 26)
                    px = X + rnd.randint(0, TW - w)
                    pts = [(px, Y), (px + w, Y), (px + w // 2 + rnd.randint(-1, 1), Y + length)]
                    pygame.draw.polygon(back, stal, pts)
                    pygame.draw.line(back, stal_edge, pts[0], pts[2])
                    if len(self._drip_spots) < 60:
                        self._drip_spots.append((px + w // 2, Y + length, Y + (self._air_below(x, y) + 1) * TH))
                elif self._solid(x, y + 1) and self._air_below(x, y - 5) >= 4 and rnd.random() < 0.10:
                    w, hh = rnd.randint(5, 9), rnd.randint(4, 11)
                    px = X + rnd.randint(0, TW - w)
                    pts = [(px, Y + TH), (px + w, Y + TH), (px + w // 2, Y + TH - hh)]
                    pygame.draw.polygon(back, stal, pts)
                    pygame.draw.line(back, stal_edge, pts[0], pts[2])
                elif x > 44 and self._solid(x, y + 1) and rnd.random() < 0.012:
                    self._bones(back, X + rnd.randint(4, 11), Y + TH)

    # ---- Wasser: zusammenhängende Streifen (gleiche Oberkante + Tiefe) zu einem Becken verbinden
    def _water_tiles(self, front, rnd):
        cols = {}
        for x in range(self.w):
            y = 0
            while y < self.h:
                if self.tiles[y][x] == "W":
                    top = y
                    while y < self.h and self.tiles[y][x] == "W":
                        y += 1
                    cols.setdefault(x, []).append((top, y - top))
                else:
                    y += 1
        done = set()
        for x in sorted(cols):
            for top, depth in cols[x]:
                if (x, top) in done:
                    continue
                x2 = x
                while (top, depth) in cols.get(x2 + 1, []):
                    x2 += 1
                    done.add((x2, top))
                self._water(front, x * TW, top * TH, (x2 - x + 1) * TW, depth * TH, rnd)

    # ------------------------------------------------------------ Zeichnen
    def draw_background(self, surf, cam_x):
        if self.bg == "forest":
            surf.blit(self._sky, (0, 0))
            t = pygame.time.get_ticks()
            for img, factor, kind in self._layers:
                w = img.get_width()
                shift = cam_x * factor + (t * 0.006 if kind == "cloud" else 0)
                x = -(int(shift) % w)
                while x < self.view_w:
                    surf.blit(img, (x, 0))
                    x += w
                if kind == "cloud":                                   # Vögel ziehen vor den Wolken vorbei
                    for bx, by, sp, ph in self._birds:
                        bxx = int((bx + t * sp - cam_x * 0.1) % (self.view_w + 80)) - 40
                        y = int(by + math.sin(t * 0.002 + ph) * 6)
                        flap = 2 if int(t * 0.008 + ph) % 2 else -1
                        pygame.draw.lines(surf, (60, 70, 90), False, [(bxx - 4, y + flap), (bxx, y), (bxx + 4, y + flap)])
            return
        if self._bgimgs:
            surf.fill((14, 14, 22))
            layers = self._bgimgs
        else:
            surf.blit(self._bg_base, (0, 0))
            layers = self._bg_layers
        for img, factor in layers:
            w = img.get_width()
            x = -(int(cam_x * factor) % w)
            while x < self.view_w:
                surf.blit(img, (x, 0))
                x += w

    def draw_layers(self, surf, cam_x, cam_y, front):
        if front:
            surf.blit(self._front, (-cam_x, -cam_y))
            return
        surf.blit(self._back, (-cam_x, -cam_y))
        t = pygame.time.get_ticks()
        for i, (tx, ty, _) in enumerate(self.torches):
            self._flame(surf, tx - cam_x, ty + 4 - cam_y, 7, t, i)
        for i, (fx, fy) in enumerate(self.fires):
            self._flame(surf, fx - cam_x, fy - cam_y + 2, 13, t, i + 20)
        for x, y in self._lava_tops:                                  # flimmernde Lava-Oberfläche
            sx, sy = x * TW - cam_x, y * TH - cam_y
            if -TW < sx < self.view_w and -TH < sy < self.view_h:
                ph = (t // 140 + x) % 3
                surf.fill((255, 226, 140), (sx + ph * 5, sy, 4, 1))
                surf.fill((255, 196, 90), (sx + (ph * 5 + 8) % 12, sy + 1, 3, 1))
        for x, y in self._acid_tops:                                  # blubbernde Säure-Oberfläche
            sx, sy = x * TW - cam_x, y * TH - cam_y
            if -TW < sx < self.view_w and -TH < sy < self.view_h:
                ph = (t // 170 + x) % 4
                surf.fill((222, 255, 150), (sx + ph * 3, sy, 3, 1))
                if (t // 400 + x * 3) % 5 == 0:                       # aufsteigende Blase
                    k = (t // 90 + x) % 4
                    surf.fill((200, 255, 130), (sx + 4 + (x * 5) % 8, sy - k, 2, 2))
        for tr in self.traps:                                         # wackelnde / fallende Stalaktiten
            if tr["state"] == "broken":
                continue
            jitter = (1 if (t // 50) % 2 else -1) if tr["state"] == "shake" else 0
            top = int(tr["tip"]) - TRAP_LEN if tr["state"] == "fall" else tr["y"]
            x, y = tr["x"] - cam_x + jitter, top - cam_y
            pts = [(x - 5, y), (x + 5, y), (x, y + TRAP_LEN)]
            pygame.draw.polygon(surf, (74, 72, 96), pts)
            pygame.draw.line(surf, (136, 134, 166), pts[0], pts[2])
        for i, (dx, dy, fy) in enumerate(self._drip_spots[:24]):      # Wassertropfen
            cyc = 1800 + (i * 211) % 1400
            k = ((t + i * 523) % cyc) / cyc
            if k < 0.55:
                continue
            f = (k - 0.55) / 0.45
            sx, sy = dx - cam_x, int(dy + f * f * (fy - dy)) - cam_y
            if 0 <= sx < self.view_w and 0 <= sy < self.view_h:
                surf.fill((150, 190, 230), (sx, sy, 1, 2))

    def _tint(self, r, color):
        key = (r, color)
        img = self._tints.get(key)
        if img is None:
            img = pygame.Surface((2 * r, 2 * r))
            img.fill((0, 0, 0))
            for i in range(r, 0, -1):
                f = (1 - i / r) ** 2 * 0.34
                pygame.draw.circle(img, (int(color[0] * f), int(color[1] * f), int(color[2] * f)), (r, r), i)
            self._tints[key] = img
        return img

    def _darkness(self, surf, cam_x, cam_y, player_rect, t):
        """Dunkelheit mit Lichtkegeln um Spieler, Fackeln, Feuer, Kristalle, Lava und Ausgänge."""
        try:
            dark = self._dark
            dark.fill((0, 0, 0, self.dark))
            px, py = player_rect.centerx - cam_x, player_rect.centery - cam_y
            dark.blit(self._glow(PLAYER_LIGHT), (px - PLAYER_LIGHT, py - PLAYER_LIGHT),
                      special_flags=pygame.BLEND_RGBA_SUB)
            visible = []
            for i, (lx, ly, lr, col) in enumerate(self.lights):
                sx, sy = lx - cam_x, ly - cam_y
                if -lr < sx < self.view_w + lr and -lr < sy < self.view_h + lr:
                    r = lr + (-4, 0, 5)[((t // 110) + i) % 3]
                    dark.blit(self._glow(r), (sx - r, sy - r), special_flags=pygame.BLEND_RGBA_SUB)
                    visible.append((sx, sy, r, col))
            surf.blit(dark, (0, 0))
            for sx, sy, r, col in visible:
                surf.blit(self._tint(r, col), (sx - r, sy - r), special_flags=pygame.BLEND_RGB_ADD)
        except Exception as err:                                      # noqa: BLE001
            self._light_ok = False
            print(f"Beleuchtung abgeschaltet ({type(err).__name__}: {err})")

    def draw_light(self, surf, cam_x, cam_y, player_rect):
        t = pygame.time.get_ticks()
        tint = SKY_TINT.get(self.sky_mode)
        if tint:
            surf.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
        k = 0.0
        if self.dusk_x is not None:                                   # ab der Dämmerungs-Marke wird es dunkler
            k = max(0.0, min(1.0, (cam_x - self.dusk_x * TW) / (60 * TW)))
            if k > 0:
                self._dusk_surf.fill((6, 14, 34, int(115 * k)))
                surf.blit(self._dusk_surf, (0, 0))
        if self.dark > 0 and self._light_ok:
            self._darkness(surf, cam_x, cam_y, player_rect, t)
        else:
            for fx, fy in self.fires:                                 # warmer Schein um die Lagerfeuer
                sx, sy = fx - cam_x, fy - cam_y
                if -110 < sx < self.view_w + 110 and -110 < sy < self.view_h + 110:
                    r = 86 + int(4 * math.sin(t * 0.012 + fx))
                    surf.blit(self._tint(r, (255, 150, 60)), (sx - r, sy - 8 - r), special_flags=pygame.BLEND_RGB_ADD)
        if k > 0.12:                                                  # Glühwürmchen
            a = (k - 0.12) / 0.88
            for wx, wy, ph, sp in self._fireflies:
                x = wx + math.sin(t * 0.0007 * sp + ph) * 16 - cam_x
                y = wy + math.sin(t * 0.0011 * sp + ph * 2) * 9 - cam_y
                if 8 <= x < self.view_w - 8 and 8 <= y < self.view_h - 8:
                    b = (math.sin(t * 0.003 * sp + ph * 3) + 1) / 2
                    if b * a > 0.25:
                        surf.blit(self._tint(7, (210, 240, 90)), (int(x) - 7, int(y) - 7),
                                  special_flags=pygame.BLEND_RGB_ADD)
                        surf.set_at((int(x), int(y)), (255, 250, 170))
        if self.bg == "forest":
            for bx, by, vx, vy, ph, col in self._pollen:
                x = (bx + t * vx * 60 + math.sin(t * 0.0009 + ph) * 18) % self.view_w
                y = (by + t * vy * 60) % self.view_h
                pygame.draw.rect(surf, col, (int(x), int(y), 2, 2))
            for bx, by, vx, vy, ph, col in self._leaves:              # fallende Blätter
                x = (bx + t * vx * 60 + math.sin(t * 0.0013 + ph) * 26 - cam_x * 0.25) % self.view_w
                y = (by + t * vy * 60) % self.view_h
                pygame.draw.rect(surf, col, (int(x), int(y), 3, 2))
        else:
            for bx, by, vx, vy, ph in self._dust:                     # schwebender Staub
                x = (bx + t * vx * 60 + math.sin(t * 0.0007 + ph) * 12) % self.view_w
                y = (by + t * vy * 60) % self.view_h
                surf.set_at((int(x), int(y)), (150, 150, 175))


for _name in _FOREST:
    setattr(CustomLevel, _name, ForestLevel.__dict__[_name])
for _new, _old in _CAVE.items():
    setattr(CustomLevel, _new, CaveLevel.__dict__[_old])
