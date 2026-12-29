# 2D Souls-like

```
pip install -r requirements.txt
python main.py                 # Spiel
python editor.py swamp         # Level-Editor
```

Gebiete: Höhle -> Wald -> Sumpf -> Dorf -> Frostpass -> Festung -> Feuerreich -> Himmelstempel (Boss).

- Rasten am Lagerfeuer (E) setzt den Wiederbelebungspunkt.
- Gegner geben Seelen. Am Lagerfeuer mit 1/2/3 Leben, Ausdauer oder Schaden steigern.
- Beim Tod bleiben die Seelen liegen. Stirbst du vorher erneut, sind sie weg.
- Gegner haben Haltung (Poise): erst genug Schaden in kurzer Zeit lässt sie zucken.
- Der Spielstand liegt in `daten/spielstand.json` und wird automatisch gespeichert.
  Neues Spiel: diese Datei löschen. Teststarts mit `--area=` und "Eigenes Level" speichern nicht.

## Tests

```
python -m unittest discover -s tests -v
```
