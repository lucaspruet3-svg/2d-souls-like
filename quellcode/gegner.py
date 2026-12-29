"""
Gegner: Gegner 2 (Spritesheets), Gegner 1 (GIFs), Werwolf

Zusammengelegt aus: enemy2.py, enemy.py, werewolf.py
"""

import os
import random
import re
import sys
from pathlib import Path

import pygame

from .animation import AnimData, Animator, DEFAULT_FRAME_MS, load_gif

POISE_RESET = 180          # Frames ohne Treffer, bis die Haltung wieder voll ist
FLASH_FRAMES = 6           # so lange blitzt ein getroffener Gegner auf


def _flashed(img, frames):
    if frames <= 0:
        return img
    img = img.copy()
    img.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_ADD)
    return img


# ==================================================================================================
# ehemals enemy2.py
# ==================================================================================================
# Gegner 2: patrouilliert (Walk), verfolgt dich (Run), schlägt zu (Attack_1 -> Attack_2),
# stürmt aus der Distanz an (Run+Attack), blockt manchmal deine Schläge (Block),
# wird getroffen (Hurt), fällt (Fall) und stirbt (Dead).
#
# WOHIN MIT DEN DATEIEN
#     assets/enemy2/      (oder assets/enemy_2/, assets/gegner2/)
#     Dort je Aktion EINE Datei oder EIN Ordner. Die Namen werden erkannt, Groß-/Kleinschreibung
#     und Sonderzeichen sind egal:
#         Idle, Walk, Run, Run+Attack, Attack_1, Attack_2, Block, Hurt, Dead, Fall
#     Pflicht sind Idle, Run, Attack_1, Hurt, Dead. Fehlt etwas anderes, wird ersetzt:
#         Walk -> Run, Attack_2 / Run+Attack -> Attack_1 (nur Kombo/Sturmangriff entfallen),
#         Fall -> Idle, Block fehlt -> der Gegner blockt nie.
#     Erlaubte Formate je Aktion
#         * PNG/JPG/WEBP-Spritesheet: alle Frames nebeneinander in einer Zeile (oder untereinander).
#           Frames sind quadratisch (Breite = Höhe)? Dann wird die Anzahl automatisch erkannt.
#           Sonst unten ENEMY2_FRAME_WIDTH eintragen.
#         * animiertes GIF
#         * Ordner mit Einzelbildern (Attack_1/1.png, 2.png, ...), nach Zahlen sortiert

try:
    from .animation import ENEMY2_FRAME_MS
except ImportError:
    ENEMY2_FRAME_MS = {}

# ----------------------------------------------------------------- Einstellungen
ENEMY2_DIRS = ("assets/enemy2", "assets/enemy_2", "assets/gegner2")
IMG_EXT = (".png", ".gif", ".jpg", ".jpeg", ".webp", ".bmp")

ENEMY2_FRAME_WIDTH = None       # Breite EINES Frames in Pixeln, falls die Frames nicht quadratisch sind
ENEMY2_SCALE = 1.0              # Bilder vergrößern/verkleinern (z. B. 0.5 oder 2.0)
ENEMY2_FACES_RIGHT = True       # False, wenn der Gegner in deinen Bildern nach LINKS schaut
ENEMY2_HITBOX = None            # (Breite, Höhe) oder None = automatisch aus dem Bild
ENEMY2_REACH = None             # Länge der Trefferbox vor ihm oder None = automatisch
ENEMY2_AUTO_CENTER = True       # Figur im Bild automatisch auf die Hitbox zentrieren
ENEMY2_FOOT_OFFSET = 0          # Feinjustierung der Füße in Pixeln (+ = Sprite nach unten)

ENEMY2_HP = 90
ENEMY2_WALK_SPEED = 0.6
ENEMY2_RUN_SPEED = 1.6
ENEMY2_RUN_ATTACK_SPEED = 2.8
ENEMY2_AGGRO_RANGE = 240        # ab hier bemerkt er dich
ENEMY2_ATTACK_RANGE = 52        # ab hier schlägt er zu
ENEMY2_RUN_ATTACK_RANGE = (90, 200)   # in diesem Abstand kann er anstürmen
ENEMY2_COOLDOWN = 50            # Frames Pause nach einem Angriff
ENEMY2_COMBO_CHANCE = 0.5       # Chance auf Attack_2 nach Attack_1
ENEMY2_RUN_ATTACK_CHANCE = 0.025   # Chance pro Frame, im passenden Abstand anzustürmen
ENEMY2_BLOCK_CHANCE = 0.5       # Chance, einen Schlag von dir zu blocken
ENEMY2_BLOCK_FRAMES = 45
ENEMY2_PATROL_RANGE = 70        # so weit läuft er um seinen Startpunkt

# window = Teil der Animation (0..1), in dem der Schlag trifft; move = Tempo während des Schlags
ATTACKS = {
    "attack1":   {"window": (0.35, 0.65), "damage": 15, "move": 0.0},
    "attack2":   {"window": (0.35, 0.70), "damage": 25, "move": 0.0},
    "runattack": {"window": (0.30, 0.80), "damage": 20, "move": ENEMY2_RUN_ATTACK_SPEED},
}
DEFAULT_MS = {"idle": 120, "walk": 100, "run": 80, "runattack": 70, "attack1": 70, "attack2": 80,
              "block": 90, "hurt": 80, "dead": 100, "fall": 100}
REQUIRED = ("idle", "run", "attack1", "hurt", "dead")
KNOWN = set(DEFAULT_MS)

ENEMY2_GRAVITY = 0.5
ENEMY2_MAX_FALL = 12


# ----------------------------------------------------------------- Dateien finden + laden
class AnimSet(dict):
    """Wörterbuch Aktion -> AnimData. .real = Aktionen, für die es wirklich Bilder gibt."""
    real = frozenset()


def _norm(name: str) -> str:
    """'Run+Attack.png' -> 'runattack', 'Attack_1' -> 'attack1', 'Death' -> 'dead'"""
    n = name.lower()
    changed = True
    while changed:                                   # auch doppelte Endungen (xyz.png.png)
        changed = False
        for ext in IMG_EXT:
            if n.endswith(ext):
                n = n[:-len(ext)]
                changed = True
    n = re.sub(r"[^a-z0-9]", "", n)
    return {"death": "dead", "die": "dead", "hit": "hurt", "damage": "hurt", "attack": "attack1",
            "runningattack": "runattack", "attackrun": "runattack", "runandattack": "runattack"}.get(n, n)


def _natural(p: Path):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name.lower())]


def _is_enemy2_pack(names):
    return {"attack1", "attack2", "dead", "idle"} <= names and "attack3" not in names and "jump" not in names


def _find_dir(dirs, match):
    for d in dirs:
        if Path(d).is_dir():
            return Path(d)
    if Path("assets").is_dir():                      # sonst irgendwo unter assets danach suchen
        for dirpath, subdirs, files in os.walk("assets"):
            if match({_norm(f) for f in files} | {_norm(d) for d in subdirs}):
                return Path(dirpath)
    return None


def _image(path):
    return pygame.image.load(str(path)).convert_alpha()


def _split_sheet(sheet, frame_width=None):
    """frame_width: None = Einstellung ENEMY2_FRAME_WIDTH, 0 = automatisch, sonst feste Breite."""
    fwid = ENEMY2_FRAME_WIDTH if frame_width is None else frame_width
    w, h = sheet.get_width(), sheet.get_height()
    horizontal = True
    if fwid:
        fw = min(fwid, w)
        n, fh = max(1, w // fw), h
    elif w >= h:
        n = max(1, round(w / h))
        fw, fh = w // n, h
    else:                                            # senkrechter Streifen
        horizontal = False
        n = max(1, round(h / w))
        fw, fh = w, h // n
    frames = []
    for i in range(n):
        r = pygame.Rect(i * fw, 0, fw, fh) if horizontal else pygame.Rect(0, i * fh, fw, fh)
        frames.append(sheet.subsurface(r).copy())
    return frames


def _load_action(path: Path, frame_width=None, scale=None):
    if path.is_dir():
        files = sorted((p for p in path.iterdir() if p.suffix.lower() in IMG_EXT), key=_natural)
        frames = [_image(p) for p in files]
    elif path.suffix.lower() == ".gif":
        frames = load_gif(path, 100).frames
        if len(frames) == 1:                         # statisches GIF = Spritesheet
            frames = _split_sheet(frames[0], frame_width)
    else:
        frames = _split_sheet(_image(path), frame_width)
    scale = ENEMY2_SCALE if scale is None else scale
    if scale != 1.0:
        frames = [pygame.transform.scale(f, (max(1, round(f.get_width() * scale)),
                                              max(1, round(f.get_height() * scale)))) for f in frames]
    return frames


def load_pack(label, dirs, match, required, known, ms_table, fallbacks,
              frame_width=None, scale=None, missing_text="", width_hint=""):
    """Lädt einen Gegner aus einem Ordner (Sheets/GIF/Ordner je Aktion). None, wenn nichts gefunden wurde."""
    d = _find_dir(dirs, match)
    if d is None:
        print(f"{label}: keine Dateien gefunden (erwartet in {dirs[0]}/) {missing_text}")
        return None
    found = {}
    for p in sorted(d.iterdir()):
        if p.is_dir() or p.suffix.lower() in IMG_EXT:
            key = _norm(p.name)
            if key in known and key not in found:
                found[key] = p
    missing = [k for k in required if k not in found]
    if missing:
        sys.exit(f"{label}: Pflicht-Animationen fehlen: {missing}\n"
                 f"Gefunden in '{d}': {sorted(found)} (Dateien: {sorted(p.name for p in d.iterdir())})")
    anims = AnimSet()
    for key, p in found.items():
        frames = _load_action(p, frame_width, scale)
        if not frames:
            sys.exit(f"{label}: '{p.name}' enthält keine Bilder.")
        anims[key] = AnimData(frames, [ms_table.get(key, DEFAULT_FRAME_MS)] * len(frames))
        print(f"  {label} - {key:9s}: {len(frames):2d} Frames à {frames[0].get_width()}x{frames[0].get_height()}"
              f"  <- {p.name}")
    anims.real = frozenset(found)
    for key, fallback in fallbacks:
        anims.setdefault(key, anims[fallback])
    print(f"{label} geladen aus '{d}'. (Stimmt die Frame-Anzahl nicht? -> {width_hint})")
    return anims


def load_enemy2_animations():
    """Lädt Gegner 2. Gibt None zurück, wenn keine Dateien vorhanden sind (dann nimmt das Spiel Gegner 1)."""
    return load_pack("Gegner 2", ENEMY2_DIRS, _is_enemy2_pack, REQUIRED, KNOWN, {**DEFAULT_MS, **ENEMY2_FRAME_MS},
                     (("walk", "run"), ("attack2", "attack1"), ("runattack", "attack1"), ("fall", "idle")),
                     missing_text="-> an diesen Stellen erscheint Gegner 1.",
                     width_hint="ENEMY2_FRAME_WIDTH in enemy2.py")


# ----------------------------------------------------------------- Gegner 2
class Enemy2:
    """
    Zustände: idle (patrouillieren/stehen) | chase | attack | block | hurt | dead
    Gleiche Schnittstelle wie enemy.Enemy: update, take_hit, respawn, draw, rect, state, hp, anim.
    """

    # Einstellungen als Klassenattribute, damit Unterklassen (Werwolf) sie überschreiben können
    FACES_RIGHT = ENEMY2_FACES_RIGHT
    HITBOX = ENEMY2_HITBOX
    REACH = ENEMY2_REACH
    AUTO_CENTER = ENEMY2_AUTO_CENTER
    FOOT_OFFSET = ENEMY2_FOOT_OFFSET
    MAX_HP = ENEMY2_HP
    MAX_POISE = 40                          # so viel Schaden hält er aus, ohne zu zucken
    SOULS = 100
    ATTACKS = ATTACKS
    CHAIN = {"attack1": "attack2"}         # welcher Schlag auf welchen folgen kann
    COMBO_CHANCE = None                    # None = ENEMY2_COMBO_CHANCE
    ATTACK_RANGE = ENEMY2_ATTACK_RANGE
    COOLDOWN = ENEMY2_COOLDOWN
    PATROL_RANGE = ENEMY2_PATROL_RANGE
    WALK_SPEED = ENEMY2_WALK_SPEED

    def __init__(self, x, y, anims):
        self.anims = anims
        self.spawn = (x, y)
        self.anim = Animator(anims)
        real = getattr(anims, "real", frozenset(anims))
        self.has_block = "block" in real
        self.has_runattack = "runattack" in real
        self.has_combo = "attack2" in real
        self.real = real

        frame = anims["idle"].frames[0]
        box = frame.get_bounding_rect()
        if box.width == 0 or box.height == 0:
            box = frame.get_rect()
        hw, hh = self.HITBOX or (max(20, round(box.width * 0.5)), max(36, box.height))
        self.rect = pygame.Rect(0, 0, hw, hh)
        self.foot_offset = self.FOOT_OFFSET + frame.get_height() - box.bottom
        self.center_dx = (box.centerx - frame.get_width() / 2) if self.AUTO_CENTER else 0
        self.reach = self.REACH or max(36, min(90, round(box.width * 0.55)))
        self.rnd = random.Random(x * 31 + y)
        self.respawn()

    def respawn(self):
        self.rect.midbottom = self.spawn
        self.fx, self.fy = float(self.rect.x), float(self.rect.y)
        self.vx = self.vy = 0.0
        self.facing = -1
        self.on_ground = False
        self.hp = self.MAX_HP
        self.poise, self.poise_timer, self.flash = self.MAX_POISE, 0, 0
        self.state = "idle"
        self.attack_key = "attack1"
        self.hit_done = False
        self.cooldown = 0
        self.block_timer = 0
        self.block_cd = 0
        self.block_planned = False
        self.prev_player_attack = False
        self.patrol_dir = -1
        self.pause = self.rnd.randint(0, 120)
        self.anim.play("idle", restart=True)

    # ---- Hilfen
    def _ground_ahead(self, solids):
        if not self.on_ground:
            return True
        x = self.rect.right + 2 if self.facing > 0 else self.rect.left - 4
        probe = pygame.Rect(x, self.rect.bottom + 1, 2, 8)
        return any(probe.colliderect(s) for s in solids)

    def _wall_ahead(self, solids):
        x = self.rect.right if self.facing > 0 else self.rect.left - 2
        probe = pygame.Rect(x, self.rect.top + 4, 2, max(1, self.rect.height - 8))
        return any(probe.colliderect(s) for s in solids)

    def attack_rect(self):
        reach = self.reach + (14 if self.attack_key == "runattack" else 0)
        x = self.rect.right if self.facing > 0 else self.rect.left - reach
        return pygame.Rect(x, self.rect.top + 4, reach, max(1, self.rect.height - 8))

    def _start_attack(self, key):
        self.state = "attack"
        self.attack_key = key
        self.hit_done = False
        self.anim.play(key, loop=False, restart=True)

    # ---- Kampf: getroffen werden
    def take_hit(self, damage, direction):
        """direction = Richtung des Schlags (+1 nach rechts). Rückgabe: 'blocked', 'hit', 'dead' oder None."""
        if self.state == "dead":
            return None
        if self.state == "block" and direction == -self.facing:
            self.anim.play("block", loop=False, restart=True)
            self.block_timer = max(self.block_timer, ENEMY2_BLOCK_FRAMES // 2)
            self.vx = direction * 0.8
            return "blocked"
        self.hp -= damage
        self.block_timer = 0
        if self.hp <= 0:
            self.hp = 0
            self.state = "dead"
            self.vx = 0
            self.anim.play("dead", loop=False, restart=True)
            return "dead"
        self.flash = FLASH_FRAMES
        self.poise -= damage
        self.poise_timer = POISE_RESET
        if self.poise > 0:                       # Haltung hält: Schaden ja, Unterbrechung nein
            return "hit"
        self.poise = self.MAX_POISE
        self.state = "hurt"
        self.vx = direction * 2.0
        self.anim.play("hurt", loop=False, restart=True)
        return "hit"

    def als_besiegt(self):
        """Aus dem Spielstand: liegt schon tot da."""
        self.hp, self.vx, self.state = 0, 0, "dead"
        self.anim.play("dead", loop=False, restart=True)
        self.anim.update(10**6)

    # ---- KI
    def _patrol(self, solids):
        if self.pause > 0:
            self.pause -= 1
            self.vx = 0
            self.anim.play("idle")
            return
        self.facing = self.patrol_dir
        off = self.rect.centerx - self.spawn[0]
        too_far = abs(off) >= self.PATROL_RANGE and off * self.patrol_dir > 0
        if too_far or not self._ground_ahead(solids) or self._wall_ahead(solids):
            self.patrol_dir = -self.patrol_dir
            self.facing = self.patrol_dir
            self.pause = self.rnd.randint(50, 140)
            self.vx = 0
            self.anim.play("idle")
            return
        self.vx = self.facing * self.WALK_SPEED
        self.anim.play("walk")

    def _think(self, player, solids):
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        ad = abs(dx)
        alive = player.state != "dead"

        # Merken, ob der Spieler gerade ausholt (einmal pro Schlag entscheiden, ob geblockt wird)
        attacking = player.state in ("attack", "airattack")
        if attacking and not self.prev_player_attack:
            self.block_planned = self.rnd.random() < ENEMY2_BLOCK_CHANCE
        self.prev_player_attack = attacking
        self.block_cd = max(0, self.block_cd - 1)

        sees = alive and ad <= ENEMY2_AGGRO_RANGE and abs(dy) <= 90
        if not sees:
            self._patrol(solids)
            return

        self.facing = 1 if dx > 0 else -1
        self.vx = 0

        if (self.has_block and attacking and self.block_planned and self.block_cd == 0
                and ad <= ENEMY2_ATTACK_RANGE + 30 and self.on_ground):
            self.state = "block"
            self.block_timer = ENEMY2_BLOCK_FRAMES
            self.block_planned = False
            self.anim.play("block", loop=False, restart=True)
            return

        if ad <= ENEMY2_ATTACK_RANGE:
            if self.cooldown == 0:
                self._start_attack("attack1")
                return
        else:
            lo, hi = ENEMY2_RUN_ATTACK_RANGE
            if (self.has_runattack and self.cooldown == 0 and lo <= ad <= hi and self.on_ground
                    and self._ground_ahead(solids) and self.rnd.random() < ENEMY2_RUN_ATTACK_CHANCE):
                self._start_attack("runattack")
                return
            if self._ground_ahead(solids):
                self.vx = self.facing * ENEMY2_RUN_SPEED

        if not self.on_ground and self.vy > 1.5:
            self.anim.play("fall")
        else:
            self.anim.play("run" if self.vx else "idle")
        self.state = "chase" if self.vx else "idle"

    def _attack_logic(self, player, solids):
        spec = self.ATTACKS[self.attack_key]
        lo, hi = spec["window"]
        self.vx = self.facing * spec["move"] if spec["move"] and self._ground_ahead(solids) else 0
        if (not self.hit_done and lo <= self.anim.progress <= hi
                and self.attack_rect().colliderect(player.rect)):
            self.hit_done = True
            player.take_damage(spec["damage"])
        if self.anim.done:
            close = abs(player.rect.centerx - self.rect.centerx) <= self.ATTACK_RANGE + 10
            nxt = self.CHAIN.get(self.attack_key)
            chance = ENEMY2_COMBO_CHANCE if self.COMBO_CHANCE is None else self.COMBO_CHANCE
            if nxt and nxt in self.real and close and player.state != "dead" and self.rnd.random() < chance:
                self._start_attack(nxt)
            else:
                self.state = "idle"
                self.cooldown = self.COOLDOWN

    def _tick_poise(self):
        self.flash = max(0, self.flash - 1)
        if self.poise_timer > 0:
            self.poise_timer -= 1
            if self.poise_timer == 0:
                self.poise = self.MAX_POISE

    def update(self, player, solids, dt_ms):
        self._tick_poise()
        self.cooldown = max(0, self.cooldown - 1)
        if self.state == "dead":
            self.vx = 0
        elif self.state == "hurt":
            self.vx *= 0.9
            if self.anim.done:
                self.state = "idle"
        elif self.state == "block":
            self.vx = 0
            self.block_timer -= 1
            if self.block_timer <= 0:
                self.state = "idle"
                self.block_cd = 90
        elif self.state == "attack":
            self._attack_logic(player, solids)
        else:
            self._think(player, solids)

        self._physics(solids)
        self.anim.update(dt_ms)

    def _physics(self, solids):
        self.vy = min(self.vy + ENEMY2_GRAVITY, ENEMY2_MAX_FALL)
        self.fx += self.vx
        self.rect.x = round(self.fx)
        for s in solids:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                elif self.vx < 0:
                    self.rect.left = s.right
                self.fx = float(self.rect.x)
        self.fy += self.vy
        self.rect.y = round(self.fy)
        for s in solids:
            if self.rect.colliderect(s):
                if self.vy > 0:
                    self.rect.bottom = s.top
                elif self.vy < 0:
                    self.rect.top = s.bottom
                self.vy = 0
                self.fy = float(self.rect.y)
        grounded = self.vy >= 0 and any(self.rect.move(0, 1).colliderect(s) for s in solids)
        if grounded:
            self.vy = 0
            self.fy = float(self.rect.y)
        self.on_ground = grounded

    # ---- Zeichnen
    def draw(self, surface, cam_x, debug=False, cam_y=0):
        img = self.anim.frame
        flipped = (self.facing < 0) == self.FACES_RIGHT
        if flipped:
            img = pygame.transform.flip(img, True, False)
        img = _flashed(img, self.flash)
        shift = self.center_dx if flipped else -self.center_dx
        r = img.get_rect(midbottom=(round(self.rect.centerx + shift) - cam_x,
                                    self.rect.bottom + self.foot_offset - cam_y))
        surface.blit(img, r)

        if 0 < self.hp < self.MAX_HP:
            w = max(24, self.rect.width)
            x, y = self.rect.centerx - cam_x - w // 2, self.rect.top - 8 - cam_y
            pygame.draw.rect(surface, (30, 30, 30), (x, y, w, 3))
            pygame.draw.rect(surface, (190, 50, 50), (x, y, int(w * self.hp / self.MAX_HP), 3))
        if self.state == "block":
            pygame.draw.rect(surface, (120, 170, 255), (self.rect.centerx - cam_x - 5, self.rect.top - 14 - cam_y, 10, 3))

        if debug:
            pygame.draw.rect(surface, (255, 0, 255), self.rect.move(-cam_x, -cam_y), 1)
            if self.state == "attack":
                lo, hi = self.ATTACKS[self.attack_key]["window"]
                if lo <= self.anim.progress <= hi:
                    pygame.draw.rect(surface, (255, 140, 0), self.attack_rect().move(-cam_x, -cam_y), 1)


# ==================================================================================================
# ehemals enemy.py
# ==================================================================================================
# Gegner: Animationen laden + einfache KI (Idle -> verfolgen -> angreifen).
#
# Benötigte Animationen (GIF, 240x240) - Dateiname egal ob 'enemy.attack.gif',
# 'Enemy_Attack.gif' oder '__attack.gif', wichtig ist nur das Stichwort:
#     idle, run, attack, hit, death
#
# Gesucht wird in:
#     assets/enemy/                    (alle GIFs darin)
#     assets/animations/enemy*.gif     (Dateien, die mit 'enemy' beginnen)

try:
    from .animation import ENEMY_FRAME_MS
except ImportError:                      # falls du den Block noch nicht in anim_speeds.py hast
    ENEMY_FRAME_MS = {"idle": 120, "run": 80, "attack": 80, "hit": 80, "death": 100}

# ----------------------------------------------------------------- Einstellungen
ENEMY_DIR = Path("assets/enemy")
PLAYER_DIR = Path("assets/animations")
REQUIRED_ENEMY = ["idle", "run", "attack", "hit", "death"]

ENEMY_HITBOX_W, ENEMY_HITBOX_H = 30, 56   # Kollisionsbox (an dein Sprite anpassen! F1 zeigt sie)
ENEMY_AUTO_FOOT = True                    # Fußposition automatisch aus dem Bild bestimmen (leerer Platz unten)
ENEMY_FOOT_OFFSET = 0                     # Feinjustierung in Pixeln (+ = Sprite nach unten, - = nach oben)
ENEMY_SPRITE_FACES_RIGHT = True           # False, wenn der Gegner in deinen GIFs nach LINKS schaut

ENEMY_HP = 60
ENEMY_SPEED = 1.1
ENEMY_AGGRO_RANGE = 220                   # ab dieser Entfernung (x) bemerkt er dich
ENEMY_ATTACK_RANGE = 50                   # ab dieser Entfernung schlägt er zu
ENEMY_ATTACK_COOLDOWN = 60                # Frames Pause nach einem Angriff (60 = 1 Sekunde)
ENEMY_ATTACK_DAMAGE = 20
ENEMY_ATTACK_REACH = 45                   # Länge der Trefferbox vor ihm
ENEMY_HIT_WINDOW = (0.4, 0.7)             # in welchem Teil der Angriffsanimation er trifft (0..1)
ENEMY_AVOID_EDGES = True                  # bleibt am Abgrund stehen, statt hinunterzulaufen

ENEMY_GRAVITY = 0.5                             # gleiche Werte wie im Spieler
ENEMY_MAX_FALL = 12


# ----------------------------------------------------------------- Laden
def _enemy_key(stem: str) -> str:
    """'enemy.attack' / 'Enemy_Attack' / '__attack' / 'enemy.attack.gif' -> 'attack'"""
    key = stem.lower()
    while key.endswith(".gif"):          # falls die Datei 'xyz.gif.gif' heißt (Windows blendet Endungen aus)
        key = key[:-4]
    key = key.lstrip("_")
    if key.startswith("enemy"):
        key = key[len("enemy"):]
    return key.strip("._- ")


def load_enemy_animations() -> dict:
    paths = []
    if ENEMY_DIR.exists():
        paths += sorted(ENEMY_DIR.glob("*.gif"))
    if PLAYER_DIR.exists():
        paths += [p for p in sorted(PLAYER_DIR.glob("*.gif"))
                  if p.stem.lower().lstrip("_").startswith("enemy")]
    anims = {}
    for p in paths:
        key = _enemy_key(p.stem)
        anims[key] = load_gif(p, ENEMY_FRAME_MS.get(key, DEFAULT_FRAME_MS))
    missing = [k for k in REQUIRED_ENEMY if k not in anims]
    if missing:
        sys.exit(f"Fehlende Gegner-Animationen: {missing}\n"
                 f"Gefunden: {sorted(anims)}\n"
                 f"Erwartet als GIF in '{ENEMY_DIR}/' oder in '{PLAYER_DIR}/' (Name beginnt mit 'enemy').")
    print(f"{len(anims)} Gegner-Animationen geladen: {sorted(anims)}")
    return anims


# ----------------------------------------------------------------- Gegner
class Enemy:
    """
    Zustände (self.state):
        idle    steht
        chase   läuft auf den Spieler zu
        attack  schlägt zu (Treffer nur im Zeitfenster ENEMY_HIT_WINDOW)
        hit     wurde getroffen (kurz betäubt)
        dead    tot (bleibt liegen, kommt zurück wenn der Spieler wiederbelebt wird)
    """

    MAX_POISE = 30
    SOULS = 60

    def __init__(self, x, y, anims):
        self.spawn = (x, y)
        self.rect = pygame.Rect(0, 0, ENEMY_HITBOX_W, ENEMY_HITBOX_H)
        self.anim = Animator(anims)
        self.foot_offset = ENEMY_FOOT_OFFSET
        if ENEMY_AUTO_FOOT:
            # Wie viele leere Pixel sind im Idle-Frame unter den Füßen?
            frame = anims["idle"].frames[0]
            box = frame.get_bounding_rect()
            if box.height > 0:
                self.foot_offset += frame.get_height() - box.bottom
        self.respawn()

    def respawn(self):
        self.rect.midbottom = self.spawn
        self.fx, self.fy = float(self.rect.x), float(self.rect.y)
        self.vx = self.vy = 0.0
        self.facing = -1
        self.on_ground = False
        self.hp = ENEMY_HP
        self.poise, self.poise_timer, self.flash = self.MAX_POISE, 0, 0
        self.state = "idle"
        self.cooldown = 0
        self.hit_done = False
        self.anim.play("idle", restart=True)

    def als_besiegt(self):
        """Aus dem Spielstand: liegt schon tot da."""
        self.hp, self.vx, self.state = 0, 0, "dead"
        self.anim.play("death", loop=False, restart=True)
        self.anim.update(10**6)

    # ---- Kampf
    def attack_rect(self):
        x = self.rect.right if self.facing > 0 else self.rect.left - ENEMY_ATTACK_REACH
        return pygame.Rect(x, self.rect.top + 6, ENEMY_ATTACK_REACH, self.rect.height - 12)

    def take_hit(self, damage, direction):
        """Wird vom Spieler aufgerufen. direction = +1/-1 (Richtung des Schlags)."""
        if self.state == "dead":
            return
        self.hp -= damage
        if self.hp <= 0:
            self.hp = 0
            self.state = "dead"
            self.vx = 0
            self.anim.play("death", loop=False, restart=True)
        else:
            self.flash = FLASH_FRAMES
            self.poise -= damage
            self.poise_timer = POISE_RESET
            if self.poise > 0:
                return
            self.poise = self.MAX_POISE
            self.state = "hit"
            self.vx = direction * 2.0
            self.anim.play("hit", loop=False, restart=True)

    # ---- KI
    def _ground_ahead(self, solids):
        """Ist vor dem Gegner noch Boden (kein Abgrund)?"""
        if not self.on_ground:
            return True
        x = self.rect.right + 2 if self.facing > 0 else self.rect.left - 4
        probe = pygame.Rect(x, self.rect.bottom + 1, 2, 8)
        return any(probe.colliderect(s) for s in solids)

    def _think(self, player, solids):
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        sees = player.state != "dead" and abs(dx) <= ENEMY_AGGRO_RANGE and abs(dy) <= 80
        self.vx = 0
        if sees:
            self.facing = 1 if dx > 0 else -1
            if abs(dx) <= ENEMY_ATTACK_RANGE:
                if self.cooldown == 0:
                    self.state = "attack"
                    self.hit_done = False
                    self.anim.play("attack", loop=False, restart=True)
                    return
            else:
                self.vx = self.facing * ENEMY_SPEED
                if ENEMY_AVOID_EDGES and not self._ground_ahead(solids):
                    self.vx = 0
        self.state = "chase" if self.vx else "idle"
        self.anim.play("run" if self.vx else "idle")

    def update(self, player, solids, dt_ms):
        self.cooldown = max(0, self.cooldown - 1)
        self.flash = max(0, self.flash - 1)
        if self.poise_timer > 0:
            self.poise_timer -= 1
            if self.poise_timer == 0:
                self.poise = self.MAX_POISE

        if self.state == "dead":
            self.vx = 0
        elif self.state == "hit":
            self.vx *= 0.9
            if self.anim.done:
                self.state = "idle"
        elif self.state == "attack":
            self.vx = 0
            lo, hi = ENEMY_HIT_WINDOW
            if (not self.hit_done and lo <= self.anim.progress <= hi
                    and self.attack_rect().colliderect(player.rect)):
                self.hit_done = True
                player.take_damage(ENEMY_ATTACK_DAMAGE)
            if self.anim.done:
                self.state = "idle"
                self.cooldown = ENEMY_ATTACK_COOLDOWN
        else:
            self._think(player, solids)

        self._physics(solids)
        self.anim.update(dt_ms)

    def _physics(self, solids):
        self.vy = min(self.vy + ENEMY_GRAVITY, ENEMY_MAX_FALL)

        self.fx += self.vx
        self.rect.x = round(self.fx)
        for s in solids:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                elif self.vx < 0:
                    self.rect.left = s.right
                self.fx = float(self.rect.x)

        self.fy += self.vy
        self.rect.y = round(self.fy)
        for s in solids:
            if self.rect.colliderect(s):
                if self.vy > 0:
                    self.rect.bottom = s.top
                elif self.vy < 0:
                    self.rect.top = s.bottom
                self.vy = 0
                self.fy = float(self.rect.y)

        grounded = self.vy >= 0 and any(self.rect.move(0, 1).colliderect(s) for s in solids)
        if grounded:
            self.vy = 0
            self.fy = float(self.rect.y)
        self.on_ground = grounded

    # ---- Zeichnen
    def draw(self, surface, cam_x, debug=False, cam_y=0):
        img = self.anim.frame
        if (self.facing < 0) == ENEMY_SPRITE_FACES_RIGHT:
            img = pygame.transform.flip(img, True, False)
        img = _flashed(img, self.flash)
        r = img.get_rect(midbottom=(self.rect.centerx - cam_x, self.rect.bottom + self.foot_offset - cam_y))
        surface.blit(img, r)

        if 0 < self.hp < ENEMY_HP:           # Lebensbalken über dem Kopf, sobald verletzt
            x, y, w = self.rect.centerx - cam_x - 12, self.rect.top - 8 - cam_y, 24
            pygame.draw.rect(surface, (30, 30, 30), (x, y, w, 3))
            pygame.draw.rect(surface, (190, 50, 50), (x, y, int(w * self.hp / ENEMY_HP), 3))

        if debug:
            pygame.draw.rect(surface, (255, 0, 255), self.rect.move(-cam_x, -cam_y), 1)
            lo, hi = ENEMY_HIT_WINDOW
            if self.state == "attack" and lo <= self.anim.progress <= hi:
                pygame.draw.rect(surface, (255, 140, 0), self.attack_rect().move(-cam_x, -cam_y), 1)


# ==================================================================================================
# ehemals werewolf.py
# ==================================================================================================
# Werwolf: schnell und aggressiv. Patrouilliert (Walk), rennt dich nieder (Run), schlägt in einer
# Dreier-Kombo zu (Attack_1 -> Attack_2 -> Attack_3), stürmt an (Run+Attack) und springt dich an
# (Jump), auch hinauf auf Plattformen. Er blockt nicht.
#
# WOHIN MIT DEN DATEIEN
#     assets/werewolf/   (oder assets/werwolf/, assets/wolf/, assets/enemy3/)
#     Je Aktion EINE Datei oder EIN Ordner. Erkannt werden:
#         Idle, Walk, Run, Run+Attack, Attack_1, Attack_2, Attack_3, Jump, Hurt, Dead
#     Pflicht: Idle, Run, Attack_1, Hurt, Dead. Fehlt etwas, wird ersetzt:
#         Walk -> Run, Attack_2/3 -> der vorherige Schlag (Kombo wird kürzer),
#         Run+Attack -> Attack_1, Jump fehlt -> er springt nie.
#     Formate wie bei Gegner 2: Spritesheet (Frames nebeneinander), GIF oder Ordner mit Einzelbildern.
#     Sind die Frames nicht quadratisch, trage unten WEREWOLF_FRAME_WIDTH ein.

try:
    from .animation import WEREWOLF_FRAME_MS
except ImportError:
    WEREWOLF_FRAME_MS = {}

# ----------------------------------------------------------------- Einstellungen
WEREWOLF_DIRS = ("assets/werewolf", "assets/werwolf", "assets/wolf", "assets/enemy3")

WEREWOLF_FRAME_WIDTH = None      # Breite EINES Frames, falls nicht quadratisch (sonst automatisch)
WEREWOLF_SCALE = 1.0             # Bilder vergrößern/verkleinern
WEREWOLF_FACES_RIGHT = True      # False, wenn er in deinen Bildern nach LINKS schaut
WEREWOLF_HITBOX = (80,50)           # (Breite, Höhe) oder None = automatisch aus dem Bild
WEREWOLF_REACH = None            # Reichweite der Schläge oder None = automatisch
WEREWOLF_AUTO_CENTER = True
WEREWOLF_FOOT_OFFSET = 0         # Feinjustierung der Füße (+ = Sprite nach unten)

WEREWOLF_HP = 120
WEREWOLF_WALK_SPEED = 0.8
WEREWOLF_RUN_SPEED = 2.1
WEREWOLF_RUN_ATTACK_SPEED = 3.4
WEREWOLF_AGGRO_RANGE = 280
WEREWOLF_ATTACK_RANGE = 58
WEREWOLF_RUN_ATTACK_RANGE = (110, 230)
WEREWOLF_COOLDOWN = 45
WEREWOLF_COMBO_CHANCE = 0.55     # Chance auf den jeweils nächsten Schlag der Kombo
WEREWOLF_RUN_ATTACK_CHANCE = 0.02
WEREWOLF_PATROL_RANGE = 90

WEREWOLF_LEAP_RANGE = (90, 160)    # in diesem Abstand springt er dich an
WEREWOLF_LEAP_CHANCE = 0.02       # Chance pro Frame
WEREWOLF_LEAP_VX = 4.2             # Sprungweite ca. 150 Pixel
WEREWOLF_LEAP_VY = -9.0
WEREWOLF_LEAP_DAMAGE = 25
WEREWOLF_LEAP_COOLDOWN = 80

WEREWOLF_ATTACKS = {
    "attack1":   {"window": (0.35, 0.60), "damage": 12, "move": 0.0},
    "attack2":   {"window": (0.35, 0.65), "damage": 18, "move": 0.0},
    "attack3":   {"window": (0.40, 0.75), "damage": 30, "move": 0.0},
    "runattack": {"window": (0.30, 0.80), "damage": 22, "move": WEREWOLF_RUN_ATTACK_SPEED},
}
WEREWOLF_REQUIRED = ("idle", "run", "attack1", "hurt", "dead")
WEREWOLF_KNOWN = {"idle", "walk", "run", "runattack", "attack1", "attack2", "attack3", "jump", "hurt", "dead", "fall"}


def _is_werewolf_pack(names):
    return {"attack1", "dead", "idle"} <= names and ("attack3" in names or "jump" in names)


def load_werewolf_animations():
    """Lädt den Werwolf. None, wenn keine Dateien vorhanden sind (dann erscheint ersatzweise ein anderer Gegner)."""
    return load_pack("Werwolf", WEREWOLF_DIRS, _is_werewolf_pack, WEREWOLF_REQUIRED, WEREWOLF_KNOWN,
                     {**DEFAULT_MS, "attack3": 90, "jump": 90, **WEREWOLF_FRAME_MS},
                     (("walk", "run"), ("attack2", "attack1"), ("attack3", "attack2"), ("runattack", "attack1"),
                      ("jump", "idle"), ("fall", "jump")),
                     frame_width=WEREWOLF_FRAME_WIDTH or 0, scale=WEREWOLF_SCALE,
                     missing_text="-> dort erscheint ersatzweise ein anderer Gegner.",
                     width_hint="WEREWOLF_FRAME_WIDTH in werewolf.py")


# ----------------------------------------------------------------- Werwolf
class Werewolf(Enemy2):
    """
    Zustände: idle (patrouillieren) | chase | attack | leap | hurt | dead
    Gleiche Schnittstelle wie Enemy2/Enemy (update, take_hit, respawn, draw, rect, state, hp, anim).
    """
    FACES_RIGHT = WEREWOLF_FACES_RIGHT
    HITBOX = WEREWOLF_HITBOX
    REACH = WEREWOLF_REACH
    AUTO_CENTER = WEREWOLF_AUTO_CENTER
    FOOT_OFFSET = WEREWOLF_FOOT_OFFSET
    MAX_HP = WEREWOLF_HP
    ATTACKS = WEREWOLF_ATTACKS
    CHAIN = {"attack1": "attack2", "attack2": "attack3"}
    COMBO_CHANCE = WEREWOLF_COMBO_CHANCE
    ATTACK_RANGE = WEREWOLF_ATTACK_RANGE
    COOLDOWN = WEREWOLF_COOLDOWN
    PATROL_RANGE = WEREWOLF_PATROL_RANGE
    WALK_SPEED = WEREWOLF_WALK_SPEED
    MAX_POISE = 60
    SOULS = 150

    def __init__(self, x, y, anims):
        super().__init__(x, y, anims)
        self.has_jump = "jump" in self.real
        self.leap_air = False
        self.leap_t = 0

    # ---- Sprung-Angriff
    def _start_leap(self):
        self.state = "leap"
        self.hit_done = False
        self.leap_air = False
        self.leap_t = 0
        self.vy = WEREWOLF_LEAP_VY
        self.vx = self.facing * WEREWOLF_LEAP_VX
        self.on_ground = False
        self.anim.play("jump", loop=False, restart=True)

    def _leap_logic(self, player):
        self.leap_t += 1
        if not self.on_ground:
            self.leap_air = True
            dx = player.rect.centerx - self.rect.centerx          # in der Luft leicht nachsteuern
            self.vx += (0.05 if dx > 0 else -0.05)
            self.vx = max(-WEREWOLF_LEAP_VX, min(WEREWOLF_LEAP_VX, self.vx))
        body = pygame.Rect(self.rect.x - 5, self.rect.y - 3, self.rect.width + 10, self.rect.height + 6)
        if not self.hit_done and self.leap_air and body.colliderect(player.rect):
            self.hit_done = True
            player.take_damage(WEREWOLF_LEAP_DAMAGE)
        if (self.leap_air and self.on_ground) or self.leap_t > 150:
            self.state = "idle"
            self.vx = 0
            self.cooldown = WEREWOLF_LEAP_COOLDOWN

    def update(self, player, solids, dt_ms):
        if self.state == "leap":
            self._tick_poise()
            self.cooldown = max(0, self.cooldown - 1)
            self._leap_logic(player)
            self._physics(solids)
            self.anim.update(dt_ms)
            return
        super().update(player, solids, dt_ms)

    # ---- KI
    def _think(self, player, solids):
        dx = player.rect.centerx - self.rect.centerx
        fy = player.rect.bottom - self.rect.bottom               # < 0: Spieler steht höher (Füße verglichen)
        ad = abs(dx)
        alive = player.state != "dead"
        sees = alive and ad <= WEREWOLF_AGGRO_RANGE and abs(fy) <= 150
        if not sees:
            self._patrol(solids)
            return

        self.facing = 1 if dx > 0 else -1
        self.vx = 0

        if ad <= self.ATTACK_RANGE and abs(fy) <= 60:
            if self.cooldown == 0:
                self._start_attack("attack1")
                return
        else:
            if self.has_jump and self.cooldown == 0 and self.on_ground:
                lo, hi = WEREWOLF_LEAP_RANGE
                to_reach = 36 <= -fy <= 110 and ad <= 150         # Spieler steht höher: hinaufspringen
                far_leap = lo <= ad <= hi and abs(fy) <= 40 and self.rnd.random() < WEREWOLF_LEAP_CHANCE
                if (to_reach and self.rnd.random() < 0.08) or far_leap:
                    self._start_leap()
                    return
            lo, hi = WEREWOLF_RUN_ATTACK_RANGE
            if (self.has_runattack and self.cooldown == 0 and lo <= ad <= hi and self.on_ground
                    and self._ground_ahead(solids) and self.rnd.random() < WEREWOLF_RUN_ATTACK_CHANCE):
                self._start_attack("runattack")
                return
            if self._ground_ahead(solids):
                self.vx = self.facing * WEREWOLF_RUN_SPEED

        if not self.on_ground and self.vy > 1.5:
            self.anim.play("fall")
        else:
            self.anim.play("run" if self.vx else "idle")
        self.state = "chase" if self.vx else "idle"


# ==================================================================================================
# Boss: Alpha-Werwolf
# ==================================================================================================
BOSS_SCALE = 1.5
BOSS_TINT = (255, 150, 150)        # rötlich, damit man ihn vom normalen Werwolf unterscheidet


def load_boss_animations(werewolf):
    """Baut die Boss-Bilder aus den Werwolf-Bildern (größer, rötlich). None ohne Werwolf-Dateien."""
    if not werewolf:
        return None

    def big(f):
        img = pygame.transform.scale(f, (round(f.get_width() * BOSS_SCALE), round(f.get_height() * BOSS_SCALE)))
        img.fill(BOSS_TINT, special_flags=pygame.BLEND_RGB_MULT)
        return img

    anims = AnimSet({k: AnimData([big(f) for f in a.frames], list(a.durations)) for k, a in werewolf.items()})
    anims.real = werewolf.real
    return anims


class Boss(Werewolf):
    """Viel Leben, hohe Haltung; unter halbem Leben greift er schneller und öfter an."""
    NAME = "Der Alpha"
    HITBOX = (110, 72)
    MAX_HP = 600
    MAX_POISE = 120
    SOULS = 3000
    PATROL_RANGE = 60

    @property
    def enraged(self):
        return self.hp <= self.MAX_HP // 2

    @property
    def COOLDOWN(self):
        return 20 if self.enraged else 45

    @property
    def COMBO_CHANCE(self):
        return 0.9 if self.enraged else 0.55

    def update(self, player, solids, dt_ms):
        super().update(player, solids, dt_ms)
        if self.rect.top > self.spawn[1] + 200 and self.state != "dead":    # von der Arena gefallen
            self.respawn()
