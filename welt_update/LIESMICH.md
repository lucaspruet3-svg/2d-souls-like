# Weltreise-Update

Die Welt besteht jetzt aus 8 Gebieten, die du der Reihe nach durchquerst (rechts raus = weiter, links raus = zurück):

    Höhle -> Wald -> Sumpf -> Dorf -> Frostpass -> Festung -> Feuerreich -> Himmelstempel
                                                                (+ "Eigenes" = dein freies Level, unverändert)

| Gebiet | Datei | Größe | Stimmung | Besonderheit |
|---|---|---|---|---|
| Sumpf | level_swamp.json | 250x30 | Abend | Säurebecken mit Planken, Dornen, Wurzeltunnel, Watbecken |
| Dorf | level_village.json | 250x30 | Nacht | Häuser mit Treppendächern, Fluss, Kirchturm mit Lagerfeuer, Friedhof |
| Frostpass | level_frost.json | 260x34 | Nacht | Aufstieg, Eisbrücke über Spitzenschlucht, Eishöhle mit Stalaktit-Fallen |
| Festung | level_fortress.json | 270x32 | dunkel, Fackeln | Lavagraben, Zickzack-Turmschacht, Galerie, Gruft, Thronsaal |
| Feuerreich | level_volcano.json | 250x32 | Abend, dunkel | Lavaflüsse, Glutfelder, Obsidiantreppe, Krater-Endkampf |
| Himmelstempel | level_sky.json | 210x34 | Tag | Wolkeninseln (Absturz = Tod), Marmortempel, letzter Kampf, kein Ausgang |

## Neue Blöcke (Editor, Gruppen "Natur", "Bauen", "Deko")
`1` Schlamm, `2` Schilf, `3` Knochenmauer, `4` Fachwerk, `Y` Buntglas, `8` Teppich.

## Fehler behoben
Glut `H` und Kaktus `a` standen in HAZARDS, machten im Spiel aber keinen Schaden (die Schleife in gebiete.py kannte nur T, F, R, X). Jetzt gilt jeder Block aus HAZARDS.

## Einbauen
1. Den Inhalt dieses Ordners in deinen Spielordner kopieren (Ordner `daten`, `quellcode`, `werkzeuge` zusammenführen, vorhandene Dateien überschreiben).
2. Einmal `python werkzeuge/welt_bauen.py` starten: setzt in den Wald zwei Ausgänge (rechts -> Sumpf, links im Tunnel -> Höhle). Sicherheitskopie: `level_forest.vor_welt.bak`. Existiert `level_forest.json` noch nicht, erst einmal das Spiel starten, dann das Skript.
3. `python werkzeuge/pruefen.py` zeigt, ob in jedem Gebiet jeder Ausgang erreichbar ist.

## Ausprobieren
- `python main.py --area=swamp` (auch village, frost, fortress, volcano, sky) startet direkt im Gebiet.
- Im Spiel F1 und dann F5 springt zum nächsten Gebiet.
- `python editor.py swamp` bearbeitet ein Gebiet, im Editor wechselt F2 durch alle Zonen.

## Wichtig
- Ich konnte pygame hier nicht ausführen: das Spiel selbst und der Editor sind also nicht mit Bildschirm getestet. Geprüft wurde: Syntax aller Dateien, alle neuen Texturen mit einem Platzhalter, alle Leveldateien gegen leveldaten.py und die Erreichbarkeit von Start bis Ausgang mit der echten Spielerphysik (ohne Dash und Wandsprung, also vorsichtig).
- Gegner-KI, Schwierigkeit und Optik sind nicht getestet. Das ist der Teil, den du beim Spielen beurteilst.
- `vorschau/` enthält Übersichtsbilder der Level (rot = Werwolf, orange = Gegner 1, pink = Gegner 2, gelb = Lagerfeuer, grün = Ausgang).
