"""Lokaler Spielstand (daten/spielstand.json).

Versioniertes JSON. Geschrieben wird erst in eine Temp-Datei, die dann die alte ersetzt; der
vorige Stand bleibt als .bak erhalten. Ist die Datei beschädigt, wird sie als .defekt aufgehoben
und die Sicherung geladen; geht auch das nicht, beginnt ein neues Spiel.
Zurücksetzen: spielstand.json löschen.
"""
import json
import math
import os
from pathlib import Path

from .leveldaten import AREA_IDS, DATA_DIR

VERSION = 1
PFAD = DATA_DIR / "spielstand.json"


def _neben(pfad, endung):
    return pfad.with_name(pfad.name + endung)


def _zahl(wert, minimum=-10**7, maximum=10**7, ganz=True):
    typen = (int,) if ganz else (int, float)
    if isinstance(wert, bool) or not isinstance(wert, typen):
        raise ValueError(f"keine Zahl: {wert!r}")
    if not math.isfinite(wert) or not minimum <= wert <= maximum:
        raise ValueError(f"Zahl außerhalb des Bereichs: {wert!r}")
    return wert


def _gebiet(wert):
    if wert not in AREA_IDS:
        raise ValueError(f"unbekanntes Gebiet: {wert!r}")
    return wert


def _pos(wert):
    if not isinstance(wert, list) or len(wert) != 2:
        raise ValueError(f"keine Position: {wert!r}")
    return [_zahl(wert[0]), _zahl(wert[1])]


def _pruefen(roh):
    """Gibt die geprüften Daten zurück oder wirft ValueError/KeyError/TypeError."""
    if roh["version"] != VERSION:
        raise ValueError(f"unbekannte Version: {roh['version']!r}")
    s, lache = roh["spieler"], roh["seelenlache"]
    besiegt = {}
    for gebiet, kennungen in roh["besiegt"].items():
        if not isinstance(kennungen, list) or not all(isinstance(k, str) for k in kennungen):
            raise ValueError("Liste besiegter Gegner ist ungültig")
        besiegt[_gebiet(gebiet)] = kennungen
    return {
        "spieler": {
            "seelen": _zahl(s["seelen"], 0, 10**9),
            "stufe": _zahl(s["stufe"], 0, 1000),
            "max_hp": _zahl(s["max_hp"], 1, 100000),
            "max_ausdauer": _zahl(s["max_ausdauer"], 1, 100000),
            "schaden": _zahl(s["schaden"], 0.1, 1000, ganz=False),
            "hp": _zahl(s["hp"], 1, 100000),
            "flaschen": _zahl(s["flaschen"], 0, 100),
        },
        "gebiet": _gebiet(roh["gebiet"]),
        "herkunft": None if roh["herkunft"] is None else _gebiet(roh["herkunft"]),
        "checkpoint": {"gebiet": _gebiet(roh["checkpoint"]["gebiet"]), "pos": _pos(roh["checkpoint"]["pos"])},
        "seelenlache": None if lache is None else {
            "gebiet": _gebiet(lache["gebiet"]), "pos": _pos(lache["pos"]), "seelen": _zahl(lache["seelen"], 1, 10**9)},
        "besiegt": besiegt,
    }


def _lesen(pfad):
    return _pruefen(json.loads(pfad.read_text(encoding="utf-8")))


# RecursionError: absurd tief verschachteltes JSON
_FEHLER = (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError)


def laden(pfad=None):
    """Spielstand als dict, oder None (= neues Spiel). Wirft nie wegen einer schlechten Datei."""
    pfad = Path(pfad or PFAD)
    if not pfad.exists():
        return None
    try:
        return _lesen(pfad)
    except _FEHLER as err:
        print(f"Spielstand unlesbar ({type(err).__name__}: {err}), aufgehoben als {pfad.name}.defekt")
    try:
        os.replace(pfad, _neben(pfad, ".defekt"))
    except OSError as err:
        print("Defekter Spielstand konnte nicht umbenannt werden:", err)
    try:
        daten = _lesen(_neben(pfad, ".bak"))
        print("Sicherung des Spielstands geladen.")
        return daten
    except _FEHLER:
        return None


def speichern(daten, pfad=None):
    """Rückgabe: Fehlermeldung oder None."""
    pfad = Path(pfad or PFAD)
    tmp = _neben(pfad, ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": VERSION, **daten}, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        try:
            _lesen(pfad)                               # nur einen heilen Stand als Sicherung behalten
        except _FEHLER:
            pass
        else:
            os.replace(pfad, _neben(pfad, ".bak"))
        os.replace(tmp, pfad)
    except OSError as err:
        return f"Speichern fehlgeschlagen: {err}"
    return None
