# 2D Souls-like

## In VS Code starten

1. ZIP des Projekts herunterladen und vollständig entpacken.
2. Den entpackten Ordner in VS Code öffnen. Am einfachsten `Spiel.code-workspace` doppelklicken.
3. Links **Ausführen und Debuggen** öffnen, **Spiel starten** auswählen und `F5` drücken.

Alternativ `spiel_es_einfach.py` öffnen und **Python-Datei ausführen** wählen. Das Skript meldet verständlich, wenn Python 3.11 oder ein Paket fehlt. Unter Windows kannst du auch `Spiel starten.cmd` doppelklicken; es installiert fehlende Pakete aus `requirements.txt` und startet danach das Spiel.

Für den Editor in VS Code **Level-Editor starten** wählen. Ein Gebiet direkt öffnen: `python editor.py swamp`.

Gebiete: Höhle -> Wald -> Sumpf -> Dorf -> Frostpass -> Festung -> Feuerreich -> Himmelstempel (Boss).

- Rasten am Lagerfeuer (E) setzt den Wiederbelebungspunkt.
- Gegner geben Seelen. Am Lagerfeuer mit 1/2/3 Leben, Ausdauer oder Schaden steigern.
- Beim Tod bleiben die Seelen liegen. Stirbst du vorher erneut, sind sie weg.
- Gegner haben Haltung (Poise): erst genug Schaden in kurzer Zeit lässt sie zucken.
- Der Spielstand liegt in `daten/spielstand.json` und wird automatisch gespeichert.
  Neues Spiel: diese Datei löschen. Teststarts mit `--area=` und "Eigenes Level" speichern nicht.

## Biom-Gegnergrafiken

Wald und Sumpf erhalten einen Moos-Lizard, das Dorf eine Gorgone, der Frostpass einen Frost-Draken, die Festung einen Dämon, das Feuerreich einen kleinen Feuer-Draken und der Himmelstempel einen Jinn. Die Varianten nutzen die vorhandenen Gegner-Spawns und Kampfregeln.

Das optionale [Free RPG Monster Sprites Pixel Art](https://craftpix.net/freebies/free-rpg-monster-sprites-pixel-art/) Pack lokal laden und dessen `PNG/`-Ordner nach `assets/craftpix_rpg_monsters/PNG/` entpacken. Dieser Ordner wird von Git ignoriert, da die CraftPix-Lizenz die Verwendung im Spiel erlaubt, aber nicht die Weitergabe der Rohgrafiken. Ohne das Pack bleiben die bisherigen Gegnergrafiken aktiv. Siehe die [CraftPix-Lizenz](https://craftpix.net/file-licenses/).

## Tests

```
python -m unittest discover -s tests -v
```
