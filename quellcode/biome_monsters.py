"""Biom-Gegner: lokale CraftPix-Animationen oder eigene, eingebaute Pixel-Sprites."""

from pathlib import Path
import re

import pygame

from .animation import AnimData
from .gegner import AnimSet, Enemy2


ASSET_ROOT = Path("assets/craftpix_rpg_monsters/PNG")

# Die Varianten nutzen jeweils die schon vorhandenen enemy2-Spawns der Gebiete.
MONSTER_BY_AREA = {
    "forest": "briar_stag",
    "swamp": "moss_lizard",
    "village": "gorgon",
    "frost": "frost_drake",
    "fortress": "fortress_demon",
    "volcano": "ash_drake",
    "sky": "sky_jinn",
}

PROFILES = {
    "briar_stag": {
        "folder": "built_in_forest_spirit", "height": 62, "hp": 82, "poise": 32,
        "damage": 13, "special_damage": 20, "range": 54, "reach": 52,
        "souls": 65, "walk": "Walk", "attack": "Attack",
    },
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


def _procedural_sprite(name, pose, frame, height):
    """Kleine, eigenständige Pixel-Kreatur als verlässlicher Download-Fallback."""
    image = pygame.Surface((96, 96), pygame.SRCALPHA)
    palettes = {
        "briar_stag": ((44, 68, 47), (91, 126, 67), (155, 176, 88), (236, 208, 112)),
        "moss_lizard": ((49, 91, 61), (91, 137, 68), (172, 190, 94), (218, 227, 119)),
        "gorgon": ((73, 47, 91), (133, 82, 145), (70, 174, 151), (243, 203, 121)),
        "frost_drake": ((48, 77, 111), (94, 146, 183), (171, 221, 235), (231, 248, 255)),
        "fortress_demon": ((91, 39, 43), (157, 59, 49), (208, 112, 65), (255, 195, 91)),
        "ash_drake": ((111, 48, 32), (192, 81, 39), (235, 137, 57), (255, 218, 113)),
        "sky_jinn": ((39, 68, 96), (59, 130, 157), (106, 211, 199), (231, 252, 226)),
    }
    dark, body, detail, glow = palettes[name]
    bob = (frame % 2) * 2 if pose in ("idle", "walk") else 0
    y = -bob if name == "sky_jinn" else bob
    if pose == "dead":
        y += 7
    pg = pygame.draw
    pg.ellipse(image, (12, 14, 17, 150), (13, 80, 72, 10))

    if name == "briar_stag":
        # A bark-plated forest guardian with antlers, leaf mantle and root-like legs.
        pg.polygon(image, dark, [(27, 45+y), (35, 38+y), (60, 39+y), (72, 49+y),
                                 (67, 63+y), (37, 66+y), (26, 57+y)])
        pg.polygon(image, body, [(31, 45+y), (40, 41+y), (58, 42+y), (66, 51+y),
                                 (61, 59+y), (39, 61+y), (31, 55+y)])
        pg.rect(image, dark, (38, 60+y, 9, 20)); pg.rect(image, dark, (55, 59+y, 9, 21))
        pg.rect(image, detail, (35, 78+y, 16, 5)); pg.rect(image, detail, (53, 78+y, 16, 5))
        pg.ellipse(image, body, (46, 26+y, 24, 21))
        pg.polygon(image, detail, [(51, 30+y), (43, 13+y), (48, 17+y), (51, 6+y),
                                   (55, 17+y), (65, 8+y), (62, 20+y), (72, 16+y), (67, 31+y)])
        pg.ellipse(image, dark, (61, 34+y, 15, 11))
        pg.rect(image, glow, (68, 35+y, 4, 3))
        pg.polygon(image, detail, [(25, 45+y), (18, 54+y), (27, 58+y), (34, 49+y)])
        pg.polygon(image, detail, [(58, 47+y), (70, 43+y), (66, 53+y), (58, 55+y)])
    elif name in ("moss_lizard", "frost_drake", "ash_drake"):
        # Low reptile body, tail, four feet and a recognizable head profile.
        pg.polygon(image, dark, [(20, 60+y), (8, 70+y), (22, 68+y), (35, 60+y)])
        pg.ellipse(image, dark, (20, 48+y, 52, 27))
        pg.ellipse(image, body, (23, 45+y, 48, 26))
        pg.ellipse(image, body, (58, 42+y, 25, 21))
        pg.polygon(image, body, [(72, 50+y), (89, 55+y), (88, 61+y), (70, 61+y)])
        for leg_x, leg_y in ((28, 63), (40, 63), (60, 62), (70, 60)):
            pg.rect(image, dark, (leg_x, leg_y+y, 7, 17))
            pg.rect(image, detail, (leg_x-2, leg_y+13+y, 11, 5))
        pg.polygon(image, detail, [(28, 49+y), (34, 39+y), (39, 50+y), (45, 37+y), (50, 49+y)])
        pg.ellipse(image, detail, (35, 53+y, 25, 8))
        pg.rect(image, glow, (76, 48+y, 5, 4))
        pg.rect(image, dark, (83, 58+y, 6, 2))
        if name == "frost_drake":
            pg.polygon(image, detail, [(42, 48+y), (33, 24+y), (54, 43+y), (61, 20+y), (67, 45+y)])
            pg.polygon(image, glow, [(31, 26+y), (36, 34+y), (38, 29+y)])
            pg.polygon(image, glow, [(60, 22+y), (63, 34+y), (67, 28+y)])
        elif name == "ash_drake":
            pg.polygon(image, dark, [(42, 49+y), (35, 31+y), (56, 44+y), (69, 29+y), (67, 49+y)])
            pg.line(image, glow, (35, 37+y), (54, 47+y), 3)
        else:
            pg.polygon(image, glow, [(39, 44+y), (42, 38+y), (45, 45+y)])
            pg.polygon(image, glow, [(52, 46+y), (56, 40+y), (59, 47+y)])
    elif name == "gorgon":
        # Armored torso and a crown of living serpents.
        pg.polygon(image, dark, [(35, 48+y), (62, 48+y), (69, 71+y), (27, 71+y)])
        pg.polygon(image, body, [(39, 43+y), (59, 43+y), (63, 63+y), (34, 63+y)])
        pg.rect(image, dark, (40, 62+y, 8, 19)); pg.rect(image, dark, (53, 62+y, 8, 19))
        pg.rect(image, detail, (37, 78+y, 14, 5)); pg.rect(image, detail, (51, 78+y, 14, 5))
        pg.circle(image, body, (49, 35+y), 12)
        pg.arc(image, detail, (28, 14+y, 43, 36), 0.1, 3.0, 5)
        pg.arc(image, detail, (42, 11+y, 39, 36), 0.2, 3.1, 5)
        for sx, sy in ((35, 26), (43, 19), (54, 20), (62, 27)):
            pg.line(image, detail, (sx, sy+y), (sx+5, sy-10+y), 4)
            pg.circle(image, glow, (sx+5, sy-10+y), 3)
        pg.rect(image, glow, (54, 33+y, 4, 3))
    elif name == "fortress_demon":
        # Heavy plated body, horned helm and angular shoulders.
        pg.polygon(image, dark, [(26, 43+y), (40, 37+y), (61, 37+y), (75, 48+y),
                                 (70, 67+y), (61, 72+y), (35, 72+y), (25, 62+y)])
        pg.polygon(image, body, [(31, 44+y), (43, 40+y), (60, 42+y), (68, 52+y),
                                 (64, 65+y), (38, 66+y), (30, 58+y)])
        pg.rect(image, dark, (36, 64+y, 11, 17)); pg.rect(image, dark, (55, 64+y, 11, 17))
        pg.rect(image, detail, (33, 78+y, 17, 5)); pg.rect(image, detail, (52, 78+y, 17, 5))
        pg.circle(image, body, (49, 32+y), 14)
        pg.polygon(image, detail, [(37, 25+y), (28, 10+y), (44, 21+y), (47, 15+y), (52, 22+y),
                                   (67, 9+y), (61, 28+y)])
        pg.polygon(image, dark, [(27, 48+y), (17, 40+y), (34, 43+y), (38, 55+y)])
        pg.polygon(image, dark, [(68, 47+y), (81, 39+y), (73, 57+y), (64, 57+y)])
        pg.rect(image, glow, (55, 31+y, 6, 4))
    else:  # sky_jinn
        # Floating spirit in a tapered mantle with a bright face and orbiting runes.
        pg.polygon(image, dark, [(32, 43+y), (39, 34+y), (58, 34+y), (66, 45+y),
                                 (73, 68+y), (60, 78+y), (48, 69+y), (35, 80+y), (23, 70+y)])
        pg.polygon(image, body, [(36, 43+y), (41, 37+y), (57, 37+y), (63, 48+y),
                                 (67, 65+y), (58, 72+y), (47, 64+y), (36, 73+y), (29, 66+y)])
        pg.polygon(image, dark, [(35, 40+y), (39, 23+y), (49, 17+y), (60, 24+y), (66, 42+y), (55, 36+y), (43, 36+y)])
        pg.ellipse(image, glow, (44, 29+y, 13, 9))
        pg.line(image, detail, (30, 47+y), (18, 60+y), 4)
        pg.line(image, detail, (63, 47+y), (77, 57+y), 4)
        pg.circle(image, glow, (20, 59+y), 4)
        pg.circle(image, glow, (76, 57+y), 3)

    if pose == "hurt":
        pg.line(image, (255, 230, 185), (22, 34), (75, 70), 3)
    if pose == "dead":
        pg.line(image, (84, 86, 89), (18, 75), (69, 79), 5)

    bounds = image.get_bounding_rect()
    if bounds.width and bounds.height:
        image = image.subsurface(bounds.inflate(4, 4).clip(image.get_rect())).copy()
    width = max(1, round(image.get_width() * height / image.get_height()))
    return pygame.transform.scale(image, (width, height))


def _fallback_profile(name):
    height = PROFILES[name]["height"]
    anims = AnimSet()
    anims["idle"] = AnimData([_procedural_sprite(name, "idle", i, height) for i in range(2)], [240, 240])
    anims["walk"] = AnimData([_procedural_sprite(name, "walk", i, height) for i in range(2)], [150, 150])
    anims["run"] = anims["walk"]
    anims["attack1"] = AnimData([_procedural_sprite(name, "attack", i, height) for i in range(3)], [85, 85, 85])
    anims["attack2"] = AnimData([_procedural_sprite(name, "attack", i + 1, height) for i in range(3)], [90, 90, 90])
    anims["runattack"] = anims["attack1"]
    anims["hurt"] = AnimData([_procedural_sprite(name, "hurt", 0, height)], [160])
    anims["dead"] = AnimData([_procedural_sprite(name, "dead", 0, height)], [240])
    anims["fall"] = anims["walk"]
    anims.real = frozenset({"idle", "walk", "run", "attack1", "attack2", "runattack", "hurt", "dead", "fall"})
    return anims


def load_biome_monster_animations():
    """Lädt lokale Packs und erstellt für fehlende Packs unverwechselbare Pixel-Gegner."""
    loaded = {}
    for name in sorted(set(MONSTER_BY_AREA.values())):
        anims = _load_profile(name)
        if not anims:
            anims = _fallback_profile(name)
            print(f"Biom-Gegner '{name}': eingebauter Pixel-Sprite")
        else:
            print(f"Biom-Gegner '{name}' geladen: {PROFILES[name]['folder']}")
        loaded[name] = anims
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
