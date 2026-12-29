"""
2D Souls-like Platformer - Version 0.8
Benötigt: pip install pygame pillow

Projektaufbau (siehe Spiel.code-workspace; Start: python main.py, Editor: python editor.py):
    main.py / editor.py         Starter
    quellcode/hauptspiel.py     Spiel (diese Datei)
    quellcode/steuerung.py      Tastenbelegung + Startmenü / Steuerungs-Editor
    quellcode/animation.py      Animations-Tempi + GIF-Loader
    quellcode/gegner.py         Gegner 1, Gegner 2, Werwolf
    quellcode/level.py          Tiled-Karten, Parallax-Hintergründe, build_area()
    quellcode/gebiete.py        Höhle, Wald (Originale) + CustomLevel (baut alle Zonen aus JSON)
    quellcode/leveldaten.py     Speicherformat (daten/level_cave.json, level_forest.json, custom_level.json)
    quellcode/blocks.py         Block-Texturen
    quellcode/leveleditor.py    Level-Editor
    daten/controls.json         Tastenbelegung (wird automatisch erzeugt)
    assets/animations/__Idle.gif, __Run.gif, ...          (Spieler, 120x80)
    assets/enemy/enemy.idle.gif, enemy.run.gif, ...       (Gegner 1, 240x240)
    assets/enemy2/Idle, Walk, Run, Run+Attack, Attack_1, Attack_2, Block, Hurt, Dead, Fall  (Gegner 2)
    assets/werewolf/Idle, Walk, Run, Run+Attack, Attack_1-3, Jump, Hurt, Dead                (Werwolf)
    assets/maps/deinelevel.tmx (+ Tileset-Bilder)         (Karte aus Tiled)
    assets/backgrounds/backround1.png ... backround4.png  (1 = ganz hinten)

STEUERUNG: im Startmenü unter "Steuerung" ändern (Tastatur und Maus).
Standard:
    A / D oder Pfeile       Laufen
    Leertaste               Springen
    Linke Shift             Rolle (kurz unverwundbar, kostet Ausdauer)
    K                       Dash (am Boden und einmal in der Luft)
    J                       Angriff; währenddessen nochmal = 2. Schlag
    S / Pfeil runter        Ducken (halten); im Lauf antippen = Rutschen
    In der Luft zur Wand     an der Wand hängen/rutschen, Sprung = Wandsprung
    J beim Ducken           Duck-Angriff
    J in der Luft           Sprungangriff (einmal pro Sprung)
    F                       Heilen: Flasche trinken (3 Flaschen, du bist dabei verwundbar)
    E am Lagerfeuer         Rasten: Leben + Flaschen voll, neuer Wiederbelebungspunkt (Gegner bleiben besiegt)
    H / R                   Testschaden / Wiederbeleben
    Esc                     Menü
Fest (Entwickler):
    F1                      Hitbox + Debug-Info
    + / -                   Tempo der aktuellen Animation ändern (nur bei aktivem F1)
    F3                      Alle Tempi in die Konsole ausgeben
    F4                      (bei F1) Tuning mit +/- wechselt zwischen Spieler und Gegner
    F5                      (bei F1) zwischen Höhle und Wald wechseln
"""

import random
import sys
from pathlib import Path

import pygame

from .animation import AnimData, Animator, DEFAULT_FRAME_MS, FRAME_MS, load_gif
from .gegner import (
    Boss, Enemy, Enemy2, Werewolf, load_boss_animations, load_enemy2_animations, load_enemy_animations,
    load_werewolf_animations,
)
from .biome_monsters import BiomeEnemy, MONSTER_BY_AREA, load_biome_monster_animations
from .level import build_area, load_level
from .leveldaten import AREA_IDS
from . import spielstand
from .steuerung import Bindings, Input, Menu, binding_name


# ----------------------------------------------------------------- Einstellungen
ASSET_DIR = Path("assets/animations")
VIEW_W, VIEW_H = 480, 270      # interne Auflösung (Pixel-Art-freundlich)
SCALE = 4                      # Fenster = 1440 x 810
FPS = 60

GRAVITY = 0.5
MAX_FALL = 12
RUN_SPEED = 2.5
CROUCH_SPEED = 1.0
JUMP_SPEED = -9.2
COYOTE_FRAMES = 7                 # noch springen, wenn man gerade eine Kante verlassen hat
JUMP_BUFFER_FRAMES = 8            # früher Tastendruck wird bei der Landung ausgeführt
ROLL_SPEED = 4.0
DASH_SPEED = 5.5
SLIDE_SPEED = 4.0
SLIDE_FRAMES = 30              # Dauer der Rutsch-Phase (in Frames)
HIT_INVULN_FRAMES = 45         # Unverwundbarkeit nach einem Treffer
TURN_AROUND = True             # TurnAround-Animation beim Richtungswechsel im Lauf

HITBOX_W, HITBOX_H = 20, 38    # Kollisionsbox stehend (an dein Sprite anpassen!)
CROUCH_H = 24                  # Kollisionsbox geduckt / rollend / rutschend
FOOT_OFFSET = 0                # Pixel zwischen Füßen und Bildunterkante im 120x80-Frame

MAX_STAMINA = 100
STAMINA_REGEN = 0.5
ROLL_COST = 20
ATTACK_COST = 15
DASH_COST = 15
SLIDE_COST = 10

# Kampf (Spieler): Teil der Animation (0..1), in dem der Schlag trifft
ATTACK_REACH = 36                           # Länge der Trefferbox vor dem Spieler
ATTACK_WINDOWS = {0: (0.35, 0.70),          # Duck-Angriff
                  1: (0.30, 0.65),          # 1. Schlag
                  2: (0.30, 0.70),          # 2. Schlag
                  3: (0.30, 0.70)}          # Sprungangriff
ATTACK_DAMAGE = {0: 20, 1: 20, 2: 30, 3: 25}
AIR_ATTACK_COST = 15                        # Ausdauer
AIR_ATTACK_ANIM = "Attack2NoMovement"       # Animation beim Sprungangriff (dein GIF-Name ohne __ und .gif)

# Heilen (Flasche) und Rasten am Lagerfeuer
MAX_HP = 100
HEAL_FLASKS = 3                # so viele Flaschen hast du
HEAL_AMOUNT = 45               # Leben pro Flasche
HEAL_FRAMES = 100              # Dauer des Trinkens (60 Frames = 1 Sekunde), du bist dabei verwundbar
HEAL_APPLY_AT = 0.45           # ab diesem Teil wirkt die Flasche; wirst du vorher getroffen, ist sie verloren
HEAL_ANIM = "Crouch"           # Animation beim Trinken und Rasten
REST_FRAMES = 80

# Seelen: Gegner geben Seelen, beim Tod bleiben sie liegen. Am Lagerfeuer mit 1/2/3 ausgeben.
LEVEL_BASE_COST = 200          # erste Stufe
LEVEL_COST_STEP = 100          # jede weitere Stufe kostet so viel mehr
HP_PER_LEVEL = 15
STAMINA_PER_LEVEL = 10
DAMAGE_PER_LEVEL = 0.10

# Wand
WALL_MIN_H = 40                # nur Hindernisse mind. so hoch zählen als Wand (keine dünnen Plattformen)
WALL_HANG_FRAMES = 18          # so lange hängt man nach dem Greifen, danach Rutschen
WALL_SLIDE_SPEED = 1.3
WALL_JUMP_VX = 3.2
WALL_JUMP_VY = -8.0
# Diese Wand-Animationen werden gespiegelt gezeichnet (falls das GIF andersherum gezeichnet ist).
# Wenn das Hängen auch falsch herum aussieht: "WallHang" ergänzen.
WALL_FLIP_ANIMS = {"WallSlide"}

# Gegner-Startpositionen (x, y der Füße)
ENEMY_SPAWNS = [(550, 230), (900, 230), (1380, 230)]

REQUIRED = [
    "Idle", "Run", "Jump", "Fall", "JumpFallInbetween", "Roll", "Dash", "TurnAround",
    "AttackNoMovement", "Attack2NoMovement",
    "Crouch", "CrouchTransition", "CrouchWalk", "CrouchAttack",
    "Slide", "SlideTransitionStart", "SlideTransitionEnd",
    "Hit", "DeathNoMovement",
    "WallHang", "WallSlide",
]
# Diese Animationen werden zusätzlich rückwärts angelegt (Key + "_rev"),
# z. B. zum Aufstehen aus der Hocke.
REVERSED = ["CrouchTransition"]


# ----------------------------------------------------------------- Animationen
def load_all_animations() -> dict:
    """Lädt jedes GIF. '__AttackNoMovement.gif' -> Schlüssel 'AttackNoMovement'."""
    anims = {}
    for p in ASSET_DIR.glob("*.gif"):
        key = p.stem.lstrip("_")
        if key.lower().startswith("enemy"):
            continue                      # Gegner-Animationen lädt enemy.py
        anims[key] = load_gif(p, FRAME_MS.get(key, DEFAULT_FRAME_MS))
    missing = [k for k in REQUIRED if k not in anims]
    if missing:
        sys.exit(f"Fehlende Animationen in {ASSET_DIR}: {missing}")
    for key in REVERSED:
        a = anims[key]
        anims[key + "_rev"] = AnimData(a.frames[::-1], a.durations[::-1])
    print(f"{len(anims)} Animationen geladen.")
    return anims


# ----------------------------------------------------------------- Spieler
class Player:
    """
    Zustände (self.state):
        free    Stehen, Laufen, Ducken, Springen, Fallen
        roll    Rolle
        dash    Dash
        slide   Rutschen (Phasen: start -> loop -> end)
        attack  Angriff (1. Schlag, 2. Schlag, Duck-Angriff)
        airattack  Sprungangriff (in der Luft, einmal pro Sprung)
        heal    Flasche trinken (Leben wird aufgefüllt, du bist verwundbar)
        rest    Rasten am Lagerfeuer (Leben + Flaschen voll)
        turn    Umdrehen im Lauf
        wall    Wand (Hängen -> Rutschen, Wandsprung)
        hit     Treffer
        dead    Tot
    """

    def __init__(self, x, y, anims):
        self.spawn = (x, y)
        self.rect = pygame.Rect(0, 0, HITBOX_W, HITBOX_H)
        self.rect.midbottom = (x, y)
        self.fx, self.fy = float(self.rect.x), float(self.rect.y)
        self.vx = self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.coyote_timer = 0
        self.jump_buffer = 0
        self.jump_hold = 0
        self.camera_shake = 0
        self.dust_timer = 0
        self.solids = []

        self.state = "free"
        self.crouching = False
        self.air_dash_used = False
        self.slide_phase = None
        self.slide_timer = 0
        self.attack_step = 0
        self.combo_queued = False
        self.turn_to = 1
        self.hit_ids = set()           # Gegner, die der aktuelle Schlag schon getroffen hat
        self.wall_dir = 1
        self.wall_vy = 0.0
        self.wall_hang_timer = 0
        self.wall_lock = 0             # Frames nach Wandsprung, in denen die Eingabe nicht bremst
        self.wall_cd = 0               # Frames, in denen man nicht wieder an die Wand greift
        self.air_attack_used = False
        self.flasks = HEAL_FLASKS
        self.heal_timer = 0
        self.heal_applied = False
        self.rest_timer = 0
        self.sparks = []               # Partikel: [x, y, vy, Leben, Farbe]

        self.max_hp, self.max_stamina = MAX_HP, MAX_STAMINA
        self.damage_bonus = 1.0
        self.level = 0
        self.souls = 0
        self.stamina = float(self.max_stamina)
        self.hp = self.max_hp
        self.invincible = False
        self.hit_invuln = 0

        self.anim = Animator(anims)
        self.anim.play("Idle")

    # ---- Hilfsfunktionen
    def set_height(self, h):
        bottom = self.rect.bottom
        self.rect.height = h
        self.rect.bottom = bottom
        self.fy = float(self.rect.y)

    def can_stand(self):
        test = pygame.Rect(self.rect.x, self.rect.bottom - HITBOX_H, HITBOX_W, HITBOX_H)
        return not any(test.colliderect(s) for s in self.solids)

    def end_low_state(self):
        """Nach Rolle/Rutschen: aufstehen, falls Platz ist, sonst geduckt bleiben."""
        if self.can_stand():
            self.set_height(HITBOX_H)
            self.crouching = False
        else:
            self.crouching = True

    def take_damage(self, amount):
        if self.state == "dead" or self.invincible:
            return
        self.hp -= amount
        self.camera_shake = max(self.camera_shake, 6)
        self.burst(9, (255, 104, 76))
        self.slide_phase = None
        self.combo_queued = False
        self.heal_timer = 0
        if self.state in ("roll", "slide") or self.rect.height != HITBOX_H:
            self.end_low_state()
        if self.hp <= 0:
            self.hp = 0
            self.state = "dead"
            self.vx = 0
            self.anim.play("DeathNoMovement", loop=False, restart=True)
        else:
            self.state = "hit"
            self.hit_invuln = HIT_INVULN_FRAMES
            self.anim.play("Hit", loop=False, restart=True)

    def respawn(self):
        self.hp = self.max_hp
        self.flasks = HEAL_FLASKS
        self.stamina = float(self.max_stamina)
        self.set_height(HITBOX_H)
        self.crouching = False
        self.rect.midbottom = self.spawn
        self.fx, self.fy = float(self.rect.x), float(self.rect.y)
        self.vx = self.vy = 0.0
        self.coyote_timer = self.jump_buffer = self.jump_hold = 0
        self.camera_shake = 0
        self.state = "free"
        self.anim.play("Idle", restart=True)

    # ---- Eingabe + Zustandslogik
    def handle_state(self, inp):
        left = inp.held("left")
        right = inp.held("right")
        down = inp.held("down")
        direction = int(right) - int(left)

        if inp.tapped("jump"):
            self.jump_buffer = JUMP_BUFFER_FRAMES
        elif self.jump_buffer > 0:
            self.jump_buffer -= 1
        if self.on_ground:
            self.coyote_timer = COYOTE_FRAMES
        elif self.coyote_timer > 0:
            self.coyote_timer -= 1

        self.invincible = self.hit_invuln > 0
        if self.hit_invuln > 0:
            self.hit_invuln -= 1
        if self.on_ground:
            self.air_dash_used = False
            self.air_attack_used = False
        if self.wall_cd > 0:
            self.wall_cd -= 1

        if inp.tapped("test_damage"):
            self.take_damage(20)

        # ---- Tot
        if self.state == "dead":
            self.vx = 0
            if inp.tapped("revive"):
                self.respawn()
            return

        # ---- Umdrehen (abbrechbar durch jede Aktion)
        if self.state == "turn":
            acted = any(inp.tapped(a) for a in ("jump", "roll", "attack", "dash"))
            if self.anim.done or acted:
                self.facing = self.turn_to
                self.state = "free"
            else:
                self.vx = 0
                return

        # ---- Rolle
        if self.state == "roll":
            self.vx = self.facing * ROLL_SPEED
            self.invincible = self.anim.progress < 0.7        # i-Frames am Anfang
            if self.anim.done:
                self.end_low_state()
                self.state = "free"

        # ---- Dash
        elif self.state == "dash":
            self.vx = self.facing * DASH_SPEED
            self.vy = 0
            if self.anim.done:
                self.state = "free"

        # ---- Rutschen
        elif self.state == "slide":
            if not self.on_ground:
                self.end_low_state()
                self.state = "free"
            elif self.slide_phase == "start":
                self.vx = self.facing * SLIDE_SPEED
                if self.anim.done:
                    self.slide_phase = "loop"
                    self.slide_timer = SLIDE_FRAMES
                    self.anim.play("Slide", loop=True, restart=True)
            elif self.slide_phase == "loop":
                self.slide_timer -= 1
                self.vx = self.facing * SLIDE_SPEED * (0.3 + 0.7 * self.slide_timer / SLIDE_FRAMES)
                if self.slide_timer <= 0:
                    self.slide_phase = "end"
                    self.anim.play("SlideTransitionEnd", loop=False, restart=True)
            elif self.slide_phase == "end":
                self.vx = self.facing * SLIDE_SPEED * 0.3
                if self.anim.done:
                    self.end_low_state()
                    self.state = "free"

        # ---- Angriff (mit Combo)
        elif self.state == "attack":
            self.vx = 0
            if (inp.tapped("attack") and self.attack_step == 1 and not self.combo_queued
                    and self.anim.progress > 0.3 and self.stamina >= ATTACK_COST):
                self.combo_queued = True
                self.stamina -= ATTACK_COST
            if self.anim.done:
                if self.combo_queued:
                    self.combo_queued = False
                    self.attack_step = 2
                    self.hit_ids.clear()
                    self.anim.play("Attack2NoMovement", loop=False, restart=True)
                else:
                    self.state = "free"

        # ---- Sprungangriff (Luftsteuerung wie beim Laufen)
        elif self.state == "airattack":
            if direction:
                self.facing = direction
            self.vx = direction * RUN_SPEED
            if self.anim.done:
                self.state = "free"

        # ---- Heilen (Flasche) / Rasten am Lagerfeuer
        elif self.state in ("heal", "rest"):
            self.vx = 0
            self.heal_logic()

        # ---- Wand (Hängen -> Rutschen / Klettern / Wandsprung)
        elif self.state == "wall":
            self.wall_logic(direction, inp)

        # ---- Treffer
        elif self.state == "hit":
            self.vx = -self.facing * 1.0
            if self.anim.done:
                self.state = "free"

        # ---- Frei
        if self.state == "free":
            self.free_logic(direction, down, inp)
            self.stamina = min(self.max_stamina, self.stamina + STAMINA_REGEN)

    def free_logic(self, direction, down, inp):
        down_tapped = inp.tapped("down")
        grounded = self.on_ground and self.vy >= 0

        # --- Rutschen: im Lauf S antippen
        if (down_tapped and grounded and not self.crouching and direction
                and abs(self.vx) > 0.1 and self.stamina >= SLIDE_COST):
            self.stamina -= SLIDE_COST
            self.facing = direction
            self.set_height(CROUCH_H)
            self.state = "slide"
            self.slide_phase = "start"
            self.anim.play("SlideTransitionStart", loop=False, restart=True)
            return

        # --- Rolle
        if inp.tapped("roll") and grounded and self.stamina >= ROLL_COST:
            self.stamina -= ROLL_COST
            if direction:
                self.facing = direction
            self.set_height(CROUCH_H)          # Rolle ist niedrig (geht unter Hindernissen durch)
            self.crouching = False
            self.state = "roll"
            self.anim.play("Roll", loop=False, restart=True)
            return

        # --- Dash (Boden oder einmal in der Luft)
        if (inp.tapped("dash") and not self.crouching and self.stamina >= DASH_COST
                and (grounded or not self.air_dash_used)):
            self.stamina -= DASH_COST
            if direction:
                self.facing = direction
            if not grounded:
                self.air_dash_used = True
            self.state = "dash"
            self.anim.play("Dash", loop=False, restart=True)
            return

        # --- Heilen: Flasche trinken (nur am Boden und wenn Leben fehlt)
        if inp.tapped("heal") and grounded and self.flasks > 0 and self.hp < self.max_hp and not self.crouching:
            self.flasks -= 1
            self.state = "heal"
            self.heal_timer = HEAL_FRAMES
            self.heal_applied = False
            self.vx = 0
            self.anim.play(HEAL_ANIM, loop=True, restart=True)
            return

        # --- Angriff (nur am Boden)
        if inp.tapped("attack") and grounded and self.stamina >= ATTACK_COST:
            self.stamina -= ATTACK_COST
            self.state = "attack"
            self.combo_queued = False
            self.hit_ids.clear()
            if self.crouching:
                self.attack_step = 0
                self.anim.play("CrouchAttack", loop=False, restart=True)
            else:
                self.attack_step = 1
                self.anim.play("AttackNoMovement", loop=False, restart=True)
            return

        # --- Sprungangriff: Angriff in der Luft, einmal pro Sprung
        if (inp.tapped("attack") and not grounded and not self.air_attack_used
                and self.stamina >= AIR_ATTACK_COST and not self.crouching):
            self.stamina -= AIR_ATTACK_COST
            self.air_attack_used = True
            self.state = "airattack"
            self.attack_step = 3
            self.hit_ids.clear()
            if direction:
                self.facing = direction
            self.anim.play(AIR_ATTACK_ANIM, loop=False, restart=True)
            return

        # --- Springen (aus der Hocke nur, wenn Platz zum Aufstehen ist)
        if self.jump_buffer > 0 and (grounded or self.coyote_timer > 0):
            if not self.crouching or self.can_stand():
                if self.crouching:
                    self.set_height(HITBOX_H)
                    self.crouching = False
                self.vy = JUMP_SPEED
                self.jump_buffer = 0
                self.coyote_timer = 0
                self.jump_hold = 10
                self.burst(5, (210, 220, 232))

        airborne = not self.on_ground or self.vy < 0

        # --- Ducken / Aufstehen
        want_crouch = bool(down) and not airborne
        if want_crouch and not self.crouching:
            self.set_height(CROUCH_H)
            self.crouching = True
            self.anim.play("CrouchTransition", loop=False, restart=True)
        elif self.crouching and not want_crouch and self.can_stand():
            self.set_height(HITBOX_H)
            self.crouching = False
            self.anim.play("CrouchTransition_rev", loop=False, restart=True)

        # --- An der Wand festhalten (nur beim Fallen und wenn man zur Wand hin steuert)
        if airborne and self.vy > 0 and direction and self.wall_cd == 0 and self.touching_wall(direction):
            self.state = "wall"
            self.wall_dir = direction
            self.facing = direction
            self.vx = 0
            self.wall_vy = 0.0
            self.wall_hang_timer = WALL_HANG_FRAMES
            self.anim.play("WallHang", loop=True, restart=True)
            return

        # --- Laufen / Umdrehen (nach einem Wandsprung kurz den Schwung behalten)
        speed = CROUCH_SPEED if self.crouching else RUN_SPEED
        if self.wall_lock > 0:
            self.wall_lock -= 1
        else:
            if direction and direction != self.facing:
                if TURN_AROUND and not airborne and not self.crouching and abs(self.vx) > 0.1:
                    self.state = "turn"
                    self.turn_to = direction
                    self.vx = 0
                    self.anim.play("TurnAround", loop=False, restart=True)
                    return
                self.facing = direction
            self.vx = direction * speed

        # --- Animation wählen
        a = self.anim
        if airborne:
            if self.vy < -1.5:
                a.play("Jump")
            elif self.vy > 1.5:
                a.play("Fall")
            else:
                a.play("JumpFallInbetween", loop=False)
        elif self.crouching:
            if not (a.key == "CrouchTransition" and not a.done):
                a.play("CrouchWalk" if direction else "Crouch")
        elif direction:
            a.play("Run")
        elif not (a.key == "CrouchTransition_rev" and not a.done):
            a.play("Idle")

    # ---- Wand
    def touching_wall(self, d):
        """Berührt die Seite d (+1 rechts, -1 links) eine hohe Wand?"""
        x = self.rect.right if d > 0 else self.rect.left - 1
        probe = pygame.Rect(x, self.rect.top + 4, 1, max(1, self.rect.height - 8))
        # Zusammenhängende Wandhöhe in dieser Pixelspalte messen (Wände bestehen oft aus mehreren Rechtecken)
        spans = sorted((s.top, s.bottom) for s in self.solids if s.left <= x < s.right)
        groups = []
        for a, b in spans:
            if groups and a <= groups[-1][1]:
                groups[-1][1] = max(groups[-1][1], b)
            else:
                groups.append([a, b])
        return any(g0 < probe.bottom and g1 > probe.top and g1 - g0 >= WALL_MIN_H for g0, g1 in groups)

    def wall_logic(self, direction, inp):
        d = self.wall_dir
        self.facing = d
        self.vx = 0

        # Abbruch: Boden erreicht oder von der Wand weggesteuert
        if self.on_ground or direction == -d:
            self.state = "free"
            self.wall_cd = 8
            return

        # Wandsprung (weg von der Wand)
        if inp.tapped("jump"):
            self.vx = -d * WALL_JUMP_VX
            self.vy = WALL_JUMP_VY
            self.jump_buffer = 0
            self.jump_hold = 0
            self.facing = -d
            self.wall_lock = 12
            self.wall_cd = 12
            self.state = "free"
            return

        # Wand zu Ende: fallen lassen
        if not self.touching_wall(d):
            self.state = "free"
            self.wall_cd = 8
            return

        if self.wall_hang_timer > 0:
            self.wall_hang_timer -= 1
            self.wall_vy = 0.0
            self.anim.play("WallHang", loop=True)
        else:
            self.wall_vy = WALL_SLIDE_SPEED
            self.anim.play("WallSlide", loop=True)

    # ---- Angriff: Trefferbox
    def attack_hitbox(self):
        """Trefferbox des Schlags, solange er trifft (sonst None)."""
        if self.state not in ("attack", "airattack"):
            return None
        lo, hi = ATTACK_WINDOWS[self.attack_step]
        if not (lo <= self.anim.progress <= hi):
            return None
        x = self.rect.right if self.facing > 0 else self.rect.left - ATTACK_REACH
        extra = 10 if self.state == "airattack" else 0          # Sprungangriff reicht etwas tiefer
        return pygame.Rect(x, self.rect.top + 4, ATTACK_REACH, max(1, self.rect.height - 8 + extra))

    def attack_damage(self):
        return round(ATTACK_DAMAGE[self.attack_step] * self.damage_bonus)

    def level_cost(self):
        return LEVEL_BASE_COST + LEVEL_COST_STEP * self.level

    def level_up(self, what):
        """what = 'hp' | 'stamina' | 'damage'. False, wenn die Seelen nicht reichen."""
        cost = self.level_cost()
        if self.souls < cost:
            return False
        self.souls -= cost
        self.level += 1
        if what == "hp":
            self.max_hp += HP_PER_LEVEL
            self.hp = self.max_hp
        elif what == "stamina":
            self.max_stamina += STAMINA_PER_LEVEL
        else:
            self.damage_bonus += DAMAGE_PER_LEVEL
        self.burst(20, (190, 150, 255))
        return True

    # ---- Heilen / Rasten
    def sparkle(self, color):
        self.sparks.append([self.rect.centerx + random.uniform(-10, 10), self.rect.bottom - random.uniform(0, 24),
                        -random.uniform(0.3, 0.9), random.randint(25, 45), color])

    def burst(self, n, color):
        for _ in range(n):
            self.sparkle(color)

    def heal_logic(self):
        """Pro Frame während 'heal' (Flasche) und 'rest' (Lagerfeuer)."""
        if self.state == "heal":
            self.heal_timer -= 1
            if not self.heal_applied and HEAL_FRAMES - self.heal_timer >= HEAL_FRAMES * HEAL_APPLY_AT:
                self.heal_applied = True
                self.hp = min(self.max_hp, self.hp + HEAL_AMOUNT)
                self.burst(14, (120, 255, 150))
            if self.heal_timer % 4 == 0:
                self.sparkle((120, 255, 150))
            if self.heal_timer <= 0:
                self.state = "free"
        else:
            self.rest_timer -= 1
            if self.rest_timer % 3 == 0:
                self.sparkle((255, 200, 120))
            if self.rest_timer <= 0:
                self.state = "free"

    def start_rest(self):
        """Am Lagerfeuer rasten: Leben, Ausdauer und Flaschen voll. (Gegner/Checkpoint regelt main.py)"""
        self.hp = self.max_hp
        self.stamina = float(self.max_stamina)
        self.flasks = HEAL_FLASKS
        self.state = "rest"
        self.rest_timer = REST_FRAMES
        self.vx = 0
        self.anim.play(HEAL_ANIM, loop=True, restart=True)
        self.burst(18, (255, 200, 120))

    def teleport(self, pos):
        """Spieler an eine neue Stelle setzen (Gebietswechsel). Leben, Flaschen usw. bleiben."""
        self.spawn = pos
        if self.rect.height != HITBOX_H:
            self.set_height(HITBOX_H)
            self.crouching = False
        self.rect.midbottom = pos
        self.fx, self.fy = float(self.rect.x), float(self.rect.y)
        self.vx = self.vy = 0.0
        self.coyote_timer = self.jump_buffer = self.jump_hold = 0
        if self.state != "dead":
            self.state = "free"
            self.anim.play("Idle", restart=True)

    # ---- Physik
    def physics(self, solids):
        was_grounded = self.on_ground
        fall_speed = self.vy
        if self.state == "dash":
            self.vy = 0
        elif self.state == "wall":
            self.vy = self.wall_vy
        else:
            self.vy = min(self.vy + GRAVITY, MAX_FALL)

        # X-Achse
        self.fx += self.vx
        self.rect.x = round(self.fx)
        for s in solids:
            if self.rect.colliderect(s):
                if self.vx > 0:
                    self.rect.right = s.left
                elif self.vx < 0:
                    self.rect.left = s.right
                self.fx = float(self.rect.x)

        # Y-Achse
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

        # Bodenerkennung: steht 1 Pixel unter dem Charakter etwas Festes?
        grounded = self.vy >= 0 and any(self.rect.move(0, 1).colliderect(s) for s in solids)
        if grounded:
            self.vy = 0
            self.fy = float(self.rect.y)
            if not was_grounded and fall_speed > 3.0:
                self.burst(min(12, 4 + round(fall_speed)), (178, 181, 190))
                self.camera_shake = max(self.camera_shake, min(5, round(fall_speed * .35)))
        self.on_ground = grounded

    def update(self, inp, solids, dt_ms):
        self.solids = solids
        self.handle_state(inp)
        if self.jump_hold > 0:
            if inp.held("jump") and self.vy < 0:
                self.vy = max(-9.8, self.vy - .08)
                self.jump_hold -= 1
            elif self.vy < 0:
                self.vy = max(self.vy, -4.2)
                self.jump_hold = 0
            else:
                self.jump_hold = 0
        self.physics(solids)
        self.anim.update(dt_ms)
        self.camera_shake = max(0, self.camera_shake - 1)
        if self.on_ground and self.state == "free" and abs(self.vx) > 1.2:
            self.dust_timer += 1
            if self.dust_timer % 7 == 0:
                self.sparkle((162, 162, 174))
        for p in self.sparks:
            p[1] += p[2]
            p[3] -= 1
        self.sparks = [p for p in self.sparks if p[3] > 0]

    # ---- Zeichnen
    def draw(self, surface, cam_x, debug=False, cam_y=0):
        img = self.anim.frame
        flip = self.facing < 0
        if self.state == "wall" and self.anim.key in WALL_FLIP_ANIMS:
            flip = not flip
        if flip:
            img = pygame.transform.flip(img, True, False)
        r = img.get_rect(midbottom=(self.rect.centerx - cam_x, self.rect.bottom + FOOT_OFFSET - cam_y))
        surface.blit(img, r)
        for x, y, _, life, color in self.sparks:                          # Heil-/Rast-Funken
            pygame.draw.circle(surface, color, (int(x) - cam_x, int(y) - cam_y), 2 if life > 18 else 1)
        if debug:
            pygame.draw.rect(surface, (255, 0, 0), self.rect.move(-cam_x, -cam_y), 1)
            hb = self.attack_hitbox()
            if hb:
                pygame.draw.rect(surface, (255, 220, 0), hb.move(-cam_x, -cam_y), 1)


# ----------------------------------------------------------------- Welt (Platzhalter)
def build_world():
    solids = [
        pygame.Rect(0, 230, 1800, 40),      # Boden
        pygame.Rect(-20, 0, 20, 270),       # linke Wand
        pygame.Rect(1800, 0, 20, 270),      # rechte Wand
        pygame.Rect(250, 180, 100, 12),     # Plattformen
        pygame.Rect(420, 140, 100, 12),
        pygame.Rect(600, 180, 80, 12),
        pygame.Rect(800, 100, 120, 12),
        pygame.Rect(1000, 190, 150, 40),
        pygame.Rect(1300, 150, 100, 12),
        pygame.Rect(1500, 160, 140, 42),    # niedriger Tunnel: nur ducken / rollen / rutschen
        pygame.Rect(1180, 70, 24, 160),     # Wand-Paar zum Wandspringen / Klettern
        pygame.Rect(1250, 70, 24, 160),
    ]
    return solids, 1800


# ----------------------------------------------------------------- HUD
def draw_bar(surface, x, y, w, h, value, max_value, color):
    pygame.draw.rect(surface, (30, 30, 30), (x, y, w, h))
    pygame.draw.rect(surface, color, (x, y, int(w * value / max_value), h))
    pygame.draw.rect(surface, (200, 200, 200), (x, y, w, h), 1)


# ----------------------------------------------------------------- Main
def camera(target, world_w, world_h):
    """Kamera-Ecke (x, y). Ist die Welt kleiner als der Bildschirm, wird sie zentriert / unten bündig."""
    cx = target.centerx - VIEW_W // 2
    cy = target.bottom - int(VIEW_H * 0.65)
    if world_w <= VIEW_W:
        cx = (world_w - VIEW_W) // 2
    else:
        cx = max(0, min(world_w - VIEW_W, cx))
    if world_h <= VIEW_H:
        cy = world_h - VIEW_H
    else:
        cy = max(0, min(world_h - VIEW_H, cy))
    return cx, cy


def tune_target(player, enemies, tune_enemy):
    """Welche Animation wird mit +/- verstellt?"""
    if tune_enemy and enemies:
        nearest = min(enemies, key=lambda en: abs(en.rect.centerx - player.rect.centerx))
        return nearest.anim
    return player.anim


def near_fire(player, level):
    """Lagerfeuer in Reichweite? -> (x, y) oder None."""
    for fx, fy in getattr(level, "fires", []):
        if abs(player.rect.centerx - fx) <= 36 and abs(player.rect.bottom - (fy + 6)) <= 24:
            return (fx, fy)
    return None


def quit_game():
    pygame.quit()
    sys.exit()


def main():
    pygame.init()
    window = pygame.display.set_mode((VIEW_W * SCALE, VIEW_H * SCALE))
    pygame.display.set_caption("Souls-like Platformer")
    view = pygame.Surface((VIEW_W, VIEW_H))
    fade_surf = pygame.Surface(window.get_size())
    fade_surf.fill((0, 0, 0))
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 16)
    title_font = pygame.font.Font(None, 72)

    bindings = Bindings()
    missing = [a for a in ("heal", "interact") if a not in bindings.map]
    if missing:
        sys.exit(f"Deine controls.py ist veraltet (Aktionen fehlen: {missing}).\n"
                 "Bitte die neuen Dateien controls.py UND menu.py aus dem letzten Download verwenden.")
    inp = Input(bindings)
    menu = Menu(bindings, window.get_size())

    anims = load_all_animations()          # erst NACH set_mode (wegen convert_alpha)
    enemy_anims = load_enemy_animations()
    enemy2_anims = load_enemy2_animations()      # None, wenn keine Dateien in assets/enemy2 liegen
    werewolf_anims = load_werewolf_animations()  # None, wenn keine Dateien in assets/werewolf liegen
    biome_monster_anims = load_biome_monster_animations()
    boss_anims = load_boss_animations(werewolf_anims)
    player = Player(100, 200, anims)

    level, solids, world_w, world_h, enemies, title_timer = None, [], 0, 0, [], 0

    def spawn_enemies(lv):
        out, kennungen, anzahl = [], [], {}

        def merke(art, x, y):                  # Kennung aus Art + Startpunkt, übersteht Neustarts
            nr = anzahl.get((art, x, y), 0)
            anzahl[(art, x, y)] = nr + 1
            kennungen.append(f"{art}:{x}:{y}:{nr}")

        for x, y in getattr(lv, "enemy_spawns", []):
            out.append(Enemy(x, y, enemy_anims))
            merke("enemy", x, y)
        biome = MONSTER_BY_AREA.get(getattr(lv, "name", ""))
        biome_anims = biome_monster_anims.get(biome)
        for x, y in getattr(lv, "enemy2_spawns", []):
            if biome and biome_anims:
                out.append(BiomeEnemy(x, y, biome_anims, biome))
            else:                                         # Ohne optionales Pack bleibt Gegner 2 erhalten.
                out.append(Enemy2(x, y, enemy2_anims) if enemy2_anims else Enemy(x, y, enemy_anims))
            merke("enemy2", x, y)
        for x, y in getattr(lv, "werewolf_spawns", []):        # ohne Werwolf-Dateien: Gegner 2, sonst Gegner 1
            if werewolf_anims:
                out.append(Werewolf(x, y, werewolf_anims))
            else:
                out.append(Enemy2(x, y, enemy2_anims) if enemy2_anims else Enemy(x, y, enemy_anims))
            merke("werewolf", x, y)
        if boss_anims:
            for x, y in getattr(lv, "boss_spawns", []):
                out.append(Boss(x, y, boss_anims))
                merke("boss", x, y)
        for en, kennung in zip(out, kennungen):
            en.kennung = kennung
        return out

    checkpoint = None                      # (Gebietsname, Position) des letzten Lagerfeuers
    bloodstain = None                      # liegengelassene Seelen: {"area", "pos", "souls"}
    safe_pos = (0, 0)                      # letzter sicherer Boden
    death_timer = victory_timer = 0

    area_enemies = {}                      # Gebietsname -> Gegner, damit Besiegte besiegt bleiben

    besiegt = {}                           # Gebietsname -> Kennungen besiegter Gegner (wird gespeichert)

    def merke_besiegt(gebiet, en):
        besiegt.setdefault(gebiet, set()).add(en.kennung)

    def enter_area(lv):
        """Neues Gebiet betreten: Welt, Gegner und Spielerposition setzen."""
        nonlocal level, solids, world_w, world_h, enemies, title_timer, safe_pos
        level = lv
        if lv:
            solids, world_w, world_h = lv.solids, lv.world_w, lv.world_h
            spawn = lv.player_spawn or (3 * lv.tw, 2 * lv.th)
            name = getattr(lv, "name", None)
            if name in area_enemies:           # schon besucht: Tote bleiben liegen, Lebende starten neu
                enemies = area_enemies[name]
                for en in enemies:
                    if en.state != "dead":
                        en.respawn()
            else:
                enemies = spawn_enemies(lv)
                for en in enemies:
                    if en.kennung in besiegt.get(name, ()):
                        en.als_besiegt()
                if name:
                    area_enemies[name] = enemies
            title_timer = 200 if getattr(lv, "title", "") else 0
        else:                                  # einfache Test-Welt aus Rechtecken
            solids, world_w = build_world()
            world_h = VIEW_H
            spawn = (100, 200)
            enemies = [Enemy(x, y, enemy_anims) for x, y in ENEMY_SPAWNS]
            title_timer = 0
        player.teleport(spawn)
        safe_pos = spawn

    start_area = "custom" if "--custom" in sys.argv else None
    for a in sys.argv[1:]:
        if a.startswith("--area="):
            start_area = a[len("--area="):]
    speichern_aktiv = start_area is None       # Teststarts (--area, Editor F5) rühren den Spielstand nicht an
    stand = spielstand.laden() if speichern_aktiv else None

    def gueltig(lv, pos):
        """Kann der Spieler dort stehen? (Level können seit dem Speichern geändert worden sein.)"""
        koerper = pygame.Rect(0, 0, HITBOX_W, HITBOX_H)
        koerper.midbottom = pos
        return (0 <= pos[0] <= lv.world_w and 0 < pos[1] <= lv.world_h
                and not any(koerper.colliderect(s) for s in lv.solids))

    if stand:
        besiegt.update({g: set(k) for g, k in stand["besiegt"].items()})
        enter_area(build_area(stand["gebiet"], VIEW_W, VIEW_H, stand["herkunft"]))
    else:
        enter_area(load_level(VIEW_W, VIEW_H))  # Startgebiet (Höhle, siehe START_AREA in level.py)
    debug = False
    tune_enemy = False                         # F4: +/- wirkt auf den nächsten Gegner statt auf den Spieler
    player_was_dead = False
    pending_area = None                        # Name des Gebiets, zu dem gerade übergeblendet wird
    pending_from = None                        # Gebiet, aus dem man kommt (None = Neuladen / Debug-Wechsel)
    fade = 0
    mode = "menu"                              # "menu" oder "game"
    if start_area in AREA_IDS:                       # vom Editor (F5) gestartet: direkt in die Zone
        enter_area(build_area(start_area, VIEW_W, VIEW_H))
        mode = "game"
        menu.in_game = True
    checkpoint = (getattr(level, "name", None), player.spawn)

    if stand:
        s = stand["spieler"]
        player.souls, player.level = s["seelen"], s["stufe"]
        player.max_hp, player.max_stamina, player.damage_bonus = s["max_hp"], s["max_ausdauer"], s["schaden"]
        player.hp, player.flasks = min(s["hp"], s["max_hp"]), min(s["flaschen"], HEAL_FLASKS)
        player.stamina = float(player.max_stamina)

        def pruefe_ort(eintrag):
            lv = level if eintrag["gebiet"] == level.name else build_area(eintrag["gebiet"], VIEW_W, VIEW_H)
            pos = tuple(eintrag["pos"])
            return pos if gueltig(lv, pos) else lv.player_spawn

        checkpoint = (stand["checkpoint"]["gebiet"], pruefe_ort(stand["checkpoint"]))
        lache = stand["seelenlache"]
        if lache:
            bloodstain = {"area": lache["gebiet"], "pos": pruefe_ort(lache), "souls": lache["seelen"]}
        if checkpoint[0] == level.name:        # am Lagerfeuer weitermachen, sonst am Eingang des Gebiets
            player.teleport(checkpoint[1])
            safe_pos = checkpoint[1]
        menu.in_game = True                    # Menü zeigt "Fortsetzen"

    gespeichert = None

    def sichern():
        """Schreibt den Spielstand, sobald sich etwas Dauerhaftes geändert hat."""
        nonlocal gespeichert, speichern_aktiv
        if getattr(level, "name", None) == "custom":
            speichern_aktiv = False            # "Eigenes Level" ist eine Spielwiese
        if not speichern_aktiv or not getattr(level, "name", None):
            return
        tot = player.state == "dead"           # beim Laden steht man dann wiederbelebt am Lagerfeuer
        daten = {
            "spieler": {"seelen": player.souls, "stufe": player.level, "max_hp": player.max_hp,
                        "max_ausdauer": player.max_stamina, "schaden": player.damage_bonus,
                        "hp": player.max_hp if tot else max(1, player.hp),
                        "flaschen": HEAL_FLASKS if tot else player.flasks},
            "gebiet": checkpoint[0] if tot else level.name,
            "herkunft": None if tot else getattr(level, "came_from", None),
            "checkpoint": {"gebiet": checkpoint[0], "pos": [round(v) for v in checkpoint[1]]},
            "seelenlache": None if not bloodstain else {
                "gebiet": bloodstain["area"], "pos": [round(v) for v in bloodstain["pos"]],
                "seelen": bloodstain["souls"]},
            "besiegt": {g: sorted(k) for g, k in sorted(besiegt.items())},
        }
        if daten != gespeichert:
            gespeichert = daten                # auch bei Fehler merken: nicht jeden Frame neu versuchen
            fehler = spielstand.speichern(daten)
            if fehler:
                print(fehler)

    while True:
        dt = min(clock.tick(FPS), 50)
        events = pygame.event.get()
        if any(e.type == pygame.QUIT for e in events):
            sichern()
            quit_game()

        # ================= Menü =================
        if mode == "menu":
            for e in events:
                result = menu.handle_event(e)
                if result == "quit":
                    quit_game()                # Spielstand wurde beim Öffnen des Menüs geschrieben
                if result and result.startswith("area:"):
                    selected_area = result.split(":", 1)[1]
                    enter_area(build_area(selected_area, VIEW_W, VIEW_H))
                    checkpoint = (selected_area, player.spawn)
                    bloodstain = None
                    mode = "game"
                    menu.in_game = True
                    menu.screen = "main"
                    inp.reset()
                    break
                if result == "play":
                    mode = "game"
                    menu.in_game = True
                    menu.screen = "main"
                    inp.reset()
                    break
            menu.draw(window)
            pygame.display.flip()
            continue

        # ================= Spiel =================
        inp.new_frame()
        for e in events:
            inp.process_event(e)
            if e.type != pygame.KEYDOWN:
                continue
            if e.key == pygame.K_ESCAPE:
                sichern()
                mode = "menu"
                menu.screen = "main"
                menu.sel = 0
                inp.reset()
                break
            if e.key == pygame.K_F1:
                debug = not debug
            if debug and e.key == pygame.K_F5 and not pending_area:
                order = AREA_IDS
                cur = getattr(level, "name", "")
                pending_area = order[(order.index(cur) + 1) % len(order)] if cur in order else "cave"
            if e.key == pygame.K_F6 and getattr(level, "data_driven", False) and not pending_area:
                pending_area = level.name      # Gebiet neu laden (nach Speichern im Editor)
                area_enemies.pop(level.name, None)    # Gegner neu aus der Datei setzen
                besiegt.pop(level.name, None)
                pending_from = None
            if e.key == pygame.K_F3:
                print("FRAME_MS = {")
                for k, d in player.anim.anims.items():
                    if not k.endswith("_rev"):
                        print(f'    "{k}": {d.durations[0]},')
                print("}")
                print("ENEMY_FRAME_MS = {")
                for k, d in enemy_anims.items():
                    print(f'    "{k}": {d.durations[0]},')
                print("}")
                for label, pack in (("ENEMY2_FRAME_MS", enemy2_anims), ("WEREWOLF_FRAME_MS", werewolf_anims)):
                    if pack:
                        print(f"{label} = {{")
                        for k in sorted(pack.real):
                            print(f'    "{k}": {pack[k].durations[0]},')
                        print("}")
            upgrade = {pygame.K_1: "hp", pygame.K_2: "stamina", pygame.K_3: "damage"}.get(e.key)
            if upgrade and player.state in ("free", "rest") and near_fire(player, level):
                player.level_up(upgrade)
            if debug and e.key == pygame.K_F4:
                tune_enemy = not tune_enemy
                print("Tuning-Ziel:", "nächster Gegner" if tune_enemy else "Spieler")
            # Live-Tuning (nur bei aktivem Debug-Modus): + = langsamer, - = schneller
            if debug and e.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS, pygame.K_RIGHTBRACKET):
                a = tune_target(player, enemies, tune_enemy)
                ms = a.set_speed(a.data.durations[0] + 10)
                print(f'{"[Gegner] " if tune_enemy else ""}"{a.key}": {ms},')
            if debug and e.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_SLASH):
                a = tune_target(player, enemies, tune_enemy)
                ms = a.set_speed(a.data.durations[0] - 10)
                print(f'{"[Gegner] " if tune_enemy else ""}"{a.key}": {ms},')
        if mode == "menu":
            continue

        if pending_area:                       # Überblendung zum nächsten Gebiet: das Spiel steht kurz still
            fade = min(255, fade + 12)
            if fade >= 255:
                enter_area(build_area(pending_area, VIEW_W, VIEW_H, pending_from))
                pending_area = None
                pending_from = None
        else:
            fade = max(0, fade - 10)
            title_timer = max(0, title_timer - 1)
            player.update(inp, solids, dt)

            # Aus der Welt gefallen = tot
            if player.rect.top > world_h + 150 and player.state != "dead":
                player.invincible = False
                player.hit_invuln = 0
                player.take_damage(9999)

            # Fallen und Dornen des Gebiets (Level liefert update() und hazard_rects())
            if level:
                level_update = getattr(level, "update", None)
                if level_update:
                    level_update(player)
                hazards = getattr(level, "hazard_rects", None)
                if hazards and player.state != "dead":
                    for rect, dmg in hazards():
                        if player.rect.colliderect(rect):
                            hp_before = player.hp
                            player.take_damage(dmg)
                            if player.hp < hp_before and player.state != "dead":
                                player.vy, player.vx = -5.5, -player.facing * 2.0     # kurzer Rückstoß
                                player.on_ground = False
                            break

            # Schlag des Spielers gegen Gegner + Gegner-KI
            hitbox = player.attack_hitbox()
            for en in enemies:
                en.update(player, solids, dt)
                if (hitbox and id(en) not in player.hit_ids and en.state != "dead"
                        and hitbox.colliderect(en.rect)):
                    player.hit_ids.add(id(en))
                    en.take_hit(player.attack_damage(), player.facing)
                    if en.state == "dead":
                        player.souls += en.SOULS
                        merke_besiegt(getattr(level, "name", None), en)
                        if isinstance(en, Boss):
                            victory_timer = 300

            # Sicherer Boden merken (dort bleiben nach dem Tod die Seelen liegen)
            hazards = getattr(level, "hazard_rects", None)
            if (player.state != "dead" and player.on_ground
                    and not (hazards and any(player.rect.colliderect(r) for r, _ in hazards()))):
                safe_pos = player.rect.midbottom

            # Gerade gestorben: Seelen fallen lassen (alte Lache ist damit verloren)
            here = getattr(level, "name", None)
            if player.state == "dead" and not player_was_dead:
                bloodstain = {"area": here, "pos": safe_pos, "souls": player.souls} if player.souls else None
                player.souls = 0
                if checkpoint[0] == here:
                    player.spawn = checkpoint[1]

            # Eigene Seelen wieder einsammeln
            if (bloodstain and player.state != "dead" and bloodstain["area"] == here
                    and player.rect.colliderect(pygame.Rect(bloodstain["pos"][0] - 10, bloodstain["pos"][1] - 24, 20, 24))):
                player.souls += bloodstain["souls"]
                player.burst(16, (190, 150, 255))
                bloodstain = None

            # Nach dem Wiederbeleben werden die noch lebenden Gegner (und die Fallen) zurückgesetzt.
            # Besiegte Gegner bleiben für immer besiegt.
            revived = player_was_dead and player.state != "dead"
            if revived and checkpoint[0] != here:      # Lagerfeuer liegt in einem anderen Gebiet
                enter_area(build_area(checkpoint[0], VIEW_W, VIEW_H))
                player.teleport(checkpoint[1])
                safe_pos = checkpoint[1]
            elif revived:
                safe_pos = player.rect.midbottom
                for en in enemies:
                    if en.state != "dead":
                        en.respawn()
                reset_traps = getattr(level, "reset_traps", None)
                if reset_traps:
                    reset_traps()
            player_was_dead = player.state == "dead"

            # Rasten am Lagerfeuer: Leben + Flaschen voll, neuer Wiederbelebungspunkt.
            # Rasten holt keine Gegner zurück; besiegte Gegner bleiben auch nach deinem Tod besiegt.
            fire = near_fire(player, level)
            if fire and inp.tapped("interact") and player.state == "free" and player.on_ground:
                player.start_rest()
                player.spawn = (fire[0], fire[1] + 6)
                checkpoint = (getattr(level, "name", None), player.spawn)

            # Ausgang in ein anderes Gebiet
            exit_rect = getattr(level, "exit_rect", None)
            if (exit_rect and getattr(level, "exit_to", None) and player.state != "dead"
                    and player.rect.colliderect(exit_rect)):
                pending_area = level.exit_to
                pending_from = getattr(level, "name", None)

        sichern()

        # Kamera folgt dem Spieler
        cam_x, cam_y = camera(player.rect, world_w, world_h)
        if player.camera_shake:
            cam_x += random.randint(-player.camera_shake, player.camera_shake)
            cam_y += random.randint(-player.camera_shake // 2, player.camera_shake // 2)
            if world_w >= VIEW_W:
                cam_x = max(0, min(world_w - VIEW_W, cam_x))
            if world_h >= VIEW_H:
                cam_y = max(0, min(world_h - VIEW_H, cam_y))

        if level:
            level.draw_background(view, cam_x)
            level.draw_layers(view, cam_x, cam_y, front=False)
        else:                                  # Test-Welt aus Rechtecken
            view.fill((25, 28, 40))
            for s in solids:
                pygame.draw.rect(view, (80, 75, 90), s.move(-cam_x, -cam_y))
        for en in enemies:
            en.draw(view, cam_x, debug, cam_y)
        if bloodstain and bloodstain["area"] == getattr(level, "name", None):
            bx, by = bloodstain["pos"][0] - cam_x, bloodstain["pos"][1] - cam_y
            pygame.draw.circle(view, (110, 70, 200), (bx, by - 8), 6 + (pygame.time.get_ticks() // 300) % 2)
            pygame.draw.circle(view, (230, 210, 255), (bx, by - 8), 3)
        player.draw(view, cam_x, debug, cam_y)
        if level:
            level.draw_layers(view, cam_x, cam_y, front=True)
            level.draw_light(view, cam_x, cam_y, player.rect)
        if debug:                              # grün = Kollision
            for s in solids:
                pygame.draw.rect(view, (0, 220, 0), s.move(-cam_x, -cam_y), 1)

        fire = near_fire(player, level)        # Hinweis am Lagerfeuer
        if fire and player.state == "free" and not pending_area:
            keys = bindings.get("interact")
            label = font.render(f"[{binding_name(keys[0]) if keys else '?'}] Rasten", True, (255, 230, 170))
            view.blit(label, (fire[0] - cam_x - label.get_width() // 2, fire[1] - cam_y - 34))
            menu_text = f"1 Leben  2 Ausdauer  3 Schaden  ({player.level_cost()} Seelen)"
            color = (210, 190, 255) if player.souls >= player.level_cost() else (140, 130, 150)
            label = font.render(menu_text, True, color)
            view.blit(label, ((VIEW_W - label.get_width()) // 2, VIEW_H - 16))

        draw_bar(view, 10, 10, player.max_hp, 8, player.hp, player.max_hp, (180, 40, 40))
        draw_bar(view, 10, 22, player.max_stamina * 4 // 5, 6, player.stamina, player.max_stamina, (60, 170, 60))
        souls = font.render(f"Seelen {player.souls}", True, (220, 205, 255))
        view.blit(souls, (VIEW_W - souls.get_width() - 10, 10))
        for en in enemies:                     # Boss-Leiste unten, sobald er in der Nähe ist
            if isinstance(en, Boss) and en.state != "dead" and abs(en.rect.centerx - player.rect.centerx) < 320:
                name = font.render(en.NAME, True, (240, 220, 200))
                view.blit(name, (90, VIEW_H - 40))
                draw_bar(view, 90, VIEW_H - 28, 300, 7, en.hp, en.MAX_HP, (170, 30, 30))
        for i in range(HEAL_FLASKS):           # Heilflaschen
            pygame.draw.circle(view, (240, 190, 70) if i < player.flasks else (60, 55, 50), (14 + i * 12, 38), 4)
            pygame.draw.circle(view, (20, 20, 20), (14 + i * 12, 38), 4, 1)
        if debug:
            txt = f"{player.state} | {player.anim.key} | frame {player.anim.index + 1}/{len(player.anim.data.frames)}"
            txt += f" | Tuning-Ziel: {'Gegner' if tune_enemy else 'Spieler'}"
            view.blit(font.render(txt, True, (255, 255, 255)), (10, 50))

        pygame.transform.scale(view, window.get_size(), window)
        if title_timer > 0 and getattr(level, "title", ""):     # Gebietsname beim Betreten
            img = title_font.render(level.title, True, (244, 236, 210))
            img.set_alpha(max(0, min(255, title_timer * 3, (200 - title_timer) * 6)))
            window.blit(img, img.get_rect(center=(window.get_width() // 2, 130)))
        death_timer = death_timer + 1 if player.state == "dead" else 0
        if death_timer:
            fade_surf.set_alpha(min(170, death_timer * 3))
            window.blit(fade_surf, (0, 0))
            img = title_font.render("DU BIST GESTORBEN", True, (190, 40, 40))
            window.blit(img, img.get_rect(center=(window.get_width() // 2, window.get_height() // 2 - 30)))
            keys = bindings.get("revive")
            hint = title_font.render(f"[{binding_name(keys[0]) if keys else '?'}] Wiederbeleben", True, (210, 200, 190))
            hint = pygame.transform.smoothscale(hint, (hint.get_width() // 2, hint.get_height() // 2))
            window.blit(hint, hint.get_rect(center=(window.get_width() // 2, window.get_height() // 2 + 30)))
        elif victory_timer:
            victory_timer -= 1
            img = title_font.render("BOSS BESIEGT", True, (240, 200, 90))
            window.blit(img, img.get_rect(center=(window.get_width() // 2, window.get_height() // 3)))
        if fade > 0:
            fade_surf.set_alpha(fade)
            window.blit(fade_surf, (0, 0))
        pygame.display.flip()
