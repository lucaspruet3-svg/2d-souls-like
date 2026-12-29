"""Spielstand: Dateiformat und Laden/Speichern im echten Spielablauf (ohne Bildschirm).

Start:  python -m unittest discover -s tests -v
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import pygame                                               # noqa: E402

from quellcode import gegner, hauptspiel, spielstand        # noqa: E402
from quellcode.level import build_area                      # noqa: E402

BEISPIEL = {
    "spieler": {"seelen": 450, "stufe": 2, "max_hp": 115, "max_ausdauer": 110, "schaden": 1.0,
                "hp": 80, "flaschen": 1},
    "gebiet": "forest", "herkunft": "cave",
    "checkpoint": {"gebiet": "cave", "pos": [136, 352]},
    "seelenlache": {"gebiet": "forest", "pos": [200, 352], "seelen": 300},
    "besiegt": {"cave": ["enemy:100:200:0"]},
}


class DateiTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pfad = Path(tmp.name) / "spielstand.json"

    def laden(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return spielstand.laden(self.pfad)

    def test_speichern_und_laden_ergibt_dieselben_daten(self):
        self.assertIsNone(spielstand.speichern(BEISPIEL, self.pfad))
        self.assertEqual(self.laden(), BEISPIEL)
        self.assertEqual(json.loads(self.pfad.read_text("utf-8"))["version"], spielstand.VERSION)
        self.assertEqual([p.name for p in self.pfad.parent.iterdir()], ["spielstand.json"])

    def test_fehlende_datei(self):
        self.assertIsNone(self.laden())

    def test_kaputte_datei_wird_aufgehoben(self):
        for inhalt in (b"", b"{halb", b"\xff\xfe\x00", b"[]", b"null", b"[" * 100000):
            self.pfad.write_bytes(inhalt)
            self.assertIsNone(self.laden(), inhalt[:10])
            self.assertEqual(self.pfad.with_name("spielstand.json.defekt").read_bytes(), inhalt)

    def test_falsche_werte_werden_abgelehnt(self):
        def mit(aendern):
            d = json.loads(json.dumps({"version": spielstand.VERSION, **BEISPIEL}))
            aendern(d)
            return json.dumps(d)

        faelle = [
            lambda d: d.update(version=99),
            lambda d: d.pop("spieler"),
            lambda d: d["spieler"].update(seelen=-5),
            lambda d: d["spieler"].update(seelen="viele"),
            lambda d: d["spieler"].update(max_hp=0),
            lambda d: d["spieler"].update(schaden=float("nan")),
            lambda d: d.update(gebiet="mond"),
            lambda d: d["checkpoint"].update(pos=[1]),
            lambda d: d.update(besiegt={"cave": "alle"}),
        ]
        for i, f in enumerate(faelle):
            self.pfad.write_text(mit(f), "utf-8")
            self.assertIsNone(self.laden(), f"Fall {i}")

    def test_sicherung_springt_ein(self):
        spielstand.speichern(BEISPIEL, self.pfad)
        neu = {**BEISPIEL, "gebiet": "cave"}
        spielstand.speichern(neu, self.pfad)
        self.pfad.write_text("{kaputt", "utf-8")
        self.assertEqual(self.laden(), BEISPIEL)

    def test_schreibfehler_wirft_nicht(self):
        self.pfad.touch()                                  # Datei statt Ordner im Pfad
        fehler = spielstand.speichern(BEISPIEL, self.pfad / "spielstand.json")
        self.assertIsInstance(fehler, str)


class Ende(Exception):
    pass


class Spiel:
    """Zugriff auf das laufende hauptspiel.main() über dessen lokale Variablen."""

    def __init__(self, frame):
        self.f = frame

    def __getattr__(self, name):
        return self.f.f_locals[name]


def spielen(ablauf, argv=()):
    """Startet main() und führt `ablauf` aus (Generator, jedes yield = ein Frame)."""
    echt = pygame.display.flip
    lauf = None

    def flip():
        nonlocal lauf
        echt()
        if lauf is None:
            lauf = ablauf(Spiel(sys._getframe(1)))
        try:
            next(lauf)
        except StopIteration:
            raise Ende

    alt_argv, sys.argv = sys.argv, ["main.py", *argv]
    pygame.display.flip = flip
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            hauptspiel.main()
    except Ende:
        pass
    finally:
        pygame.display.flip = echt
        sys.argv = alt_argv


def taste(key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))


def warte(n):
    for _ in range(n):
        yield


def ins_spiel(s):
    """Aus dem Startmenü ins Spiel (Enter auf dem ersten Eintrag)."""
    taste(pygame.K_RETURN)
    yield from warte(3)
    assert s.mode == "game"


def sterben(s):
    s.player.hit_invuln = 0
    s.player.invincible = False
    s.player.take_damage(9999)
    yield from warte(3)


def wechsle(s, gebiet, von):
    s.enter_area(build_area(gebiet, hauptspiel.VIEW_W, hauptspiel.VIEW_H, von))
    yield from warte(3)


def rasten(s):
    """An das zweite Lagerfeuer des Gebiets gehen und E drücken."""
    fx, fy = s.level.fires[1]
    s.player.teleport((fx, fy + 6))
    yield from warte(5)
    taste(pygame.K_e)
    yield from warte(3)


class SpielablaufTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        alt = spielstand.PFAD
        spielstand.PFAD = self.pfad = Path(tmp.name) / "spielstand.json"
        self.addCleanup(setattr, spielstand, "PFAD", alt)

    def datei(self):
        return json.loads(self.pfad.read_text("utf-8"))

    def test_fortschritt_ueberlebt_neustart(self):
        merken = {}

        def erster(s):
            yield from ins_spiel(s)
            s.player.souls = 500
            yield from rasten(s)
            yield from warte(hauptspiel.REST_FRAMES + 5)
            taste(pygame.K_1)
            yield from warte(3)
            tot = s.enemies[0]
            tot.hp = 1
            s.player.hit_invuln = 999
            s.player.teleport((tot.rect.left - 12, tot.rect.bottom))
            s.player.facing = 1
            s.player.state, s.player.attack_step = "attack", 1
            s.player.hit_ids.clear()
            s.player.anim.play("AttackNoMovement", loop=False, restart=True)
            yield from warte(40)
            assert tot.state == "dead", "Gegner wurde nicht getroffen"
            merken.update(seelen=s.player.souls, checkpoint=s.checkpoint, kennung=tot.kennung)

        def zweiter(s):
            yield from ins_spiel(s)
            p = s.player
            self.assertEqual((p.souls, p.level, p.max_hp), (merken["seelen"], 1, 115))
            self.assertEqual(s.checkpoint, merken["checkpoint"])
            self.assertEqual(p.rect.midbottom, merken["checkpoint"][1])
            tote = [e for e in s.enemies if e.state == "dead"]
            self.assertEqual([e.kennung for e in tote], [merken["kennung"]])
            self.assertTrue(tote[0].anim.done)

        spielen(erster)
        spielen(zweiter)

    def test_aktuelles_gebiet_ohne_sofortigen_rueckwechsel(self):
        def erster(s):
            yield from ins_spiel(s)
            yield from wechsle(s, "forest", "cave")

        def zweiter(s):
            yield from ins_spiel(s)
            yield from warte(60)
            self.assertEqual(s.level.name, "forest")
            self.assertEqual(s.checkpoint[0], "cave")

        spielen(erster)
        spielen(zweiter)

    def test_beenden_auf_dem_todesbildschirm(self):
        merken = {}

        def erster(s):
            yield from ins_spiel(s)
            yield from wechsle(s, "forest", "cave")
            s.player.souls = 300
            yield from warte(10)
            yield from sterben(s)
            merken["lache"] = dict(s.bloodstain)

        def zweiter(s):
            yield from ins_spiel(s)
            self.assertNotEqual(s.player.state, "dead")
            self.assertEqual((s.player.souls, s.player.hp), (0, s.player.max_hp))
            self.assertEqual(s.level.name, "cave")
            self.assertEqual(s.bloodstain, merken["lache"])
            yield from wechsle(s, "forest", "cave")
            s.player.teleport(merken["lache"]["pos"])
            yield from warte(3)
            self.assertEqual(s.player.souls, 300)

        def dritter(s):
            yield from ins_spiel(s)
            self.assertEqual(s.player.souls, 300)
            self.assertIsNone(s.bloodstain)

        spielen(erster)
        spielen(zweiter)
        spielen(dritter)

    def test_wiederbeleben_wird_gespeichert(self):
        def erster(s):
            yield from ins_spiel(s)
            yield from rasten(s)
            yield from warte(hauptspiel.REST_FRAMES + 5)
            yield from wechsle(s, "forest", "cave")
            yield from sterben(s)
            taste(pygame.K_t)
            yield from warte(5)
            self.assertEqual((s.player.state != "dead", s.level.name), (True, "cave"))

        spielen(erster)
        d = self.datei()
        self.assertEqual(d["gebiet"], "cave")
        self.assertEqual(d["spieler"]["hp"], d["spieler"]["max_hp"])

    def test_boss_bleibt_besiegt(self):
        def erster(s):
            yield from ins_spiel(s)
            yield from wechsle(s, "sky", "volcano")
            boss = next(e for e in s.enemies if isinstance(e, gegner.Boss))
            boss.take_hit(9999, 1)
            s.merke_besiegt("sky", boss)
            yield from warte(3)

        def zweiter(s):
            yield from ins_spiel(s)
            boss = next(e for e in s.enemies if isinstance(e, gegner.Boss))
            self.assertEqual(boss.state, "dead")

        spielen(erster)
        spielen(zweiter)

    def test_kaputter_spielstand_startet_neu(self):
        self.pfad.write_text("{kaputt", "utf-8")

        def lauf(s):
            yield from ins_spiel(s)
            self.assertEqual((s.player.souls, s.level.name), (0, "cave"))

        spielen(lauf)

    def test_position_ausserhalb_der_welt(self):
        d = json.loads(json.dumps(BEISPIEL))
        d.update(gebiet="cave", checkpoint={"gebiet": "cave", "pos": [999999, -50]})
        spielstand.speichern(d, self.pfad)

        def lauf(s):
            yield from ins_spiel(s)
            yield from warte(30)
            self.assertTrue(0 <= s.player.rect.centerx <= s.world_w)
            self.assertNotEqual(s.player.state, "dead")

        spielen(lauf)

    def test_teststart_und_eigenes_level_lassen_den_spielstand_in_ruhe(self):
        spielstand.speichern(BEISPIEL, self.pfad)
        vorher = self.pfad.read_bytes()

        def direkt(s):
            s.player.souls = 77
            yield from warte(5)

        def eigenes(s):
            taste(pygame.K_DOWN)
            taste(pygame.K_RETURN)
            yield from warte(3)
            self.assertEqual(s.level.name, "custom")
            s.player.souls = 77
            yield from warte(5)

        spielen(direkt, ["--area=swamp"])
        self.assertEqual(self.pfad.read_bytes(), vorher)
        spielen(eigenes)
        self.assertEqual(self.pfad.read_bytes(), vorher)


if __name__ == "__main__":
    unittest.main()
