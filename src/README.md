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
