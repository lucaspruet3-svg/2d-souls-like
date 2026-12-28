Du bist ein erfahrener Python-/pygame-Entwickler und Leveldesigner. Ich gebe dir den kompletten Quellcode meines 2D-Souls-like-Platformers (pygame, deutsche Kommentare) mit einer gerade gebauten Weltreise aus 8 Gebieten. Bitte prüfe, verbessere und erweitere sie.

## Projekt
- main.py startet das Spiel, editor.py den Level-Editor. quellcode/ enthält hauptspiel.py (Spieler, Schleife), gebiete.py (CustomLevel: baut jedes Gebiet aus JSON, Rendering, Licht, Fallen), leveldaten.py (Gebietsliste, Blöcke, Objekte, Laden/Speichern), blocks.py (Block-Texturen), leveleditor.py, level.py (build_area), gegner.py, steuerung.py, animation.py.
- Level liegen in daten/level_<gebiet>.json: w, h, sky (day|dusk|night), bg (forest|cave|cave_img), dark (0-255), title, tiles (eine Textzeile pro Reihe, ein Zeichen pro 16x16-Kachel, "." = Luft), objects ([{type,x,y}], bei Ausgängen zusätzlich "to").
- Ein Objekt steht auf der Luftkachel direkt über dem Boden. Ausgang = 2 Kacheln breit, 3 hoch (x,y = linke untere Kachel), Ankunft am Ausgang, der zurück ins Herkunftsgebiet führt.
- Weltreise-Kette: cave -> forest -> swamp -> village -> frost -> fortress -> volcano -> sky. "custom" ist mein freies Level und bleibt unangetastet.
- werkzeuge/welt_bauen.py erzeugt die sechs neuen Level per Code (Baukasten-Klasse B). werkzeuge/pruefen.py simuliert die Spielerphysik und prüft per Breitensuche, ob Ausgänge, Lagerfeuer und Gegner erreichbar sind (ohne Dash/Wandsprung). daten/ und vorschau/ enthalten die fertigen Level und Übersichtsbilder.

## Physik (aus hauptspiel.py) für Leveldesign
Hitbox 20x38 px, Schwerkraft 0.5, Sprung -9 (Sprunghöhe ca. 4,7 Kacheln, sicher 3), Lauftempo 2,2 px/Frame (flache Sprungweite ca. 4,7 Kacheln, sicher 3), Fallen ohne Fallschaden, Absturz unter die Welt = Tod, Gegner: Werwolf Hitbox 80x50, Gegner 2 ca. 20x36+, Gegner 1 30x56, Patrouille bis ca. 90 px. Faustregeln: Gänge mit Schadensblöcken am Boden brauchen mind. 7 Zeilen Luft (sonst kann man nicht darüber springen), sonst mind. 4 Zeilen; Gegner brauchen ebenen Boden (Werwolf ca. 11 Kacheln, Gegner 2 ca. 7); Lagerfeuer als Checkpoint alle 60-80 Kacheln.

## Aufgaben (bitte in dieser Reihenfolge)
1. **Code-Review** der geänderten Dateien (leveldaten.py, blocks.py, level.py, hauptspiel.py, gebiete.py, leveleditor.py). Suche echte Fehler: feste Gebietsnamen, die ich übersehen habe (z. B. "cave"/"forest"/"custom"), Abstürze bei den neuen Blöcken 1, 2, 3, 4, Y, 8, Fehler in der Ausgangs-/Spawn-Logik, Editor-Probleme mit 9 Zonen. Ich konnte pygame beim Bauen nicht ausführen, achte also besonders auf Laufzeitfehler.
2. **Level prüfen**: Lies die JSON-Dateien und werkzeuge/pruefen.py, finde Stellen, die unfair, unspielbar oder optisch schwach sind (schwebende Blöcke, leere Strecken, zu wenig Abwechslung, Gegnergruppen ohne Rückzugsraum, Hindernisse ohne Fluchtweg). Verbessere pruefen.py, falls es etwas Wichtiges übersieht.
3. **Level verbessern und weiterbauen**: mehr Vertikalität (Abkürzungen, die man erst später öffnet, geheime Nischen), bessere Rhythmik (Ruhe, Falle, Kampf, Checkpoint), mehr Deko (nur vorhandene Blöcke/Objekte oder neue, siehe unten). Das Feuerreich und der Sumpf sind noch recht flach. Der Himmelstempel hat noch keinen Ausgang, bau einen sinnvollen Abschluss (z. B. Schatzkammer oder Rückweg).
4. **Neue Blöcke/Objekte** nur, wenn sie ohne Physik-Umbau funktionieren: Zeichen in leveldaten.py (BLOCKS, BLOCK_GROUPS, BLOCK_INFO), Textur in blocks.py (TILE_GENERATORS, EDGE_HL/EDGE_DARK, MINI_COL). Freie Zeichen: 5, 6, 7, 9.

## Regeln
- Änderungen an den Level-Dateien bitte als Änderung von werkzeuge/welt_bauen.py (damit sie reproduzierbar bleiben) UND als fertige JSON-Dateien liefern. Nach jeder Änderung muss `python werkzeuge/pruefen.py` für alle Gebiete OK melden. Führe das selbst aus, wenn du Code ausführen kannst, sonst argumentiere nachvollziehbar.
- Speicherformat, Dateinamen und die Kettenreihenfolge der Gebiete nicht ändern. custom_level.json nicht anfassen.
- Vollständige geänderte Dateien ausgeben, keine Ausschnitte. Deutsche Kommentare im Stil des Projekts.
- Erst eine kurze Liste der gefundenen Probleme (nach Wichtigkeit), dann die Änderungen, dann was ich selbst im Spiel testen muss.
