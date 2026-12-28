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
        self.screen = "main"          # "main" oder "controls"
        self.sel = 0                  # Auswahl im Hauptmenü
        self.csel = [0, 0]            # Auswahl im Editor: [Zeile, Spalte]
        self.capture = None           # (aktion, slot), solange auf eine Taste gewartet wird
        self.message = ""

        self.f_title = pg.font.Font(None, 84)
        self.f_head = pg.font.Font(None, 64)
        self.f_big = pg.font.Font(None, 46)
        self.f_mid = pg.font.Font(None, 34)
        self.f_small = pg.font.Font(None, 26)
        self._layout()

    # ------------------------------------------------------------ Layout
    def _layout(self):
        cx = self.w // 2
        self.main_rects = []
        for i in range(4):
            r = pg.Rect(0, 0, 460, 66)
            r.center = (cx, 340 + i * 90)
            self.main_rects.append(r)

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
        """Gibt 'play', 'custom', 'quit' oder None zurück."""
        if self.capture:
            self._capture_event(e)
            return None
        if self.screen == "main":
            return self._main_event(e)
        self._controls_event(e)
        return None

    def _main_items(self):
        return [("Fortsetzen" if self.in_game else "Spiel starten", "play"),
                ("Eigenes Level", "custom"),
                ("Steuerung", "controls"),
                ("Beenden", "quit")]

    def _activate_main(self, action):
        if action == "controls":
            self.screen = "controls"
            self.csel = [0, 0]
            self.message = ""
            return None
        return action          # "play", "custom" oder "quit"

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
        else:
            self._draw_controls(surf)

    def _draw_main(self, surf):
        cx = self.w // 2
        self._text(surf, self.f_title, TITLE, GOLD, center=(cx, 170))
        for i, (rect, (label, _)) in enumerate(zip(self.main_rects, self._main_items())):
            pg.draw.rect(surf, BOX_HOT if i == self.sel else BOX, rect, border_radius=10)
            pg.draw.rect(surf, GOLD if i == self.sel else DIM, rect, 2, border_radius=10)
            self._text(surf, self.f_big, label, GOLD if i == self.sel else TEXT, center=rect.center)
        self._text(surf, self.f_small, "Pfeiltasten + Enter oder Maus",
                   DIM, midbottom=(cx, self.h - 30))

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
