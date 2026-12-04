# Aquarium 32:9 — a living wallpaper for super-ultrawide screens

![Preview](docs/preview.gif)

A planted freshwater aquarium with cardinal tetras, rummy-nose tetras and angelfish, simulated in real time. **No video, no loop.** Made for [Lively Wallpaper](https://github.com/rocksdanister/lively) on Windows; it also runs in a web browser with WebGL 2.

[Deutsch](#deutsch)

## Two versions
| Resolution | Also called | Download |
|---|---|---|
| **5120 × 1440** | Dual QHD (DQHD) | **[⬇ Aquarium_32x9_5120x1440_Lively.zip](release/Aquarium_32x9_5120x1440_Lively.zip)** |
| **3840 × 1080** | Dual Full HD | **[⬇ Aquarium_32x9_3840x1080_Lively.zip](release/Aquarium_32x9_3840x1080_Lively.zip)** |

Pick the one that matches your screen. The DQHD version has about 1.8 times as many pixels and therefore puts more load on the graphics card.

## Install (Lively Wallpaper)
1. Download one of the ZIP files above (on the file page, use the download button). Do not unpack it.
2. Drag the ZIP into the Lively window.
3. Select **Aquarium 32:9** with your resolution in the library.

## Features
- Schooling fish with burst-and-glide swimming; real photographs mapped onto bendable 3D bodies
- Path-traced landscape in depth layers, swaying plants, caustics, light shafts, bubbles, floating particles
- Click to drop food (if mouse input reaches the wallpaper)
- Night light and credits switchable in Lively's *Customise* panel
- In a browser: `F` fullscreen, `N` night light, `I` credits

## Technical notes
| | 5120 × 1440 | 3840 × 1080 |
|---|---|---|
| Foreground and plant layers | rendered at 5120 × 1440 | rendered at 3840 × 1080 |
| Distant, blurred backdrop | taken from the 3840 render | 3840 render |
| Default maximum render width | 5120 px | 3840 px |

Both versions: aspect ratio 32:9 (other ratios are cropped), capped at 30 fps, work offline. In a browser, `?fps=60` and `?width=…` change frame rate and maximum render width.

## Known limitations
- Fish turning straight towards the viewer look less convincing than in side view.
- Performance has not been benchmarked on graphics hardware. Feedback via *Issues* is welcome.

## Licence
Code: MIT. Images: CC BY-SA 4.0, based on photographs under CC BY-SA. See [LICENSE.txt](LICENSE.txt) and [CREDITS.md](CREDITS.md). If you redistribute or modify the wallpaper, keep the credits.

---

## Deutsch
Ein bepflanztes Süßwasseraquarium mit Roten Neons, Rotkopfsalmlern und Skalaren, in Echtzeit simuliert. **Kein Video, keine Schleife.** Gedacht für [Lively Wallpaper](https://github.com/rocksdanister/lively) unter Windows; läuft auch in Browsern mit WebGL 2.

### Zwei Versionen
| Auflösung | Bezeichnung | Download |
|---|---|---|
| **5120 × 1440** | Dual QHD (DQHD) | **[⬇ ZIP für 5120 × 1440](release/Aquarium_32x9_5120x1440_Lively.zip)** |
| **3840 × 1080** | Dual Full HD | **[⬇ ZIP für 3840 × 1080](release/Aquarium_32x9_3840x1080_Lively.zip)** |

Wähle die Fassung, die zu deinem Bildschirm passt. Die DQHD-Version hat rund 1,8-mal so viele Pixel und belastet die Grafikkarte entsprechend stärker.

### Installation
1. Eines der ZIP-Pakete herunterladen (auf der Dateiseite den Download-Knopf nutzen). Nicht entpacken.
2. Das ZIP in das Lively-Fenster ziehen.
3. **Aquarium 32:9** mit der gewünschten Auflösung in der Bibliothek auswählen.

### Bedienung
Ein Klick streut Futter (sofern Mauseingaben das Wallpaper erreichen). Nachtlicht und Bildnachweise lassen sich in Lively unter *Anpassen* schalten. Im Browser: `F` Vollbild, `N` Nachtlicht, `I` Bildnachweise.

### Grenzen
- Seitenverhältnis 32:9, andere Formate werden beschnitten.
- In der DQHD-Version stammt der ferne, weichgezeichnete Hintergrund aus dem Rendering in 3840 × 1080.
- Frontal drehende Fische wirken weniger überzeugend als in der Seitenansicht.
- Die Leistung ist nicht auf Grafikhardware gemessen.

### Lizenz
Programmcode: MIT. Bilder: CC BY-SA 4.0 auf Grundlage von Fotos unter CC BY-SA. Bei Weitergabe oder Bearbeitung müssen die [Bildnachweise](CREDITS.md) erhalten bleiben.
