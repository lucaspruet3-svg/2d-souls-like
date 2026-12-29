"""
Steuerung: Tastenbelegung (controls.json) und Startmenü mit Steuerungs-Editor

Zusammengelegt aus: controls.py, menu.py
"""

import json
from pathlib import Path

import pygame as pg


# ==================================================================================================
# ehemals controls.py
# ==================================================================================================
# Tastenbelegung: Standardwerte, Speichern/Laden (controls.json) und Eingabe-Abfrage.
#
# Die Belegung änderst du am einfachsten im Spiel über das Startmenü ("Steuerung").
# Wer Standardwerte im Code ändern will: DEFAULTS weiter unten.

SAVE_FILE = Path(__file__).resolve().parent.parent / "daten" / "controls.json"
SLOTS = 2   # pro Aktion zwei Belegungen (Taste 1, Taste 2)

# (interner Name, Anzeigename im Menü)
ACTIONS = [
    ("left", "Nach links"),
    ("right", "Nach rechts"),
    ("jump", "Springen"),
    ("down", "Ducken / Rutschen"),
    ("roll", "Rolle"),
    ("dash", "Dash"),
    ("attack", "Angriff / Sprungangriff"),
    ("heal", "Heilen (Flasche)"),
    ("interact", "Rasten am Lagerfeuer"),
    ("test_damage", "Testschaden (Debug)"),
    ("revive", "Wiederbeleben (Debug)"),
]

MENU_AREAS = [
    ("cave", "Höhle"), ("forest", "Wald"), ("swamp", "Sumpf"), ("village", "Verlassenes Dorf"),
    ("frost", "Frostpass"), ("fortress", "Festung"), ("volcano", "Feuerreich"), ("sky", "Himmelstempel"),
]

# Eine Belegung ist ("key", Tastencode) oder ("mouse", Maustaste).
DEFAULTS = {
    "left":        [("key", pg.K_a), ("key", pg.K_LEFT)],
    "right":       [("key", pg.K_d), ("key", pg.K_RIGHT)],
    "jump":        [("key", pg.K_SPACE)],
    "down":        [("key", pg.K_s), ("key", pg.K_DOWN)],   # halten = ducken, im Lauf antippen = rutschen
    "roll":        [("key", pg.K_LSHIFT)],
    "dash":        [("key", pg.K_k)],
    "attack":      [("key", pg.K_j)],                       # nochmal drücken im Angriff = 2. Schlag
    "heal":        [("key", pg.K_f)],                       # Flasche trinken
    "interact":    [("key", pg.K_e)],                       # am Lagerfeuer rasten
    "test_damage": [("key", pg.K_h)],
    "revive":      [("key", pg.K_r)],
}

# Diese Tasten sind fest vergeben und können nicht belegt werden.
RESERVED_KEYS = {pg.K_ESCAPE, pg.K_F1, pg.K_F3, pg.K_F5, pg.K_F6, pg.K_BACKSPACE, pg.K_DELETE}

# Maustasten, die belegbar sind (4/5 = Mausrad, wird bewusst ignoriert)
MOUSE_BUTTONS = {
    1: "Maus links",
    2: "Maus Mitte",
    3: "Maus rechts",
    6: "Maus Seitentaste 1",
    7: "Maus Seitentaste 2",
}

KEY_NAMES_DE = {
    "space": "Leertaste", "left shift": "Shift links", "right shift": "Shift rechts",
    "left ctrl": "Strg links", "right ctrl": "Strg rechts",
    "left alt": "Alt links", "right alt": "Alt rechts",
    "return": "Enter", "keypad enter": "Enter (Num)", "tab": "Tab",
    "up": "Pfeil hoch", "down": "Pfeil runter", "left": "Pfeil links", "right": "Pfeil rechts",
    "caps lock": "Feststelltaste",
}


def binding_name(binding) -> str:
    """Lesbarer Name einer Belegung für das Menü."""
    if not binding:
        return "-"
    kind, value = binding
    if kind == "mouse":
        return MOUSE_BUTTONS.get(value, f"Maus {value}")
    name = pg.key.name(value)
    if not name:
        return f"Taste {value}"
    if name in KEY_NAMES_DE:
        return KEY_NAMES_DE[name]
    return name.upper() if len(name) == 1 else name.capitalize()


class Bindings:
    """Speichert die Belegung: map[aktion] = [Belegung oder None, Belegung oder None]."""

    def __init__(self):
        self.map = {}
        self.reset(save=False)
        self.load()

    def reset(self, save=True):
        self.map = {}
        for action, _ in ACTIONS:
            slots = list(DEFAULTS.get(action, []))[:SLOTS]
            slots += [None] * (SLOTS - len(slots))
            self.map[action] = slots
        if save:
            self.save()

    def load(self):
        if not SAVE_FILE.exists():
            return
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            for action, _ in ACTIONS:
                if action not in data:
                    continue
                slots = []
                for item in data[action][:SLOTS]:
                    ok = (isinstance(item, list) and len(item) == 2
                          and item[0] in ("key", "mouse") and isinstance(item[1], int))
                    slots.append((item[0], item[1]) if ok else None)
                slots += [None] * (SLOTS - len(slots))
                self.map[action] = slots
        except (ValueError, OSError, TypeError, AttributeError) as err:
            print("controls.json konnte nicht gelesen werden, Standard wird verwendet:", err)
            self.reset(save=False)

    def save(self):
        data = {a: [list(b) if b else None for b in slots] for a, slots in self.map.items()}
        try:
            SAVE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as err:
            print("controls.json konnte nicht gespeichert werden:", err)

    def get(self, action):
        return [b for b in self.map.get(action, []) if b]

    def set(self, action, slot, binding):
        """Belegt einen Slot. Ist die Taste schon anderswo vergeben, wird sie dort entfernt.
        Rückgabe: Anzeigename der Aktion, der die Taste weggenommen wurde (oder None)."""
        names = dict(ACTIONS)
        lost = None
        for other, slots in self.map.items():
            for i, current in enumerate(slots):
                if current == binding and (other, i) != (action, slot):
                    slots[i] = None
                    if other != action:
                        lost = names[other]
        self.map[action][slot] = binding
        self.save()
        return lost

    def clear(self, action, slot):
        self.map[action][slot] = None
        self.save()


class Input:
    """Fragt Aktionen ab, egal ob sie auf Tastatur oder Maus liegen."""

    def __init__(self, bindings: Bindings):
        self.bindings = bindings
        self.pressed = set()       # in diesem Frame neu gedrückt
        self.mouse_held = set()    # aktuell gehaltene Maustasten

    def reset(self):
        self.pressed.clear()
        self.mouse_held.clear()

    def new_frame(self):
        self.pressed.clear()

    def process_event(self, e):
        if e.type == pg.KEYDOWN:
            self.pressed.add(("key", e.key))
        elif e.type == pg.MOUSEBUTTONDOWN:
            self.pressed.add(("mouse", e.button))
            self.mouse_held.add(("mouse", e.button))
        elif e.type == pg.MOUSEBUTTONUP:
            self.mouse_held.discard(("mouse", e.button))

    def held(self, action) -> bool:
        """Wird die Aktion gerade gehalten?"""
        keys = pg.key.get_pressed()
        for kind, value in self.bindings.get(action):
            if kind == "key":
                if keys[value]:
                    return True
            elif ("mouse", value) in self.mouse_held:
                return True
        return False

    def tapped(self, action) -> bool:
        """Wurde die Aktion in diesem Frame neu gedrückt?"""
        return any(b in self.pressed for b in self.bindings.get(action))


# ==================================================================================================
# ehemals menu.py
# ==================================================================================================
# Startmenü + Steuerungs-Editor.
#
# Bedienung im Menü:
#     Pfeiltasten + Enter oder Maus (Klick)
# Im Steuerungs-Editor:
#     Enter / Klick       Belegung ändern, danach Taste oder Maustaste drücken
#     Entf / Rechtsklick  Belegung leeren
#     Esc                 abbrechen / zurück

TITLE = "SOULS-LIKE PLATFORMER"      # <- hier deinen Spielnamen eintragen

BG = (18, 20, 28)
TEXT = (222, 222, 228)
DIM = (125, 130, 150)
GOLD = (235, 195, 90)
BOX = (38, 42, 58)
BOX_HOT = (58, 64, 90)


class Menu:
    def __init__(self, bindings, size):
        self.b = bindings
        self.w, self.h = size
        self.in_game = False          # True: Menü wurde aus dem laufenden Spiel geöffnet
        self.screen = "main"          # "main", "areas" oder "controls"
        self.sel = 0                  # Auswahl im Hauptmenü
        self.area_sel = 0
        self.csel = [0, 0]            # Auswahl im Editor: [Zeile, Spalte]
        self.capture = None           # (aktion, slot), solange auf eine Taste gewartet wird
        self.message = ""

        self.f_title = pg.font.Font(None, 84)
        self.f_head = pg.font.Font(None, 64)
        self.f_big = pg.font.Font(None, 46)
        self.f_mid = pg.font.Font(None, 34)
        self.f_small = pg.font.Font(None, 26)
        self.haze_size = max(100, round(self.h * .14))
        self.menu_haze = pg.Surface((self.haze_size * 2, self.haze_size * 2), pg.SRCALPHA)
        pg.draw.circle(self.menu_haze, (185, 87, 30, 22), (self.haze_size, self.haze_size), self.haze_size)
        pg.draw.circle(self.menu_haze, (255, 142, 53, 38), (self.haze_size, self.haze_size), round(self.haze_size * .32))
        self._layout()

    # ------------------------------------------------------------ Layout
    def _layout(self):
        cx = self.w // 2
        self.main_rects = []
        menu_x = round(self.w * 0.12)
        menu_y = round(self.h * 0.38)
        menu_w = min(560, round(self.w * 0.34))
        for i in range(4):
            r = pg.Rect(menu_x, menu_y + i * 88, menu_w, 70)
            self.main_rects.append(r)

        card_w, card_h = min(520, round(self.w * .30)), 88
        gap_x, gap_y = 32, 24
        start_x, start_y = (self.w - (card_w * 2 + gap_x)) // 2, round(self.h * .29)
        self.area_rects = [pg.Rect(start_x + (i % 2) * (card_w + gap_x),
                                   start_y + (i // 2) * (card_h + gap_y), card_w, card_h)
                           for i in range(len(MENU_AREAS))]
        self.area_back_rect = pg.Rect(0, 0, 260, 58)
        self.area_back_rect.center = (self.w // 2, round(self.h * .91))

        n = len(ACTIONS)
        self.top, self.row_h = 138, 38
        self.label_x = cx - 480
        self.cell_rects = {}
        for r in range(n):
            y = self.top + r * self.row_h
            self.cell_rects[(r, 0)] = pg.Rect(cx - 90, y, 270, 32)
            self.cell_rects[(r, 1)] = pg.Rect(cx + 200, y, 270, 32)
        y = self.top + n * self.row_h + 26
        self.reset_rect = pg.Rect(0, 0, 420, 48)
        self.reset_rect.midtop = (cx - 220, y)
        self.back_rect = pg.Rect(0, 0, 300, 48)
        self.back_rect.midtop = (cx + 260, y)

    def _hit(self, pos):
        n = len(ACTIONS)
        for key, rect in self.cell_rects.items():
            if rect.collidepoint(pos):
                return key
        if self.reset_rect.collidepoint(pos):
            return (n, 0)
        if self.back_rect.collidepoint(pos):
            return (n + 1, 0)
        return None

    # ------------------------------------------------------------ Events
    def handle_event(self, e):
        """Gibt 'play', 'area:<id>', 'quit' oder None zurück."""
        if self.capture:
            self._capture_event(e)
            return None
        if self.screen == "main":
            return self._main_event(e)
        if self.screen == "areas":
            return self._areas_event(e)
        self._controls_event(e)
        return None

    def _main_items(self):
        return [("Fortsetzen" if self.in_game else "Spiel starten", "play"),
                ("Bereiche spielen", "areas"),
                ("Steuerung", "controls"),
                ("Beenden", "quit")]

    def _activate_main(self, action):
        if action == "areas":
            self.screen = "areas"
            self.area_sel = 0
            return None
        if action == "controls":
            self.screen = "controls"
            self.csel = [0, 0]
            self.message = ""
            return None
        return action          # "play" oder "quit"

    def _areas_event(self, e):
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                self.screen = "main"
            elif e.key == pg.K_LEFT:
                self.area_sel = (self.area_sel // 2) * 2 + (1 - self.area_sel % 2)
            elif e.key == pg.K_RIGHT:
                self.area_sel = (self.area_sel // 2) * 2 + (1 - self.area_sel % 2)
            elif e.key == pg.K_UP:
                self.area_sel = (self.area_sel - 2) % len(MENU_AREAS)
            elif e.key == pg.K_DOWN:
                self.area_sel = (self.area_sel + 2) % len(MENU_AREAS)
            elif e.key in (pg.K_RETURN, pg.K_KP_ENTER):
                return "area:" + MENU_AREAS[self.area_sel][0]
        elif e.type == pg.MOUSEMOTION:
            for i, rect in enumerate(self.area_rects):
                if rect.collidepoint(e.pos):
                    self.area_sel = i
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            if self.area_back_rect.collidepoint(e.pos):
                self.screen = "main"
            else:
                for i, rect in enumerate(self.area_rects):
                    if rect.collidepoint(e.pos):
                        self.area_sel = i
                        return "area:" + MENU_AREAS[i][0]
        return None

    def _main_event(self, e):
        items = self._main_items()
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_UP:
                self.sel = (self.sel - 1) % len(items)
            elif e.key == pg.K_DOWN:
                self.sel = (self.sel + 1) % len(items)
            elif e.key in (pg.K_RETURN, pg.K_KP_ENTER):
                return self._activate_main(items[self.sel][1])
            elif e.key == pg.K_ESCAPE and self.in_game:
                return "play"
        elif e.type == pg.MOUSEMOTION:
            for i, r in enumerate(self.main_rects):
                if r.collidepoint(e.pos):
                    self.sel = i
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.main_rects):
                if r.collidepoint(e.pos):
                    self.sel = i
                    return self._activate_main(items[i][1])
        return None

    def _controls_event(self, e):
        n = len(ACTIONS)
        if e.type == pg.KEYDOWN:
            r, c = self.csel
            if e.key == pg.K_ESCAPE:
                self.screen = "main"
                self.message = ""
            elif e.key == pg.K_UP:
                self.csel[0] = (r - 1) % (n + 2)
            elif e.key == pg.K_DOWN:
                self.csel[0] = (r + 1) % (n + 2)
            elif e.key in (pg.K_LEFT, pg.K_RIGHT) and r < n:
                self.csel[1] = 1 - c
            elif e.key in (pg.K_RETURN, pg.K_KP_ENTER):
                self._activate_cell(r, c)
            elif e.key in (pg.K_DELETE, pg.K_BACKSPACE) and r < n:
                self.b.clear(ACTIONS[r][0], c)
                self.message = ""
        elif e.type == pg.MOUSEMOTION:
            hit = self._hit(e.pos)
            if hit:
                self.csel = list(hit)
        elif e.type == pg.MOUSEBUTTONDOWN:
            hit = self._hit(e.pos)
            if hit:
                self.csel = list(hit)
                if e.button == 1:
                    self._activate_cell(*hit)
                elif e.button == 3 and hit[0] < n:
                    self.b.clear(ACTIONS[hit[0]][0], hit[1])
                    self.message = ""

    def _activate_cell(self, r, c):
        n = len(ACTIONS)
        if r < n:
            self.capture = (ACTIONS[r][0], c)
            self.message = "Taste oder Maustaste drücken   (Esc = abbrechen, Entf = leeren)"
        elif r == n:
            self.b.reset()
            self.message = "Standardbelegung wiederhergestellt."
        else:
            self.screen = "main"
            self.message = ""

    def _capture_event(self, e):
        """Wartet auf die neue Taste / Maustaste."""
        action, slot = self.capture
        binding = None
        if e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                self.capture = None
                self.message = ""
                return
            if e.key in (pg.K_BACKSPACE, pg.K_DELETE):
                self.b.clear(action, slot)
                self.capture = None
                self.message = ""
                return
            if e.key in RESERVED_KEYS:
                self.message = "Diese Taste ist reserviert, bitte eine andere wählen."
                return
            binding = ("key", e.key)
        elif e.type == pg.MOUSEBUTTONDOWN and e.button in MOUSE_BUTTONS:
            binding = ("mouse", e.button)

        if binding:
            lost = self.b.set(action, slot, binding)
            self.capture = None
            self.message = f'Vorher bei "{lost}" belegt, dort entfernt.' if lost else ""

    # ------------------------------------------------------------ Zeichnen
    def _text(self, surf, font, text, color, **anchor):
        img = font.render(text, True, color)
        surf.blit(img, img.get_rect(**anchor))

    def _button(self, surf, rect, label, selected):
        pg.draw.rect(surf, BOX_HOT if selected else BOX, rect, border_radius=8)
        pg.draw.rect(surf, GOLD if selected else DIM, rect, 2, border_radius=8)
        self._text(surf, self.f_mid, label, GOLD if selected else TEXT, center=rect.center)

    def draw(self, surf):
        surf.fill(BG)
        if self.screen == "main":
            self._draw_main(surf)
        elif self.screen == "areas":
            self._draw_areas(surf)
        else:
            self._draw_controls(surf)

    def _draw_main(self, surf, area_select=False):
        # Horizontale Schichten halten den Hintergrund ruhig hinter dem Menü.
        for i in range(28):
            shade = i / 27
            color = (round(9 + shade * 13), round(12 + shade * 14), round(19 + shade * 16))
            y0 = i * self.h // 28
            y1 = (i + 1) * self.h // 28
            pg.draw.rect(surf, color, (0, y0, self.w, max(1, y1 - y0)))

        # Ferne Berge und die dunkle Silhouette einer zerfallenen Festung.
        horizon = round(self.h * 0.73)
        pg.draw.polygon(surf, (20, 25, 32), [(0, horizon), (round(self.w * .13), round(self.h * .53)),
                         (round(self.w * .25), round(self.h * .69)), (round(self.w * .40), round(self.h * .48)),
                         (round(self.w * .54), round(self.h * .70)), (round(self.w * .72), round(self.h * .50)),
                         (round(self.w * .88), round(self.h * .68)), (self.w, round(self.h * .55)), (self.w, self.h), (0, self.h)])
        pg.draw.polygon(surf, (13, 17, 23), [(0, round(self.h * .82)), (round(self.w * .23), round(self.h * .75)),
                         (round(self.w * .38), round(self.h * .81)), (round(self.w * .57), round(self.h * .72)),
                         (round(self.w * .78), round(self.h * .79)), (self.w, round(self.h * .70)), (self.w, self.h), (0, self.h)])
        tower_x = round(self.w * .77)
        pg.draw.rect(surf, (9, 12, 17), (tower_x, round(self.h * .35), round(self.w * .08), round(self.h * .48)))
        pg.draw.polygon(surf, (9, 12, 17), [(tower_x - 18, round(self.h * .36)),
                         (tower_x + round(self.w * .04), round(self.h * .25)),
                         (tower_x + round(self.w * .08) + 18, round(self.h * .36))])
        for wx in (tower_x + 45, tower_x + round(self.w * .055)):
            pg.draw.rect(surf, (112, 62, 32), (wx, round(self.h * .47), 12, 36))

        # Haze and a small ember glow anchor the artwork on the right.
        glow_x, glow_y = round(self.w * .79), round(self.h * .78)
        surf.blit(self.menu_haze, (glow_x - self.haze_size, glow_y - self.haze_size))
        pg.draw.polygon(surf, (39, 28, 22), [(glow_x - 30, glow_y + 26), (glow_x - 18, glow_y + 5),
                         (glow_x, glow_y - 4), (glow_x + 20, glow_y + 8), (glow_x + 31, glow_y + 26)])
        pg.draw.polygon(surf, (232, 116, 42), [(glow_x - 16, glow_y + 13), (glow_x - 8, glow_y - 8),
                         (glow_x + 1, glow_y + 4), (glow_x + 10, glow_y - 13),
                         (glow_x + 18, glow_y + 13)])
        pg.draw.polygon(surf, (255, 208, 112), [(glow_x - 5, glow_y + 10), (glow_x + 1, glow_y - 4),
                         (glow_x + 7, glow_y + 10)])

        if area_select:
            shade = pg.Surface((self.w, self.h), pg.SRCALPHA)
            shade.fill((5, 7, 11, 138))
            surf.blit(shade, (0, 0))
            self._text(surf, self.f_title, "BEREICH WÄHLEN", GOLD,
                       center=(self.w // 2, round(self.h * .15)))
            self._text(surf, self.f_small, "WÄHLE, WO DEINE REISE BEGINNT", DIM,
                       center=(self.w // 2, round(self.h * .21)))
            for i, (rect, (_, label)) in enumerate(zip(self.area_rects, MENU_AREAS)):
                selected = i == self.area_sel
                pg.draw.rect(surf, (25, 28, 35), rect, border_radius=5)
                pg.draw.rect(surf, GOLD if selected else (74, 76, 80), rect,
                             2 if selected else 1, border_radius=5)
                if selected:
                    pg.draw.rect(surf, GOLD, (rect.left, rect.top + 10, 4, rect.height - 20))
                self._text(surf, self.f_small, f"{i + 1:02d}", DIM,
                           midleft=(rect.left + 24, rect.centery))
                self._text(surf, self.f_mid, label, GOLD if selected else TEXT,
                           midleft=(rect.left + 72, rect.centery))
            self._button(surf, self.area_back_rect, "Zurück", False)
            self._text(surf, self.f_small, "PFEILTASTEN + ENTER ODER MAUS", DIM,
                       midbottom=(self.w // 2, self.h - 18))
            return

        cx = round(self.w * .12)
        title_y = round(self.h * .20)
        pg.draw.line(surf, (150, 100, 54), (cx, title_y - 46), (cx + 96, title_y - 46), 2)
        self._text(surf, self.f_small, "EINE REISE DURCH VERLORENE REICHE", DIM,
                   midleft=(cx, title_y - 24))
        self._text(surf, self.f_title, TITLE, GOLD, midleft=(cx, title_y + 42))
        pg.draw.line(surf, (80, 68, 54), (cx, title_y + 91), (cx + 530, title_y + 91), 1)
        for i, (rect, (label, _)) in enumerate(zip(self.main_rects, self._main_items())):
            selected = i == self.sel
            pg.draw.rect(surf, (24, 27, 34), rect, border_radius=4)
            pg.draw.rect(surf, GOLD if selected else (65, 68, 75), rect, 2 if selected else 1, border_radius=4)
            if selected:
                pg.draw.rect(surf, GOLD, (rect.left, rect.top + 10, 4, rect.height - 20))
                self._text(surf, self.f_mid, "›", GOLD, midleft=(rect.left + 24, rect.centery))
            self._text(surf, self.f_mid, label, GOLD if selected else (205, 205, 207),
                       midleft=(rect.left + 54, rect.centery))
            self._text(surf, self.f_small, f"{i + 1:02d}", DIM,
                       midright=(rect.right - 20, rect.centery))
        self._text(surf, self.f_small, "PFEILTASTEN  ·  ENTER  ·  MAUS", (151, 151, 154),
                   midleft=(cx, self.h - 38))
        self._text(surf, self.f_small, "DIE WELT VERGISST NICHT", (111, 111, 119),
                   midright=(self.w - 48, self.h - 30))

    def _draw_areas(self, surf):
        self._draw_main(surf, area_select=True)

    def _draw_controls(self, surf):
        cx = self.w // 2
        n = len(ACTIONS)
        self._text(surf, self.f_head, "Steuerung", GOLD, center=(cx, 70))
        hy = self.top - 22
        self._text(surf, self.f_small, "Aktion", DIM, midleft=(self.label_x, hy))
        self._text(surf, self.f_small, "Taste 1", DIM, center=(self.cell_rects[(0, 0)].centerx, hy))
        self._text(surf, self.f_small, "Taste 2", DIM, center=(self.cell_rects[(0, 1)].centerx, hy))

        for r, (action, label) in enumerate(ACTIONS):
            y = self.top + r * self.row_h + 16
            self._text(surf, self.f_mid, label, TEXT, midleft=(self.label_x, y))
            for c in (0, 1):
                rect = self.cell_rects[(r, c)]
                selected = self.csel == [r, c]
                waiting = self.capture == (action, c)
                pg.draw.rect(surf, BOX_HOT if (selected or waiting) else BOX, rect, border_radius=6)
                pg.draw.rect(surf, GOLD if (selected or waiting) else DIM, rect, 2, border_radius=6)
                if waiting:
                    self._text(surf, self.f_small, "Taste drücken...", GOLD, center=rect.center)
                else:
                    binding = self.b.map[action][c]
                    self._text(surf, self.f_small, binding_name(binding),
                               TEXT if binding else DIM, center=rect.center)

        self._button(surf, self.reset_rect, "Standard wiederherstellen", self.csel[0] == n)
        self._button(surf, self.back_rect, "Zurück", self.csel[0] == n + 1)

        if self.message:
            self._text(surf, self.f_small, self.message, GOLD,
                       center=(cx, self.back_rect.bottom + 40))
        self._text(surf, self.f_small,
                   "Enter / Klick: ändern     Entf / Rechtsklick: leeren     Esc: zurück",
                   DIM, midbottom=(cx, self.h - 24))
