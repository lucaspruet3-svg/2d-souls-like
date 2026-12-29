"""Biom-spezifische Monster aus dem optional lokal installierten CraftPix-Pack."""

from pathlib import Path
import re

import pygame

from .animation import AnimData
from .gegner import AnimSet, Enemy2


ASSET_ROOT = Path("assets/craftpix_rpg_monsters/PNG")

# Die Varianten nutzen jeweils die schon vorhandenen enemy2-Spawns der Gebiete.
MONSTER_BY_AREA = {
    "forest": "moss_lizard",
    "swamp": "moss_lizard",
    "village": "gorgon",
    "frost": "frost_drake",
    "fortress": "fortress_demon",
    "volcano": "ash_drake",
    "sky": "sky_jinn",
}

PROFILES = {
    "moss_lizard": {
        "folder": "lizard", "height": 58, "hp": 72, "poise": 28,
        "damage": 12, "special_damage": 18, "range": 48, "reach": 48,
        "souls": 55, "walk": "Walk", "attack": "Attack",
    },
    "gorgon": {
        "folder": "medusa", "height": 60, "hp": 86, "poise": 34,
        "damage": 14, "special_damage": 22, "range": 64, "reach": 58,
        "souls": 75, "walk": "Walk", "attack": "Attack", "special": "Stone",
    },
    "frost_drake": {
        "folder": "dragon", "height": 68, "hp": 108, "poise": 48,
        "damage": 20, "special_damage": 25, "range": 60, "reach": 62,
        "souls": 100, "walk": "Walk", "attack": "Attack", "special": "Fire_Attack",
    },
    "fortress_demon": {
        "folder": "demon", "height": 64, "hp": 112, "poise": 52,
        "damage": 22, "special_damage": 28, "range": 58, "reach": 62,
        "souls": 110, "walk": "Walk", "attack": "Attack",
    },
    "ash_drake": {
        "folder": "small_dragon", "height": 52, "hp": 84, "poise": 36,
        "damage": 16, "special_damage": 22, "range": 52, "reach": 54,
        "souls": 70, "walk": "Walk", "attack": "Attack", "special": "Fire_Attack",
    },
    "sky_jinn": {
        "folder": "jinn_animation", "height": 60, "hp": 94, "poise": 40,
        "damage": 16, "special_damage": 23, "range": 78, "reach": 72,
        "souls": 90, "walk": "Flight", "attack": "Magic_Attack", "special": "Attack",
    },
}

_FRAME_MS = {
    "idle": 130, "walk": 105, "run": 85, "attack1": 82, "attack2": 105,
    "hurt": 75, "dead": 110, "fall": 100, "runattack": 75,
}


def _natural_key(path):
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", path.name)]


def _paths(folder, prefix):
    prefix = prefix.lower()
    return sorted((p for p in folder.iterdir()
                   if p.suffix.lower() == ".png" and p.stem.lower().startswith(prefix)
                   and p.stem[len(prefix):].isdigit()), key=_natural_key)


def _load_frames(paths, height):
    """Trim one animation to shared alpha bounds and scale with nearest-neighbour pixels."""
    surfaces = [pygame.image.load(str(path)).convert_alpha() for path in paths]
    bounds = None
    for surface in surfaces:
        visible = surface.get_bounding_rect(min_alpha=1)
        if visible.width and visible.height:
            bounds = visible if bounds is None else bounds.union(visible)
    if bounds is None:
        return []

    bounds = bounds.inflate(8, 6)
    frames = []
    for surface in surfaces:
        crop = bounds.clip(surface.get_rect())
        if crop.width <= 0 or crop.height <= 0:
            continue
        frame = surface.subsurface(crop).copy()
        width = max(1, round(frame.get_width() * height / frame.get_height()))
        frames.append(pygame.transform.scale(frame, (width, height)))
    return frames


def _load_profile(name):
    profile = PROFILES[name]
    folder = ASSET_ROOT / profile["folder"]
    if not folder.is_dir():
        return None

    actions = {
        "idle": _paths(folder, "Idle"),
        "walk": _paths(folder, profile["walk"]),
        "attack1": _paths(folder, profile["attack"]),
        "hurt": _paths(folder, "Hurt"),
        "dead": _paths(folder, "Death"),
    }
    special = _paths(folder, profile["special"]) if profile.get("special") else []
    if not all(actions[key] for key in ("idle", "walk", "attack1", "hurt", "dead")):
        print(f"Biom-Gegner '{name}' unvollständig; nutzt den normalen Gegner 2.")
        return None

    anims = AnimSet()
    for key, paths in actions.items():
        frames = _load_frames(paths, profile["height"])
        if frames:
            anims[key] = AnimData(frames, [_FRAME_MS[key]] * len(frames))

    anims["run"] = anims["walk"]
    anims["fall"] = anims["walk"]
    if special:
        frames = _load_frames(special, profile["height"])
        if frames:
            anims["attack2"] = AnimData(frames, [_FRAME_MS["attack2"]] * len(frames))
    if "attack2" not in anims:
        anims["attack2"] = anims["attack1"]
    anims["runattack"] = anims["attack1"]
    anims.real = frozenset({"idle", "walk", "run", "attack1", "hurt", "dead"}
                           | ({"attack2"} if special and "attack2" in anims else set()))
    return anims


def load_biome_monster_animations():
    """Lädt verfügbare lokale Packs; bei fehlenden Dateien bleiben alle Levels spielbar."""
    loaded = {}
    for name in sorted(set(MONSTER_BY_AREA.values())):
        anims = _load_profile(name)
        if anims:
            loaded[name] = anims
            print(f"Biom-Gegner '{name}' geladen: {PROFILES[name]['folder']}")
    if not loaded:
        print("Keine lokalen Biom-Monster; nutze die bisherigen Gegnergrafiken.")
    return loaded


class BiomeEnemy(Enemy2):
    """Enemy2-Kampfverhalten mit Größe, Haltung, Seelenwert und Schaden je Kreatur."""

    def __init__(self, x, y, anims, profile_name):
        profile = PROFILES[profile_name]
        self.MAX_HP = profile["hp"]
        self.MAX_POISE = profile["poise"]
        self.SOULS = profile["souls"]
        self.ATTACK_RANGE = profile["range"]
        self.REACH = profile["reach"]
        self.ATTACKS = {
            "attack1": {"window": (0.32, 0.68), "damage": profile["damage"], "move": 0.0},
            "attack2": {"window": (0.30, 0.72), "damage": profile["special_damage"], "move": 0.0},
            "runattack": {"window": (0.30, 0.80), "damage": profile["damage"], "move": 0.0},
        }
        self.CHAIN = {"attack1": "attack2"} if "attack2" in anims.real else {}
        self.COMBO_CHANCE = 0.42
        self.COOLDOWN = 58 if "attack2" in anims.real else 52
        super().__init__(x, y, anims)
