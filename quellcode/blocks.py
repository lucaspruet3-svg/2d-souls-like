"""
Block-Texturen: EINE Quelle für Spiel (custom.py) und Editor (editor.py).

Jede Kachel ist 16x16 Pixel. Die Funktionen in TILE_GENERATORS bekommen ein random.Random und liefern
eine fertige Kachel (Surface). So sehen die Blöcke im Editor genauso aus wie im Spiel.

NEUEN BLOCK EINBAUEN
    1. leveldaten.py: in BLOCKS eintragen (Zeichen, Name, fest?) und in BLOCK_GROUPS einsortieren.
    2. hier: eine Funktion  meine_kachel(rnd) -> Surface  schreiben und in TILE_GENERATORS eintragen
       (Zeichen: (Funktion, Anzahl Varianten)).  Optional: Kantenfarben in EDGE_HL / EDGE_DARK, Minimap-Farbe in MINI_COL.
    Fertig - Editor und Spiel zeichnen ihn automatisch.
"""

import math
import random

import pygame


TW = TH = 16


# ----------------------------------------------------------------- Hilfen
def shade(base, d):
    """Farbe um d heller (d > 0) oder dunkler (d < 0)."""
    return tuple(max(0, min(255, v + d)) for v in base[:3])


def noise_tile(base, rnd, specks=18, spread=14):
    s = pygame.Surface((TW, TH))
    s.fill(base)
    for _ in range(specks):
        s.set_at((rnd.randrange(TW), rnd.randrange(TH)), shade(base, rnd.randint(-spread, spread)))
    return s


def _put(s, x, y, col):
    if 0 <= x < TW and 0 <= y < TH:
        s.set_at((x, y), col)


def _bricks(rnd, base, mortar, rows, chips=2):
    """Mauerwerk. rows = [(y, Höhe, [(x, Breite), ...]), ...]. Steine dürfen über den Kachelrand laufen (wrap),
    dadurch schließen die Fugen nahtlos an die Nachbarkachel an."""
    s = pygame.Surface((TW, TH))
    s.fill(mortar)
    for y, h, bricks in rows:
        for x, w in bricks:
            col = shade(base, rnd.randint(-14, 12))
            for ox in (0, -TW):
                r = pygame.Rect(x + ox, y, w - 1, h - 1)
                s.fill(col, r)
                s.fill(shade(col, 24), (r.x, r.y, r.w, 1))                # Licht oben
                s.fill(shade(col, -26), (r.x, r.bottom - 1, r.w, 1))      # Schatten unten
                for _ in range(chips):
                    _put(s, r.x + rnd.randrange(max(1, w - 1)), r.y + rnd.randint(1, max(1, h - 3)),
                         shade(col, rnd.randint(-22, 18)))
    return s


# ----------------------------------------------------------------- feste Blöcke
def stone_tile(rnd):
    base = rnd.choice(((112, 110, 122), (106, 104, 116), (118, 116, 128)))
    s = noise_tile(base, rnd)
    pygame.draw.polygon(s, shade(base, 9), [(1, 1), (10, 1), (6, 7), (1, 10)])          # hellere Bruchfläche
    pygame.draw.polygon(s, shade(base, -12), [(TW - 2, TH - 2), (6, TH - 2), (10, 9), (TW - 2, 7)])
    pygame.draw.line(s, (152, 150, 166), (0, 0), (TW - 2, 0))
    pygame.draw.line(s, (152, 150, 166), (0, 0), (0, TH - 2))
    pygame.draw.line(s, (70, 68, 84), (0, TH - 1), (TW - 1, TH - 1))
    pygame.draw.line(s, (70, 68, 84), (TW - 1, 0), (TW - 1, TH - 1))
    x0 = rnd.randint(4, 11)                                                            # Riss
    pts = [(x0, 3), (x0 + rnd.randint(-2, 2), 7), (x0 + rnd.randint(-3, 3), rnd.randint(10, 13))]
    pygame.draw.lines(s, (80, 78, 94), False, pts)
    for _ in range(3):
        _put(s, rnd.randrange(2, TW - 2), rnd.randrange(2, TH - 2), shade(base, 30))
    return s


def brick_tile(rnd):
    return _bricks(rnd, (152, 80, 62), (192, 172, 148),
                   [(0, 8, [(0, 8), (8, 8)]), (8, 8, [(4, 8), (12, 8)])])


def castle_tile(rnd):
    """Burgstein: große, kühle Quader."""
    s = _bricks(rnd, (110, 114, 132), (56, 58, 72),
                [(0, 8, [(0, 10), (10, 6)]), (8, 8, [(5, 8), (13, 8)])], chips=3)
    if rnd.random() < 0.18:                                                            # Moos in den Fugen
        mx = rnd.randrange(2, TW - 4)
        for k in range(rnd.randint(3, 5)):
            _put(s, mx + k, 7, rnd.choice(((64, 104, 70), (78, 120, 80))))
            _put(s, mx + k, 6, (54, 90, 60))
    return s


def wood_tile(rnd):
    s = pygame.Surface((TW, TH))
    base = (146, 104, 66)
    s.fill(base)
    for y0 in (0, 5, 10):                                                              # drei Planken
        pc = shade(base, rnd.randint(-12, 8))
        s.fill(pc, (0, y0, TW, 5))
        s.fill(shade(pc, 34), (0, y0, TW, 1))
        s.fill((90, 60, 36), (0, y0 + 4, TW, 1))
        for _ in range(3):                                                             # Maserung
            gx = rnd.randrange(TW - 5)
            pygame.draw.line(s, shade(pc, -24), (gx, y0 + 2), (gx + rnd.randint(2, 5), y0 + 2))
    s.fill((90, 60, 36), (0, TH - 1, TW, 1))
    if rnd.random() < 0.4:                                                             # Astloch
        kx, ky = rnd.randint(2, 10), rnd.choice((1, 6, 11))
        pygame.draw.ellipse(s, (98, 64, 40), (kx, ky, 4, 3), 1)
        _put(s, kx + 2, ky + 1, (70, 44, 28))
    for nx, ny in ((2, 2), (TW - 3, 2), (2, 12), (TW - 3, 12)):                        # Nägel
        _put(s, nx, ny, (52, 40, 30))
        _put(s, nx, ny - 1, (190, 150, 110))
    return s


def moss_tile(rnd):
    s = noise_tile(rnd.choice(((96, 108, 94), (90, 104, 90), (102, 114, 98))), rnd)
    pygame.draw.line(s, (126, 138, 124), (0, 0), (TW - 2, 0))
    for _ in range(9):                                                                 # Mooskissen
        pygame.draw.ellipse(s, rnd.choice(((64, 108, 66), (76, 124, 72), (54, 92, 58))),
                            (rnd.randrange(TW - 4), rnd.randrange(TH - 3), rnd.randint(3, 6), rnd.randint(2, 4)))
    for _ in range(5):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (150, 200, 120))
    pygame.draw.line(s, (56, 66, 58), (0, TH - 1), (TW - 1, TH - 1))
    return s


def sand_tile(rnd):
    base = rnd.choice(((218, 192, 132), (212, 186, 126), (224, 198, 140)))
    s = noise_tile(base, rnd, specks=26, spread=12)
    ph = rnd.random() * 6.28
    for y0, d in ((5, -20), (11, -16)):                                                # sanfte Dünenwellen
        for x in range(TW):
            y = y0 + int(round(1.4 * math.sin(x * 0.55 + ph + y0)))
            _put(s, x, y, shade(base, d))
            _put(s, x, y - 1, shade(base, 14))
    for _ in range(2):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (168, 148, 112))
    return s


def snow_tile(rnd):
    s = pygame.Surface((TW, TH))
    for y in range(TH):                                                                # oben weiß, unten bläulich
        t = y / (TH - 1)
        s.fill((int(244 - 22 * t), int(248 - 18 * t), 255 - int(8 * t)), (0, y, TW, 1))
    for _ in range(14):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), shade((226, 236, 248), rnd.randint(-10, 8)))
    for _ in range(3):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (255, 255, 255))
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (170, 192, 224))
    return s


def ice_tile(rnd):
    """Eis: glasiger Verlauf mit hellen Glanzstreifen."""
    s = pygame.Surface((TW, TH))
    for y in range(TH):
        t = y / (TH - 1)
        s.fill((int(198 - 54 * t), int(236 - 42 * t), int(253 - 20 * t)), (0, y, TW, 1))
    for _ in range(12):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), shade((170, 214, 242), rnd.randint(-10, 12)))
    x0 = rnd.randint(1, 7)                                                             # Glanzstreifen
    pygame.draw.line(s, (244, 252, 255), (x0, TH - 3), (x0 + 6, 3))
    pygame.draw.line(s, (222, 244, 255), (x0 + 3, TH - 2), (x0 + 8, 6))
    if rnd.random() < 0.6:                                                             # Risse im Eis
        cx = rnd.randint(8, 13)
        pygame.draw.lines(s, (112, 168, 218), False, [(cx, 2), (cx - 2, 6), (cx + 1, 10), (cx - 1, 14)])
    for _ in range(3):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (255, 255, 255))
    return s


def cobble_tile(rnd):
    """Kopfsteinpflaster: runde Steine mit dunklen Fugen."""
    s = pygame.Surface((TW, TH))
    s.fill((58, 54, 60))
    start = rnd.randint(0, 5)
    for i, (y, h) in enumerate(((0, 5), (5, 5), (10, 6))):
        x = (start + i * 3) % 5
        for w in rnd.choice(((5, 5, 6), (5, 6, 5), (6, 5, 5))):
            col = shade(rnd.choice(((132, 124, 116), (122, 122, 126), (140, 128, 112))), rnd.randint(-14, 12))
            for ox in (0, -TW):
                r = pygame.Rect(x + ox, y, w - 1, h - 1)
                pygame.draw.rect(s, col, r, border_radius=2)
                _put(s, r.x + 1, r.y, shade(col, 30))
                s.fill(shade(col, -28), (r.x + 1, r.bottom - 1, max(1, r.w - 2), 1))
            x += w
    return s


def obsidian_tile(rnd):
    """Obsidian: schwarzes Vulkanglas mit violetten Adern."""
    base = (26, 20, 38)
    s = noise_tile(base, rnd, specks=14, spread=8)
    pygame.draw.polygon(s, shade(base, 12), [(0, 0), (9, 0), (4, 7), (0, 6)])
    pygame.draw.polygon(s, shade(base, -8), [(TW - 1, TH - 1), (8, TH - 1), (12, 9), (TW - 1, 8)])
    pygame.draw.line(s, (92, 72, 136), (2, TH - 3), (9, 2))                            # Glanz
    pygame.draw.line(s, (60, 46, 96), (4, TH - 2), (11, 4))
    if rnd.random() < 0.65:                                                            # leuchtende Ader
        x0 = rnd.randint(3, 12)
        pts = [(x0, 0), (x0 + rnd.randint(-3, 3), 5), (x0 + rnd.randint(-3, 3), 10), (x0 + rnd.randint(-2, 2), 15)]
        pygame.draw.lines(s, (126, 70, 200), False, pts)
        _put(s, pts[1][0], pts[1][1], (190, 140, 255))
    return s


# ----------------------------------------------------------------- Flüssigkeiten, Wand (nicht fest)
def wall_tile(rnd):
    """Dunkle Höhlenwand (Deko, dahinter ist nichts)."""
    s = noise_tile(rnd.choice(((16, 14, 22), (14, 12, 20), (18, 16, 26))), rnd, specks=10, spread=6)
    x0 = rnd.randint(2, 12)
    pygame.draw.line(s, (28, 26, 38), (x0, 0), (x0 + rnd.randint(-3, 3), rnd.randint(6, TH - 1)))
    return s


def lava_tile(rnd):
    s = noise_tile((206, 70, 22), rnd, specks=22, spread=18)
    for _ in range(8):
        pygame.draw.rect(s, rnd.choice(((255, 150, 46), (255, 190, 70))),
                         (rnd.randrange(TW - 3), rnd.randrange(TH), rnd.randint(2, 4), 1))
    for _ in range(5):
        pygame.draw.rect(s, (120, 34, 14), (rnd.randrange(TW - 3), rnd.randrange(TH), rnd.randint(2, 4), 1))
    return s


def acid_tile(rnd):
    """Säure: giftgrün mit Blasen (Schaden beim Hineinlaufen)."""
    s = noise_tile((84, 196, 38), rnd, specks=24, spread=20)
    for _ in range(7):
        pygame.draw.rect(s, rnd.choice(((150, 238, 70), (186, 255, 100))),
                         (rnd.randrange(TW - 3), rnd.randrange(TH), rnd.randint(2, 4), 1))
    for _ in range(5):
        pygame.draw.rect(s, (34, 104, 30), (rnd.randrange(TW - 3), rnd.randrange(TH), rnd.randint(2, 4), 1))
    for _ in range(2):
        pygame.draw.ellipse(s, (196, 255, 130), (rnd.randrange(1, TW - 5), rnd.randrange(3, TH - 5), 4, 4), 1)
    return s


# ----------------------------------------------------------------- Deko (durchsichtig, nicht fest)
def cobweb_tile(corner="tl"):
    """Spinnennetz in einer oberen Ecke ('tl' oder 'tr')."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    sg = 1 if corner == "tl" else -1
    ax = 0 if corner == "tl" else TW - 1
    col, fine = (228, 228, 240, 200), (210, 210, 228, 130)
    angles = [math.radians(a) for a in (0, 22.5, 45, 67.5, 90)]
    for a in angles:
        pygame.draw.line(s, col, (ax, 0), (ax + sg * round(15 * math.cos(a)), round(15 * math.sin(a))))
    for r, c in ((5, col), (9, fine), (13, col)):
        pts = [(ax + sg * round(r * math.cos(a)), round(r * math.sin(a))) for a in angles]
        pygame.draw.lines(s, c, False, pts)
    return s


def chain_tile(last=False):
    """Hängende Kette. Alle Kacheln sind gleich, darum reiht sie sich nahtlos aneinander."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    cx = TW // 2
    mid, hi, dk = (122, 124, 140), (186, 188, 204), (56, 56, 68)
    for y in (4, 12, -4):                                                              # Glieder von der Seite
        s.fill(dk, (cx - 1, y, 2, 7))
        s.fill(mid, (cx - 1, y + 1, 1, 5))
    for y in (0, 8):                                                                   # Glieder von vorn
        pygame.draw.ellipse(s, dk, (cx - 3, y, 6, 8), 2)
        pygame.draw.ellipse(s, mid, (cx - 3, y, 6, 8), 1)
        _put(s, cx - 2, y + 2, hi)
    if last:                                                                           # Ring am Ende
        pygame.draw.ellipse(s, dk, (cx - 4, 7, 8, 8), 2)
        pygame.draw.arc(s, hi, pygame.Rect(cx - 4, 7, 8, 8), 1.6, 3.4, 1)
    return s


def grate_tile():
    """Eisengitter (Fenster / Gitter vor dunklem Hintergrund)."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    s.fill((8, 8, 14, 175))
    mid, hi, dk = (92, 94, 110, 255), (150, 152, 170, 255), (36, 36, 46, 255)
    for x in (1, 5, 9, 13):
        s.fill(dk, (x, 0, 2, TH))
        s.fill(hi, (x, 0, 1, TH))
    for y in (2, 10):
        s.fill(mid, (0, y, TW, 2))
        s.fill(hi, (0, y, TW, 1))
        s.fill(dk, (0, y + 1, TW, 1))
        for x in (1, 5, 9, 13):
            _put(s, x, y, (210, 212, 226, 255))
    return s


# ----------------------------------------------------------------- neue feste Blöcke
def _vein(rnd, x=None, steps=4):
    """Zackige Ader von oben nach unten (Liste von Punkten)."""
    x = rnd.randint(3, TW - 4) if x is None else x
    y, pts = 0, [(x, 0)]
    for _ in range(steps):
        x = max(0, min(TW - 1, x + rnd.randint(-3, 3)))
        y = min(TH - 1, y + rnd.randint(2, 4))
        pts.append((x, y))
    return pts


def marble_tile(rnd):
    """Marmor: heller Stein mit grauen Adern."""
    base = rnd.choice(((236, 236, 242), (230, 232, 240), (240, 238, 244)))
    s = noise_tile(base, rnd, specks=14, spread=6)
    for _ in range(rnd.randint(1, 2)):
        pts = _vein(rnd)
        pygame.draw.lines(s, (196, 198, 214), False, [(px + 1, py) for px, py in pts])
        pygame.draw.lines(s, (146, 148, 170), False, pts)
    pygame.draw.line(s, (204, 204, 218), (0, TH - 1), (TW - 1, TH - 1))
    pygame.draw.line(s, (204, 204, 218), (TW - 1, 0), (TW - 1, TH - 1))
    return s


def metal_tile(rnd):
    """Stahlplatte mit Nieten."""
    base = (112, 122, 138)
    s = noise_tile(base, rnd, specks=10, spread=6)
    for y in range(3, TH - 3, 2):                                                      # gebürstete Linien
        if rnd.random() < 0.5:
            x0 = rnd.randrange(TW - 8)
            pygame.draw.line(s, shade(base, rnd.choice((-12, 12))), (x0, y), (x0 + rnd.randint(3, 7), y))
    pygame.draw.rect(s, (56, 62, 76), (0, 0, TW, TH), 1)
    pygame.draw.line(s, (176, 188, 206), (1, 1), (TW - 3, 1))
    pygame.draw.line(s, (176, 188, 206), (1, 1), (1, TH - 3))
    pygame.draw.line(s, (80, 88, 104), (1, TH - 2), (TW - 2, TH - 2))
    pygame.draw.line(s, (80, 88, 104), (TW - 2, 1), (TW - 2, TH - 2))
    for nx, ny in ((3, 3), (TW - 4, 3), (3, TH - 4), (TW - 4, TH - 4)):                # Nieten
        _put(s, nx, ny, (46, 52, 66))
        _put(s, nx - 1, ny - 1, (206, 216, 232))
    return s


def gold_tile(rnd):
    """Goldblock: Verlauf, Rand, Glanzstreifen und Funkeln."""
    s = pygame.Surface((TW, TH))
    for y in range(TH):
        t = y / (TH - 1)
        s.fill((int(252 - 42 * t), int(208 - 52 * t), int(72 - 32 * t)), (0, y, TW, 1))
    pygame.draw.rect(s, (150, 102, 24), (0, 0, TW, TH), 1)
    pygame.draw.rect(s, (255, 230, 128), (2, 2, TW - 4, TH - 4), 1)
    pygame.draw.line(s, (255, 252, 214), (4, TH - 5), (TW - 6, 4))
    pygame.draw.line(s, (255, 240, 170), (6, TH - 4), (TW - 4, 6))
    for _ in range(3):
        _put(s, rnd.randrange(3, TW - 3), rnd.randrange(3, TH - 3), shade((236, 186, 60), rnd.randint(-24, 18)))
    _put(s, rnd.randint(3, 6), rnd.randint(3, 6), (255, 255, 255))
    return s


def roof_tile(rnd):
    """Dachziegel: überlappende, versetzte Schindeln."""
    s = pygame.Surface((TW, TH))
    s.fill((92, 36, 30))
    for r in range(4):
        y = r * 4
        off = 4 if r % 2 else 0
        for x in (0, 8):
            col = shade(rnd.choice(((186, 84, 58), (176, 76, 52), (196, 94, 66))), rnd.randint(-8, 8))
            for ox in (0, -TW):                                                        # wrap: nahtlos zur Nachbarkachel
                rect = (x + off + ox, y - 2, 8, 8)
                pygame.draw.ellipse(s, col, rect)
                pygame.draw.ellipse(s, (104, 40, 32), rect, 1)
                _put(s, x + off + ox + 3, y, shade(col, 34))
    return s


def ore_tile(rnd):
    """Erz: grauer Fels mit leuchtenden Adern (Gold, Eis-Blau, Rubin oder Smaragd)."""
    base = rnd.choice(((92, 92, 106), (86, 86, 100), (98, 98, 112)))
    s = noise_tile(base, rnd, specks=20, spread=12)
    pygame.draw.line(s, (132, 130, 148), (0, 0), (TW - 2, 0))
    pygame.draw.line(s, (132, 130, 148), (0, 0), (0, TH - 2))
    pygame.draw.line(s, (54, 52, 68), (0, TH - 1), (TW - 1, TH - 1))
    pygame.draw.line(s, (54, 52, 68), (TW - 1, 0), (TW - 1, TH - 1))
    glow, core = rnd.choice((((255, 196, 60), (255, 246, 170)), ((90, 220, 255), (220, 250, 255)),
                             ((255, 90, 110), (255, 200, 210)), ((110, 236, 130), (220, 255, 220))))
    for _ in range(rnd.randint(3, 4)):
        x, y = rnd.randint(2, TW - 5), rnd.randint(2, TH - 5)
        s.fill(shade(glow, -90), (x - 1, y - 1, 4, 4))
        s.fill(glow, (x, y, 2, 2))
        _put(s, x, y, core)
    return s


def cloud_tile(rnd):
    """Wolke: weich, weiß, unten leicht bläulich (zum Draufstehen im Himmelslevel)."""
    s = pygame.Surface((TW, TH))
    for y in range(TH):
        t = y / (TH - 1)
        s.fill((int(250 - 26 * t), int(252 - 20 * t), 255 - int(6 * t)), (0, y, TW, 1))
    for _ in range(4):
        c = (rnd.randrange(TW), rnd.randrange(2, TH - 4))
        r = rnd.randint(2, 4)
        for ox in (-TW, 0, TW):                                                        # wrap, damit nichts abbricht
            pygame.draw.circle(s, (255, 255, 255), (c[0] + ox, c[1]), r)
    for _ in range(3):
        c = (rnd.randrange(TW), rnd.randrange(8, TH))
        r = rnd.randint(2, 3)
        for ox in (-TW, 0, TW):
            pygame.draw.circle(s, (204, 218, 240), (c[0] + ox, c[1]), r)
    return s


def magma_tile(rnd):
    """Magmastein: schwarzer Basalt mit glühenden Rissen."""
    base = (40, 34, 40)
    s = noise_tile(base, rnd, specks=16, spread=8)
    pygame.draw.polygon(s, shade(base, 10), [(0, 0), (8, 0), (3, 7), (0, 6)])
    pygame.draw.line(s, (78, 68, 78), (0, 0), (TW - 2, 0))
    for _ in range(rnd.randint(1, 2)):
        pts = _vein(rnd)
        pygame.draw.lines(s, (176, 52, 20), False, pts, 3)
        pygame.draw.lines(s, (255, 146, 40), False, pts, 1)
        _put(s, pts[2][0], pts[2][1], (255, 236, 150))
    return s


def hay_tile(rnd):
    """Strohballen mit Bändern."""
    base = (218, 182, 78)
    s = noise_tile(base, rnd, specks=10, spread=10)
    for y in range(1, TH, 2):                                                          # Halme
        x0 = rnd.randrange(TW - 4)
        pygame.draw.line(s, shade(base, rnd.choice((-26, -14, 18, 26))), (x0, y), (x0 + rnd.randint(3, 9), y))
    for bx in (3, 11):                                                                 # Bänder
        s.fill((118, 76, 40), (bx, 0, 2, TH))
        s.fill((166, 114, 62), (bx, 0, 1, TH))
    pygame.draw.line(s, (150, 112, 40), (0, TH - 1), (TW - 1, TH - 1))
    pygame.draw.line(s, (240, 214, 120), (0, 0), (TW - 1, 0))
    return s


def gem_tile(rnd):
    """Kristallblock: eisblau, facettiert, funkelnd."""
    s = pygame.Surface((TW, TH))
    for y in range(TH):
        t = y / (TH - 1)
        s.fill((int(70 - 30 * t), int(168 - 60 * t), int(214 - 40 * t)), (0, y, TW, 1))
    pygame.draw.polygon(s, (110, 218, 244), [(0, 0), (8, 0), (3, 9), (0, 8)])
    pygame.draw.polygon(s, (34, 88, 156), [(TW - 1, TH - 1), (7, TH - 1), (11, 6), (TW - 1, 5)])
    pygame.draw.polygon(s, (156, 238, 255), [(8, 2), (12, 7), (8, 13), (4, 7)])
    pygame.draw.polygon(s, (230, 255, 255), [(8, 2), (12, 7), (8, 13), (4, 7)], 1)
    pygame.draw.rect(s, (28, 66, 128), (0, 0, TW, TH), 1)
    for _ in range(2):
        _put(s, rnd.randrange(2, TW - 2), rnd.randrange(2, TH - 2), (255, 255, 255))
    return s


# ----------------------------------------------------------------- neue Schadensblöcke
def embers_tile(rnd):
    """Glut: dunkle Kohle mit glühenden Nestern (10 Schaden)."""
    s = noise_tile((48, 24, 22), rnd, specks=26, spread=12)
    for _ in range(6):
        x, y = rnd.randrange(1, TW - 5), rnd.randrange(1, TH - 3)
        pygame.draw.ellipse(s, (150, 40, 20), (x, y, rnd.randint(3, 5), rnd.randint(2, 3)))
        pygame.draw.rect(s, (236, 110, 30), (x + 1, y, 2, 1))
    for _ in range(5):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (255, 210, 90))
    return s


def cactus_tile(rnd):
    """Kaktus mit Stacheln (12 Schaden). Durchsichtig, steht auf dem Boden."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    g, gl, gd = (70, 150, 70), (112, 198, 102), (36, 92, 48)
    cx = TW // 2
    pygame.draw.rect(s, g, (cx - 2, 1, 5, TH - 1), border_radius=2)
    s.fill(gl, (cx - 1, 3, 1, TH - 5))
    s.fill(gd, (cx + 2, 3, 1, TH - 5))
    if rnd.random() < 0.8:                                                             # linker Arm
        s.fill(g, (cx - 6, 8, 5, 2))
        s.fill(g, (cx - 6, 4, 2, 6))
        s.fill(gl, (cx - 6, 4, 1, 5))
    if rnd.random() < 0.8:                                                             # rechter Arm
        s.fill(g, (cx + 2, 6, 5, 2))
        s.fill(g, (cx + 5, 3, 2, 5))
        s.fill(gd, (cx + 6, 3, 1, 5))
    for _ in range(7):                                                                 # Stacheln
        _put(s, rnd.randint(cx - 6, cx + 6), rnd.randint(2, TH - 2), (250, 238, 170))
    return s


# ----------------------------------------------------------------- neue Deko (durchsichtig, nicht fest)
def tallgrass_tile(rnd):
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    for x in range(1, TW, 2):
        if rnd.random() < 0.85:
            pygame.draw.line(s, rnd.choice(((74, 150, 60), (96, 176, 70), (56, 124, 52))),
                             (x, TH - 1), (x + rnd.randint(-2, 2), TH - 1 - rnd.randint(5, 13)))
    return s


def flowers_tile(rnd):
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    for x in rnd.sample((2, 5, 8, 11, 13), 3):
        h = rnd.randint(5, 10)
        top = TH - 1 - h
        pygame.draw.line(s, (60, 130, 56), (x, TH - 1), (x, top))
        _put(s, x - 1, TH - 1 - h // 2, (70, 150, 60))
        col = rnd.choice(((240, 80, 100), (250, 220, 70), (184, 124, 240), (255, 255, 255)))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            _put(s, x + dx, top + dy, col)
        _put(s, x, top, (255, 206, 70))
    return s


def lantern_tile(rnd):
    """Hängende Laterne mit warmem Schein."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    cx = TW // 2
    pygame.draw.circle(s, (255, 200, 90, 44), (cx, 9), 8)
    pygame.draw.line(s, (60, 56, 64), (cx, 0), (cx, 4))
    s.fill((52, 46, 56), (cx - 3, 4, 7, 2))
    s.fill((255, 212, 110), (cx - 2, 6, 5, 7))
    s.fill((255, 246, 190), (cx - 1, 7, 3, 4))
    s.fill((72, 58, 44), (cx - 3, 6, 1, 7))
    s.fill((72, 58, 44), (cx + 3, 6, 1, 7))
    s.fill((52, 46, 56), (cx - 3, 13, 7, 2))
    return s


def bones_tile(rnd):
    """Schädel und Knochen am Boden."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    bone, dark = (226, 222, 204), (60, 56, 52)
    pygame.draw.ellipse(s, bone, (2, TH - 9, 7, 6))
    s.fill(bone, (3, TH - 4, 5, 2))
    _put(s, 4, TH - 7, dark)
    _put(s, 7, TH - 7, dark)
    _put(s, 5, TH - 4, dark)
    _put(s, 6, TH - 4, dark)
    pygame.draw.line(s, bone, (9, TH - 2), (15, TH - 4), 2)
    for kx, ky in ((9, TH - 3), (9, TH - 1), (15, TH - 5), (15, TH - 3)):             # Knochenenden
        _put(s, kx, ky, bone)
    return pygame.transform.flip(s, True, False) if rnd.random() < 0.5 else s


def fence_tile(rnd):
    """Holzzaun: ein Pfosten pro Kachel, Latten laufen durch (reiht sich nahtlos)."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    wood, hi, dk = (140, 98, 60), (188, 142, 92), (84, 56, 34)
    s.fill(wood, (6, 3, 4, TH - 3))
    s.fill(hi, (6, 3, 1, TH - 3))
    s.fill(dk, (9, 3, 1, TH - 3))
    s.fill(wood, (7, 2, 2, 1))
    for y in (5, 10):
        s.fill(wood, (0, y, TW, 3))
        s.fill(hi, (0, y, TW, 1))
        s.fill(dk, (0, y + 2, TW, 1))
    return s


def banner_tile(rnd):
    """Hängendes Banner mit Goldrand (Farbe wechselt je Kachel)."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    col = rnd.choice(((176, 36, 48), (176, 36, 48), (48, 84, 176), (40, 130, 80)))
    s.fill((90, 64, 40), (1, 0, 14, 2))
    pts = [(3, 2), (12, 2), (12, 12), (7, 15), (3, 12)]
    pygame.draw.polygon(s, col, pts)
    pygame.draw.polygon(s, shade(col, -50), pts, 1)
    s.fill((236, 192, 72), (4, 4, 8, 1))
    pygame.draw.polygon(s, (236, 192, 72), [(7, 6), (10, 9), (7, 12), (5, 9)])
    return s


# ----------------------------------------------------------------- Weltreise: Sumpf, Dorf, Festung, Tempel
def mud_tile(rnd):
    """Schlamm: dunkles Braungrün mit Blasen und feuchtem Glanz (Sumpfboden)."""
    base = rnd.choice(((74, 70, 44), (68, 64, 40), (80, 74, 48)))
    s = noise_tile(base, rnd, specks=24, spread=12)
    for _ in range(3):
        x, y = rnd.randrange(1, TW - 5), rnd.randrange(3, TH - 2)
        pygame.draw.rect(s, shade(base, 22), (x, y, rnd.randint(3, 5), 1))
        pygame.draw.rect(s, shade(base, -22), (x, y + 1, rnd.randint(2, 4), 1))
    for _ in range(2):
        bx, by = rnd.randrange(2, TW - 6), rnd.randrange(2, TH - 5)
        pygame.draw.ellipse(s, shade(base, 34), (bx, by, 4, 3), 1)
        _put(s, bx + 1, by, (150, 160, 100))
    for _ in range(3):
        _put(s, rnd.randrange(TW), rnd.randrange(TH), (88, 120, 56))
    return s


def reeds_tile(rnd):
    """Schilf mit Rohrkolben (Deko, steht auf dem Boden)."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    for x in rnd.sample((2, 5, 8, 11, 14), 4):
        top = rnd.randint(2, 7)
        col = rnd.choice(((92, 120, 62), (110, 138, 70), (72, 98, 54)))
        pygame.draw.line(s, col, (x, TH - 1), (x + rnd.randint(-1, 1), top))
        if rnd.random() < 0.6:
            s.fill((104, 64, 36), (x, top - 1, 2, 4))
            _put(s, x, top - 2, (150, 108, 64))
    return s


def bonewall_tile(rnd):
    """Knochenmauer: helle Knochenziegel mit eingemauerten Schädeln (Gruft, Festung)."""
    s = _bricks(rnd, (206, 198, 172), (64, 58, 54),
                [(0, 8, [(0, 8), (8, 8)]), (8, 8, [(4, 8), (12, 8)])], chips=1)
    if rnd.random() < 0.5:
        sx, sy = rnd.randint(2, 9), rnd.choice((1, 9))
        pygame.draw.ellipse(s, (232, 228, 210), (sx, sy, 5, 5))
        _put(s, sx + 1, sy + 2, (40, 36, 34))
        _put(s, sx + 3, sy + 2, (40, 36, 34))
        _put(s, sx + 2, sy + 4, (70, 64, 58))
    return s


def timber_tile(rnd):
    """Fachwerk: heller Putz mit dunklen Balken (Dorfhäuser)."""
    base = rnd.choice(((226, 214, 184), (220, 208, 176), (230, 218, 190)))
    s = noise_tile(base, rnd, specks=14, spread=8)
    beam, hi, dk = (96, 64, 38), (138, 98, 60), (58, 38, 26)
    for x0 in (0, TW - 3):
        s.fill(beam, (x0, 0, 3, TH))
        s.fill(hi, (x0, 0, 1, TH))
        s.fill(dk, (x0 + 2, 0, 1, TH))
    for y0 in (0, TH - 2):
        s.fill(beam, (0, y0, TW, 2))
    if rnd.random() < 0.6:
        a, b = ((3, TH - 3), (TW - 4, 2)) if rnd.random() < 0.5 else (((TW - 4, TH - 3), (3, 2)))
        pygame.draw.line(s, beam, a, b, 2)
    return s


def glass_tile(rnd):
    """Buntglasfenster (Deko, sitzt in einer Wand)."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    s.fill((70, 70, 88, 255))
    s.fill((12, 12, 26, 255), (2, 1, TW - 4, TH - 2))
    cols = ((196, 48, 60), (60, 92, 196), (224, 182, 60), (60, 164, 100), (160, 80, 200))
    for px in (3, 9):
        for py in (2, 6, 10):
            c = rnd.choice(cols)
            s.fill(c, (px, py, 4, 3))
            _put(s, px, py, shade(c, 60))
    return s


def carpet_tile(rnd):
    """Roter Teppich mit Goldrand (Deko, liegt auf dem Boden)."""
    s = pygame.Surface((TW, TH), pygame.SRCALPHA)
    s.fill((150, 30, 44), (0, TH - 3, TW, 3))
    s.fill((226, 180, 70), (0, TH - 3, TW, 1))
    s.fill((96, 18, 30), (0, TH - 1, TW, 1))
    for x in (3, 8, 13):
        _put(s, x, TH - 2, (226, 180, 70))
    return s


# ----------------------------------------------------------------- Zuordnung
# Zeichen: (Funktion(rnd) -> Kachel, Anzahl Varianten). Wird im Spiel ausgewürfelt und im Editor gezeigt.
TILE_GENERATORS = {
    "S": (stone_tile, 4), "B": (brick_tile, 3), "L": (wood_tile, 3), "M": (moss_tile, 4),
    "Q": (sand_tile, 4), "N": (snow_tile, 4), "U": (wall_tile, 3), "R": (lava_tile, 3),
    "G": (castle_tile, 4), "I": (ice_tile, 4), "K": (cobble_tile, 4), "A": (obsidian_tile, 4),
    "X": (acid_tile, 3),
    # --- noch mehr Blöcke
    "P": (marble_tile, 4), "m": (metal_tile, 3), "g": (gold_tile, 3), "t": (roof_tile, 4),
    "e": (ore_tile, 5), "w": (cloud_tile, 4), "k": (magma_tile, 4), "h": (hay_tile, 3),
    "y": (gem_tile, 3), "H": (embers_tile, 4), "a": (cactus_tile, 2),
    "f": (tallgrass_tile, 4), "s": (flowers_tile, 5), "l": (lantern_tile, 1), "v": (bones_tile, 3),
    "z": (fence_tile, 1), "u": (banner_tile, 4),
    # --- Weltreise
    "1": (mud_tile, 4), "2": (reeds_tile, 4), "3": (bonewall_tile, 4), "4": (timber_tile, 3),
    "Y": (glass_tile, 3), "8": (carpet_tile, 2),
}

# Kantenfarben: Licht oben, Schatten an freien Seiten
EDGE_HL = {"S": (178, 176, 190), "B": (214, 156, 124), "L": (200, 156, 104), "M": (140, 176, 120),
           "Q": (240, 222, 168), "N": (255, 255, 255), "G": (156, 162, 184), "I": (240, 252, 255),
           "K": (176, 166, 154), "A": (132, 96, 196), "P": (255, 255, 255), "m": (190, 202, 220),
           "g": (255, 244, 170), "t": (224, 124, 92), "e": (150, 148, 166), "w": (255, 255, 255),
           "k": (96, 84, 96), "h": (244, 220, 130), "y": (180, 244, 255),
           "1": (112, 106, 70), "3": (240, 234, 214), "4": (250, 240, 214)}
EDGE_DARK = {"S": (36, 34, 46), "B": (36, 34, 46), "L": (36, 34, 46), "M": (40, 50, 44),
             "Q": (160, 128, 78), "N": (150, 172, 204), "G": (28, 30, 42), "I": (92, 142, 198),
             "K": (38, 34, 40), "A": (8, 6, 14), "P": (170, 172, 192), "m": (44, 50, 64),
             "g": (130, 88, 18), "t": (84, 30, 26), "e": (44, 42, 58), "w": (176, 196, 226),
             "k": (20, 16, 20), "h": (130, 92, 34), "y": (24, 60, 120),
             "1": (36, 32, 18), "3": (60, 54, 50), "4": (60, 40, 26)}

# Farben der Minimap im Editor
MINI_COL = {"D": (112, 150, 70), "S": (118, 116, 130), "C": (70, 68, 96), "B": (170, 90, 70), "L": (160, 116, 74),
            "O": (110, 78, 50), "M": (100, 128, 100), "Q": (222, 196, 136), "N": (240, 246, 252),
            "T": (140, 70, 120), "F": (150, 150, 176), "R": (240, 100, 30), "W": (70, 140, 204),
            "V": (60, 130, 60), "U": (22, 20, 30), "G": (118, 122, 142), "I": (180, 224, 248),
            "K": (136, 128, 120), "A": (60, 40, 96), "X": (120, 230, 50), "Z": (200, 200, 214),
            "J": (130, 132, 148), "E": (90, 92, 108),
            "P": (232, 232, 240), "m": (112, 122, 138), "g": (240, 190, 60), "t": (180, 80, 56),
            "e": (110, 110, 126), "w": (240, 244, 252), "k": (120, 50, 30), "h": (218, 182, 78),
            "y": (80, 180, 220), "H": (190, 70, 30), "a": (70, 150, 70), "f": (84, 160, 64),
            "s": (240, 100, 130), "l": (255, 210, 110), "v": (226, 222, 204), "z": (140, 98, 60),
            "u": (176, 36, 48),
            "1": (74, 70, 44), "2": (110, 138, 70), "3": (206, 198, 172), "4": (226, 214, 184),
            "Y": (160, 80, 200), "8": (150, 30, 44)}


# ----------------------------------------------------------------- Vorschau im Editor
def _empty():
    return pygame.Surface((TW, TH), pygame.SRCALPHA)


def _prev_dirt(rnd, above_solid):
    s = noise_tile((118, 84, 56), rnd, specks=22, spread=14)
    for _ in range(2):
        pygame.draw.rect(s, (136, 130, 120), (rnd.randrange(2, TW - 4), rnd.randrange(6, TH - 3), 3, 2))
    s.fill((92, 64, 42), (0, TH - 1, TW, 1))
    if not above_solid:
        s.fill((84, 150, 60), (0, 0, TW, 4))
        for x in range(TW):
            if rnd.random() < 0.6:
                s.fill((70, 130, 52), (x, 4, 1, rnd.randint(1, 3)))
        s.fill((130, 196, 90), (0, 0, TW, 1))
    return s


def _prev_cave(rnd, above_solid):
    s = noise_tile((52, 50, 70), rnd, specks=16, spread=9)
    s.fill((38, 37, 54), (0, TH - 1, TW, 1))
    if not above_solid:
        s.fill((106, 102, 130), (0, 0, TW, 1))
    return s


def _prev_thorns(rnd, above_solid):
    s = _empty()
    pygame.draw.line(s, (66, 38, 60), (0, TH - 3), (TW - 1, TH - 3), 2)
    for i in range(3):
        x0 = i * 5 + 1
        top = 3 + rnd.randint(0, 3)
        pygame.draw.polygon(s, (112, 62, 94), [(x0, TH - 2), (x0 + 4, TH - 2), (x0 + 2, top)])
        _put(s, x0 + 2, top, (216, 206, 186))
    return s


def _prev_spikes(rnd, above_solid):
    s = _empty()
    for i in range(3):
        x0 = i * 5 + 1
        pygame.draw.polygon(s, (118, 118, 146), [(x0, TH - 1), (x0 + 4, TH - 1), (x0 + 2, 4)])
        pygame.draw.line(s, (216, 216, 234), (x0 + 2, 4), (x0 + 1, TH - 5))
    return s


def _prev_log(rnd, above_solid):
    s = _empty()
    pygame.draw.rect(s, (104, 74, 48), (0, 0, TW, TH - 1), border_radius=3)
    pygame.draw.line(s, (138, 102, 68), (2, 2), (TW - 3, 2))
    for y in (6, 10):
        pygame.draw.line(s, (72, 50, 34), (rnd.randint(1, 4), y), (rnd.randint(9, 14), y))
    pygame.draw.line(s, (66, 44, 30), (2, TH - 3), (TW - 3, TH - 3))
    return s


def _prev_water(rnd, above_solid):
    s = _empty()
    s.fill((70, 140, 204, 160))
    for _ in range(3):
        s.fill((150, 200, 240, 190), (rnd.randrange(TW - 4), rnd.randrange(3, TH), rnd.randint(2, 4), 1))
    return s


def _prev_vines(rnd, above_solid):
    s = _empty()
    x0 = TW // 2 + rnd.randint(-2, 2)
    pygame.draw.line(s, (50, 110, 56), (x0, 0), (x0 + 1, TH - 1))
    for k in range(2):
        ly = 3 + k * 7
        lx = x0 + (3 if k % 2 else -4)
        pygame.draw.ellipse(s, (74, 142, 68), (lx, ly, 4, 3))
    return s


_PREVIEW_SPECIAL = {"D": _prev_dirt, "C": _prev_cave, "T": _prev_thorns, "F": _prev_spikes,
                    "O": _prev_log, "W": _prev_water, "V": _prev_vines}


def preview_tile(ch, above_solid=False, variant=0, above_ch=None):
    """Eine 16x16-Kachel für den Editor (gleiche Texturen wie im Spiel). Sie wird dort gecacht und skaliert."""
    rnd = random.Random(variant * 977 + ord(ch))
    if ch in _PREVIEW_SPECIAL:
        return _PREVIEW_SPECIAL[ch](rnd, above_solid)
    if ch in TILE_GENERATORS:
        s = TILE_GENERATORS[ch][0](rnd)
        if ch in ("R", "X") and above_ch != ch:                                        # leuchtende Oberfläche
            pygame.draw.line(s, (255, 214, 110) if ch == "R" else (214, 255, 130), (0, 0), (TW - 1, 0))
            pygame.draw.line(s, (255, 160, 60) if ch == "R" else (130, 220, 60), (0, 1), (TW - 1, 1))
        elif ch in EDGE_HL and not above_solid:
            pygame.draw.line(s, EDGE_HL[ch], (0, 0), (TW - 1, 0))
        return s
    if ch == "Z":
        return cobweb_tile("tl" if variant % 2 else "tr")
    if ch == "J":
        return chain_tile()
    if ch == "E":
        return grate_tile()
    return _empty()