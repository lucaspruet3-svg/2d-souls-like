"""
Animationen: Tempi (ms pro Frame) und GIF-Loader/Animator

Zusammengelegt aus: anim_speeds.py, animation.py
"""

from pathlib import Path

import pygame
from PIL import Image, ImageSequence


# ==================================================================================================
# ehemals anim_speeds.py
# ==================================================================================================

# Dauer pro Frame in Millisekunden. Höherer Wert = langsamere Animation.
# Schlüssel = GIF-Name ohne führende __ und ohne .gif
#
# TIPP: Im Spiel mit + / - das Tempo live ändern, mit F3 wird der komplette
# Block in der Konsole ausgegeben. Den kannst du hier einfach einkopieren.

DEFAULT_FRAME_MS = 100

FRAME_MS = {
    # --- HIER DEINE BISHER EINGESTELLTEN WERTE EINTRAGEN ---
    "Idle": 120,
    "Run": 80,
    "Jump": 100,
    "Fall": 100,
    "Roll": 60,
    "AttackNoMovement": 70,

    # --- neu (Startwerte, bitte im Spiel nachjustieren) ---
    "JumpFallInbetween": 80,
    "Attack2NoMovement": 70,
    "Crouch": 120,
    "CrouchTransition": 70,
    "CrouchWalk": 100,
    "CrouchAttack": 70,
    "Slide": 100,
    "SlideTransitionStart": 60,
    "SlideTransitionEnd": 60,
    "Dash": 100,
    "Hit": 80,
    "DeathNoMovement": 100,
    "TurnAround": 60,

    # --- Wand (Startwerte)
    "WallHang": 100,
    "WallSlide": 100,
    "WallClimbNoMovement": 90,
}

# Gegner (Schlüssel = Stichwort aus dem Dateinamen: enemy.attack.gif -> "attack")
ENEMY_FRAME_MS = {
    "idle": 120,
    "run": 80,
    "attack": 80,
    "hit": 80,
    "death": 100,
}


# ==================================================================================================
# ehemals animation.py
# ==================================================================================================
# Animationen: GIFs laden und abspielen (gemeinsam für Spieler und Gegner).

class AnimData:
    """Alle Frames + Dauer (ms) einer GIF-Datei."""

    def __init__(self, frames, durations):
        self.frames = frames
        self.durations = durations
        self.total = sum(durations)


def load_gif(path: Path, fixed_ms: int) -> AnimData:
    """Lädt ein GIF. Die Frame-Dauer wird fest vorgegeben (GIF-Zeiten sind oft unbrauchbar)."""
    with Image.open(path) as img:
        frames = []
        for frame in ImageSequence.Iterator(img):
            rgba = frame.convert("RGBA")
            surf = pygame.image.frombuffer(rgba.tobytes(), rgba.size, "RGBA").convert_alpha()
            frames.append(surf)
    return AnimData(frames, [fixed_ms] * len(frames))


class Animator:
    def __init__(self, anims):
        self.anims = anims
        self.key = None
        self.data = None
        self.index = 0
        self.timer = 0.0
        self.loop = True
        self.done = False

    def play(self, key, loop=True, restart=False):
        if key == self.key and not restart:
            return
        self.key, self.data = key, self.anims[key]
        self.index, self.timer = 0, 0.0
        self.loop, self.done = loop, False

    def update(self, dt_ms):
        if self.done:
            return
        self.timer += dt_ms
        while self.timer >= self.data.durations[self.index]:
            self.timer -= self.data.durations[self.index]
            if self.index + 1 >= len(self.data.frames):
                if self.loop:
                    self.index = 0
                else:
                    self.done = True
                    return
            else:
                self.index += 1

    def set_speed(self, ms):
        """Frame-Dauer der aktuellen Animation live ändern (Tuning)."""
        ms = max(10, ms)
        self.data.durations = [ms] * len(self.data.frames)
        self.data.total = ms * len(self.data.frames)
        self.timer = 0.0
        return ms

    @property
    def progress(self):
        """0.0 bis 1.0: wie weit ist die Animation?"""
        return self.index / len(self.data.frames)

    @property
    def frame(self):
        return self.data.frames[self.index]
