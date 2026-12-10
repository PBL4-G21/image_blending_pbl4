# PBL4 G2 – Two-projector alpha blending (v1.3)

**New here? Read [START_HERE.md](START_HERE.md) first.** It has the folder map and the step-by-step plan for testing with the two projectors in class.

Two projectors light one flat screen and overlap in the middle. This program builds smooth blending masks so the overlap is no brighter than the rest of the image.

## Setup (each MacBook)

```bash
pip3 install opencv-python numpy pytest
python3 -m pytest -q tests      # should say: 13 passed
```

## In the room: from setup to demo

One MacBook per projector. Plug the projector in as an **extended display**. `--offset-x` is the width of the laptop screen in pixels (e.g. 1440), so the window opens on the projector.

**1. Measure the overlap with the ruler pattern**
```bash
python3 main.py pattern --side left  --offset-x 1440   # on the LEFT laptop
python3 main.py pattern --side right --offset-x 1440   # on the RIGHT laptop
```
The red ruler (left) and blue ruler (right) count pixels from the inner edge. Look where the blue image starts on top of the red ruler and read the number, e.g. 300. That is the overlap in pixels.

**2. Fine-tune live**
```bash
python3 main.py tune --side left --image images/source/panorama_lake.jpg --offset-x 1440
```
Move the sliders until the seam disappears: **overlap px** first, then **gamma x10** (try 18–24). Press **S** to save to `config.json`, or Esc to cancel. Copy the same two numbers into `config.json` on the other laptop.

**3. Build the final images**
```bash
python3 main.py prepare --image images/source/panorama_lake.jpg
```
This writes into `ready_to_show/`: `left/` and `right/` (original + blended for each laptop), `masks/`, and `preview/` (simulated before/after).

**4. Show it**
```bash
python3 main.py show --side left  --what original --offset-x 1440   # LEFT: before (bright band)
python3 main.py show --side right --what original --offset-x 1440   # RIGHT: before
python3 main.py show --side left  --what blended  --offset-x 1440   # LEFT: after
python3 main.py show --side right --what blended  --offset-x 1440   # RIGHT: after
```

**5. Extra: blended video**
```bash
python3 main.py play --side left  --video media/sample_video.mp4 --offset-x 1440 --start-at 14:30:00
python3 main.py play --side right --video media/sample_video.mp4 --offset-x 1440 --start-at 14:30:00
```
Use the **same** `--start-at` time on both laptops so they start together. Space pauses, Esc quits. Any video file works (.mp4, .mov). The sync is only as good as the two laptop clocks, so expect a small offset (≈0.1–0.5 s). It's fine for slow scenes, and not frame-perfect.

## Demo photo

`images/source/panorama_lake.jpg`: a lake panorama cropped to exactly 2187 × 800 (the combined screen). The overlap falls on the valley and the glacier reflection, so any seam would be easy to see. `ready_to_show/preview/` shows the simulated result before and after blending.

```bash
python3 main.py prepare --image images/source/panorama_lake.jpg
```

Photo by Rafael Peier on Unsplash (free to use under the Unsplash License).

## Test media

| File | Size | Use |
| --- | --- | --- |
| `media/sample_video.mp4` | 6 s, 24 fps | Landscape with a white bar sweeping across: watch it cross the overlap |

Your own photo or video works too. It is stretched to 2187 × 800, so for best results use something with a similar wide shape (about 2.7 : 1).

## Two ways to find the overlap

| Mode | When | How |
| --- | --- | --- |
| Measured (default once `overlap_px` is in config.json) | In the room | Steps 1–2 above |
| Geometry (`prepare --geometry`) | Before you have room access, or to explain the math | Projector positions + throw ratio in `config.json`; forward and inverse ray tracing |

## Design

```
BlendingApp ──owns──► Configurator ──builds──► Projector (2)
     │                 MaskGenerator, ImageSplitter, ScreenSimulator use the Projectors
     └──creates──► ProjectorOutput  (parent: full-screen window on one projector)
                     ├── ImageOutput    final blended still image
                     ├── PatternOutput  ruler for measuring the overlap
                     ├── TunerOutput    live sliders for overlap + gamma
                     └── VideoOutput    blended video (extra)
```

## Files

| File | What it does |
| --- | --- |
| `config.json` | Projector positions (m), resolution, throw ratio, gamma, measured `overlap_px` |
| `blending/projector.py` | `Projector`: pinhole model, forward + inverse ray tracing, ray-plane intersection |
| `blending/mask_generator.py` | `MaskGenerator`: Type A (1/counter) and Type B (smooth linear) masks |
| `blending/image_splitter.py` | `ImageSplitter` cuts the source per projector; `ScreenSimulator` previews the screen |
| `blending/configurator.py` | `Configurator`: reads/writes config.json, builds the projectors, saves tuning |
| `blending/output.py` | Parent `ProjectorOutput` (full-screen window) and its 4 children: `ImageOutput`, `PatternOutput`, `TunerOutput`, `VideoOutput` |
| `main.py` | `BlendingApp` (one method per command: `pattern`, `tune`, `prepare`, `show`, `play`); also the Doxygen Main Page |
| `tests/test_blending.py` | 13 unit tests |
| `ready_to_show/` | Pre-made images per laptop (`left/`, `right/`: 0 pattern, 1 original, 2 blended), `masks/`, `preview/` |
| `images/source/` | The demo photo |
| `media/` | Sample video (extra) |
| `START_HERE.md` | Folder map and class-day plan |
| `Doxyfile` | Run `doxygen Doxyfile`, open `docs/html/index.html` |

## Troubleshooting

- **Bright band remains** → overlap too small or gamma too low: raise overlap, then gamma.
- **Dark band remains** → overlap too big: lower it.
- **Window opens on the laptop, not the projector** → set `--offset-x` to the laptop screen width.
- **Images not at the same height** → physically adjust the projectors (lens shift / tilt); the software assumes they are level.
