# Quellen / Sources

Dokumentation des Entstehungsprozesses. Einige Eingabepfade sind fest eingetragen (`/tmp/fish/` für Fotos und Metadaten, `/tmp/tex/` für Texturen) und müssen vor einem Nachbau angepasst werden.
These scripts document how the wallpaper was built. Some input paths are hard-coded (`/tmp/fish/` for photos and metadata, `/tmp/tex/` for textures) and need adjusting.

| Datei / File | Zweck / Purpose |
|---|---|
| `sprites.py` | Freigestellte Fotos zu Fisch-Sprites aufbereiten / clean up cut-out photos |
| `scene.py` | Landschaft in Blender (`bpy`) rendern / render the landscape |
| `comp.py` | Tiefennebel und Wasser / depth fog and water |
| `build.py` | Alles in eine HTML-Datei packen / bundle into one HTML file |
| `app.html` | Echtzeit-Simulation (WebGL 2) / real-time simulation |
| `sprites/3840x1080/`, `sprites/5120x1440/` | Bearbeitete Fischbilder je Auflösung, CC BY-SA 4.0 / adapted fish images per resolution |

Texturen von https://ambientcg.com in 2K-JPG: Rock030, Rock051, Bark012, Gravel023, Gravel040.

## Nachbau / Rebuild
```
python3 sprites.py 5120                      # oder / or 3840
python3 scene.py -- 5120 1440 48 hard beauty # Ebenen / layers: hard, far, back, mid
python3 scene.py -- 2560 720 12 hard data    # Tiefendaten in halber Auflösung / depth data at half size
python3 build.py 5120
```
Für 3840: `3840 1080 48 … beauty` und `1920 540 12 … data`. Für 16:9: `1920 1080 64 … beauty`, `960 540 12 … data`, alle vier Ebenen, dann `build.py 1920` (nutzt die Sprites aus `sprites/3840x1080/`). / For 16:9 render all four layers at these sizes, then run `build.py 1920`. Die ferne Ebene `far` wurde für die DQHD-Version aus dem 3840-Rendering übernommen. / For the DQHD version the `far` layer was reused from the 3840 render. Der Ordner `out/` muss vorhanden sein / the folder `out/` must exist.

## Monster Aquarium (`monster/`)
| Datei / File | Zweck / Purpose |
|---|---|
| `creatures.py` | Kreaturen prozedural modellieren und in Blender (`bpy`) rendern / model and render the creatures |
| `scene/monster_scene.py` | Tiefseelandschaft rendern / render the deep-sea landscape |
| `ecosystem.js` | Verhalten: Jagd, Flucht, Paarung, Aufzucht, Bestände / behaviour and population |
| `app.html` | Echtzeitdarstellung (WebGL 2) / real-time renderer |
| `comp.py` | Tiefennebel und Wasser / depth fog and water |
| `build.py` | Alles in eine HTML-Datei packen / bundle into one HTML file |
| `test_ecosystem.js` | Stabilitätstest ohne Grafik / headless stability test |

### Nachbau / Rebuild
Benötigt Python mit `bpy`, `numpy`, `opencv-python`, `scikit-image`, `Pillow` sowie die oben genannten Texturen; ihr Ordner wird über `TEXDIR` angegeben (Standard `/tmp/tex/`). / Needs these Python packages and the textures listed above; set their folder with `TEXDIR`.
```
cd monster
for c in "horror 1400 32" "maw 1040 32" "blade 880 32" "prism 340 40" "shrimp 340 40" "puffer 400 40" "squid 520 40"; do python3 creatures.py -- $c; done
cd scene
python3 monster_scene.py -- 2560 720 12 hard,far,back,mid data
python3 monster_scene.py -- 2560 720 12 hard,far,back,mid glow
python3 monster_scene.py -- 5120 1440 40 mid,hard,back,far beauty
cd ..
python3 build.py 5120          # oder / or 3840
node test_ecosystem.js 60 3    # Minuten, Durchläufe / minutes, runs
```
16:9 (eigene Komposition, Ausgabe nach `scene/out16/`; die Kreaturen werden mitbenutzt) / 16:9 (its own composition, written to `scene/out16/`; creature renders are shared):
```
cd scene
python3 monster_scene.py -- 1280 720 12 hard,far,back,mid data
python3 monster_scene.py -- 1280 720 12 hard,far,back,mid glow
python3 monster_scene.py -- 2560 1440 40 mid,hard,back,far beauty
cd ..
python3 build.py 1920
node test_ecosystem.js 60 3 tall
```
Die Brutplätze in `ecosystem.js` sind auf diese beiden Landschaften abgestimmt. / The nest sites in `ecosystem.js` match these two landscapes.
