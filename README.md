# Fantastic Aquarium for Lively Wallpaper (all sizes)

**Living wallpapers, simulated in real time. No video, no loop.** Made for [Lively Wallpaper](https://github.com/rocksdanister/lively) on Windows; they also run in a web browser with WebGL 2.

| Wallpaper | What you see | Sizes |
|---|---|---|
| **[Monster Aquarium](#monster-aquarium)** (new) | A fantasy deep sea where predators and prey hunt, flee, mate and raise their young | 5120 × 1440, 3840 × 1080 (32:9), 1920 × 1080 (16:9) |
| **[Aquarium](#aquarium)** | A planted freshwater tank with tetras and angelfish | 5120 × 1440, 3840 × 1080 (32:9), 1920 × 1080 (16:9) |

[Deutsch](#deutsch)

## Monster Aquarium

![Preview Monster Aquarium 32:9](docs/monster-preview.gif)

![Preview Monster Aquarium 16:9](docs/monster-preview-16x9.gif)

| Resolution | Also called | Screen | Download |
|---|---|---|---|
| **5120 × 1440** | Dual QHD (DQHD) | 32:9 | **[⬇ Monster_Aquarium_32x9_5120x1440_Lively.zip](release/Monster_Aquarium_32x9_5120x1440_Lively.zip)** |
| **3840 × 1080** | Dual Full HD | 32:9 | **[⬇ Monster_Aquarium_32x9_3840x1080_Lively.zip](release/Monster_Aquarium_32x9_3840x1080_Lively.zip)** |
| **1920 × 1080** | Full HD | 16:9 (laptops, monitors) | **[⬇ Monster_Aquarium_16x9_1920x1080_Lively.zip](release/Monster_Aquarium_16x9_1920x1080_Lively.zip)** |

The 16:9 version is not a crop: crystal grotto, skeleton and ruins are rearranged for the taller frame and rendered separately, with slightly smaller and fewer animals.

Four ranks, each preying on those below (and sometimes on the young or unwary above):

| Rank | Creatures |
|---|---|
| 4 | **Nightmare fish** (Albtraumfisch): one resident with huge eyes, rows of teeth, spines and glaring colours |
| 3 | **Lantern maw** (Laternenschlund): an angler that lures with its light |
| 2 | **Blade hunter** (Klingenjäger): a fast, long-jawed chaser |
| 1 | **Prism schoolers, ember shrimps, spike puffers, ink ghosts** (Prismenschwärmer, Glutgarnele, Stachelkugel, Tintengeist) |

- About 36 animals in 32:9 and about 30 in 16:9, paced to be calm: only one hunt at a time, roughly every half minute
- Prey fights back: schools scatter, shrimps flick away, puffers inflate, ink ghosts blind the hunter with ink, many hide in crevices
- Courtship, guarded clutches, hatching and young that follow their parents; every few minutes a visitor arrives from the open sea to court the nightmare fish
- The population regulates itself: surplus young of the large species move out, and newcomers arrive when a species runs low
- *Customise* panel in Lively: **tempo** (40–150 %), night light, info

## Aquarium

![Preview 32:9](docs/preview.gif)

![Preview 16:9](docs/preview-16x9.gif)

A planted freshwater aquarium with cardinal tetras, rummy-nose tetras and angelfish.

| Resolution | Also called | Screen | Download |
|---|---|---|---|
| **5120 × 1440** | Dual QHD (DQHD) | 32:9 | **[⬇ Aquarium_32x9_5120x1440_Lively.zip](release/Aquarium_32x9_5120x1440_Lively.zip)** |
| **3840 × 1080** | Dual Full HD | 32:9 | **[⬇ Aquarium_32x9_3840x1080_Lively.zip](release/Aquarium_32x9_3840x1080_Lively.zip)** |
| **1920 × 1080** | Full HD | 16:9 (laptops, monitors) | **[⬇ Aquarium_16x9_1920x1080_Lively.zip](release/Aquarium_16x9_1920x1080_Lively.zip)** |

Pick the one that matches your screen. The 16:9 version is not a crop: the landscape was rearranged and rendered separately, with fewer fish. More pixels mean more load on the graphics card.

### Features
- Schooling fish with burst-and-glide swimming; real photographs mapped onto bendable 3D bodies
- Path-traced landscape in depth layers, swaying plants, caustics, light shafts, bubbles, floating particles
- Click to drop food (if mouse input reaches the wallpaper)
- Night light and credits switchable in Lively's *Customise* panel
- In a browser: `F` fullscreen, `N` night light, `I` credits

## Install (Lively Wallpaper)
1. Download one of the ZIP files above (on the file page, use the download button). Do not unpack it.
2. Drag the ZIP into the Lively window.
3. Select the wallpaper with your resolution in the library.

## Technical notes

### Aquarium
| | 5120 × 1440 | 3840 × 1080 | 1920 × 1080 |
|---|---|---|---|
| Foreground and plant layers | rendered at 5120 × 1440 | rendered at 3840 × 1080 | rendered at 1920 × 1080 |
| Distant, blurred backdrop | taken from the 3840 render | 3840 render | own render |
| Fish | 71 | 71 | 45 |
| Default maximum render width | 5120 px | 3840 px | 1920 px |

### Monster Aquarium
- Creatures and landscape are original 3D models, built procedurally and path traced with Blender (Cycles), then animated live
- 32:9: the landscape is rendered at 5120 × 1440; the 3840 × 1080 version is scaled down from that render
- 16:9: its own composition, rendered at 2560 × 1440 and scaled down to 1920 × 1080
- Default maximum render width equals the version's width; `?tempo=70` changes the pace in a browser

All versions of both wallpapers: other aspect ratios are cropped (a 16:10 laptop loses a strip left and right), capped at 30 fps, work offline. In a browser, `?fps=60` and `?width=…` change frame rate and maximum render width.

## Known limitations
- Fish turning straight towards the viewer look less convincing than in side view.
- Large fish in the Monster Aquarium occasionally pass in front of one another.
- Performance has not been benchmarked on graphics hardware. Feedback via *Issues* is welcome.

## Licence
Code: MIT. Images: CC BY-SA 4.0; those of the freshwater Aquarium are based on photographs under CC BY-SA. See [LICENSE.txt](LICENSE.txt) and [CREDITS.md](CREDITS.md). If you redistribute or modify the wallpaper, keep the credits.

---

## Deutsch
**Lebende Bildschirmhintergründe, in Echtzeit simuliert. Kein Video, keine Schleife.** Gedacht für [Lively Wallpaper](https://github.com/rocksdanister/lively) unter Windows; sie laufen auch in Browsern mit WebGL 2.

### Monster Aquarium (neu)
Eine fantastische Tiefsee, in der Räuber und Beute jagen, fliehen, sich paaren und ihren Nachwuchs aufziehen.

| Auflösung | Bezeichnung | Bildschirm | Download |
|---|---|---|---|
| **5120 × 1440** | Dual QHD (DQHD) | 32:9 | **[⬇ ZIP für 5120 × 1440](release/Monster_Aquarium_32x9_5120x1440_Lively.zip)** |
| **3840 × 1080** | Dual Full HD | 32:9 | **[⬇ ZIP für 3840 × 1080](release/Monster_Aquarium_32x9_3840x1080_Lively.zip)** |
| **1920 × 1080** | Full HD | 16:9 (Laptops, Monitore) | **[⬇ ZIP für 1920 × 1080](release/Monster_Aquarium_16x9_1920x1080_Lively.zip)** |

Die 16:9-Fassung ist kein Ausschnitt: Kristallgrotte, Skelett und Ruinen sind für das höhere Bild neu angeordnet und eigens gerendert, die Tiere etwas kleiner und weniger zahlreich.

- **Vier Rangstufen:** Albtraumfisch ▸ Laternenschlund ▸ Klingenjäger ▸ Prismenschwärmer, Glutgarnele, Stachelkugel, Tintengeist
- Rund 36 Tiere in 32:9 und rund 30 in 16:9, in ruhigem Rhythmus: immer nur eine Jagd, etwa jede halbe Minute
- Die Beute wehrt sich: Schwärme stieben auseinander, Garnelen schnellen weg, Kugelfische blähen sich auf, Tintengeister blenden den Jäger mit Tinte
- Balz, bewachte Gelege, Schlupf und Jungtiere, die ihren Eltern folgen; alle paar Minuten kommt Besuch aus dem offenen Meer zum Albtraumfisch
- In Lively unter *Anpassen*: **Tempo** (40–150 %), Nachtlicht, Info

### Aquarium
Ein bepflanztes Süßwasseraquarium mit Roten Neons, Rotkopfsalmlern und Skalaren.

| Auflösung | Bezeichnung | Bildschirm | Download |
|---|---|---|---|
| **5120 × 1440** | Dual QHD (DQHD) | 32:9 | **[⬇ ZIP für 5120 × 1440](release/Aquarium_32x9_5120x1440_Lively.zip)** |
| **3840 × 1080** | Dual Full HD | 32:9 | **[⬇ ZIP für 3840 × 1080](release/Aquarium_32x9_3840x1080_Lively.zip)** |
| **1920 × 1080** | Full HD | 16:9 (Laptops, Monitore) | **[⬇ ZIP für 1920 × 1080](release/Aquarium_16x9_1920x1080_Lively.zip)** |

Wähle die Fassung, die zu deinem Bildschirm passt. Die 16:9-Version ist kein Ausschnitt: Die Landschaft wurde neu angeordnet und eigens gerendert, mit weniger Fischen. Mehr Pixel belasten die Grafikkarte stärker.

### Installation
1. Eines der ZIP-Pakete herunterladen (auf der Dateiseite den Download-Knopf nutzen). Nicht entpacken.
2. Das ZIP in das Lively-Fenster ziehen.
3. Das Wallpaper mit der gewünschten Auflösung in der Bibliothek auswählen.

### Bedienung
Ein Klick streut Futter (sofern Mauseingaben das Wallpaper erreichen). Nachtlicht und Bildnachweise lassen sich in Lively unter *Anpassen* schalten. Im Browser: `F` Vollbild, `N` Nachtlicht, `I` Bildnachweise.

### Grenzen
- Andere Seitenverhältnisse werden beschnitten (bei 16:10-Laptops fällt links und rechts ein Streifen weg).
- Im Monster Aquarium schieben sich große Fische gelegentlich voreinander.
- In der DQHD-Version des Aquariums stammt der ferne, weichgezeichnete Hintergrund aus dem Rendering in 3840 × 1080.
- Frontal drehende Fische wirken weniger überzeugend als in der Seitenansicht.
- Die Leistung ist nicht auf Grafikhardware gemessen.

### Lizenz
Programmcode: MIT. Bilder: CC BY-SA 4.0; die des Süßwasseraquariums beruhen auf Fotos unter CC BY-SA. Bei Weitergabe oder Bearbeitung müssen die [Bildnachweise](CREDITS.md) erhalten bleiben.
