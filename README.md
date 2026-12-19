# PBL4 G2-1 – Two-Projector Alpha Blending

Two projectors light one flat screen and overlap in the middle. The overlap strip is lit twice, so it is brighter than the rest of the image. This program builds a mask for each projector that fades its image out across the strip, so the two images add up to normal brightness and the seam disappears.

## Contents

- [Requirements](#requirements)
- [Project structure](#project-structure)
- [Configuration](#configuration)
- [Running in the room](#running-in-the-room)
- [Command reference](#command-reference)
- [Output files](#output-files)
- [Design](#design)
- [Troubleshooting](#troubleshooting)
- [Credits](#credits)

## Requirements

- Python 3
- One laptop per projector, each with the projector connected as an **extended display**
- Packages:

```bash
pip3 install -r requirements.txt
```

## Project structure

```
.
├── README.md
├── requirements.txt       Python packages (opencv-python, numpy)
├── config.json            room measurements and tuning values
├── main.py                entry point: command-line parser and main() (written by hand)
├── pbl4_g2/               the classes, one file per class, generated with M+
│   ├── blending_app.py        BlendingApp: one method per command
│   ├── configurator.py        reads and writes config.json, builds the Projector objects
│   ├── projector.py           pinhole model of one projector, intersect_ray_plane()
│   ├── mask_generator.py      blending masks (step, smooth, measured overlap)
│   ├── image_splitter.py      ImageSplitter, apply_mask()
│   ├── screen_simulator.py    ScreenSimulator (before/after preview)
│   ├── projector_output.py    abstract full-screen window on one projector
│   ├── image_output.py        final blended image
│   ├── pattern_output.py      ruler for measuring the overlap
│   └── tuner_output.py        live sliders for overlap and gamma
└── images/
    ├── original/          source image (panorama_lake.jpg)
    ├── left/              generated: left image, before and after blending
    ├── right/             generated: right image, before and after blending
    ├── masks/             generated: blending masks
    └── preview/           generated: simulated screen, before and after
```

The `left/`, `right/`, `masks/` and `preview/` folders are created by `prepare`.

## Configuration

All settings live in `config.json`. Edit the `measured` block with the numbers from the room. Do not edit the `projectors` block by hand: it is rebuilt from `measured` every time the program starts.

| Key | Meaning |
| --- | --- |
| `measured.resolution` | Projector resolution as `"width x height"`, e.g. `"1280 x 800"` |
| `measured.distance_between_lenses_m` | Distance between the two lenses in metres |
| `measured.projected_image_width_m` | Width of one projected image on the screen in metres |
| `measured.distance_to_screen_m` | Distance from the lenses to the screen in metres |
| `overlap_px` | Measured overlap in pixel columns. If set, measured mode is used |
| `gamma` | Projector gamma, default 2.2 |
| `projectors` | Generated from `measured` (position, resolution, throw ratio) |

The throw ratio is computed as `distance_to_screen_m / projected_image_width_m`. Both laptops must use the same `config.json` values.

## Running in the room

Connect each projector to its laptop as an extended display (macOS: System Settings → Displays, not mirrored). `--offset-x` is the width of the laptop screen in pixels (1470 for the MacBook screen used here), so the window opens on the projector. Change it to match your laptop.

One laptop drives the left projector and one drives the right. Run every `--side left` command on the left laptop and every `--side right` command on the right laptop. Take photos of the screen at each step.

**1. Align and measure**

```bash
python3 main.py pattern --side left  --offset-x 1280   # left laptop
python3 main.py pattern --side right --offset-x 1280   # right laptop
```

The left projector shows a red ruler and the right projector shows a blue ruler. Both count pixels from the inner edge (the edge facing the other projector).

1. Move the projectors until both images are at the same height.
2. Measure everything the `measured` block in `config.json` needs and enter it there:
   - `resolution`: projector resolution as `"width x height"`
   - `distance_between_lenses_m`: distance between the two lenses
   - `projected_image_width_m`: width of one projected image on the screen
   - `distance_to_screen_m`: distance from the lenses to the screen
3. Find where the blue image starts on the red ruler and read the number. That is the overlap in pixels. Enter it as `overlap_px` in `config.json`.

Use the same `config.json` values on both laptops. Press any key to close the pattern.

**2. Build the final images**

```bash
python3 main.py prepare
```

`prepare` can find the overlap in two ways:

| Mode | When | How |
| --- | --- | --- |
| Overlap in pixels (default when `overlap_px` is set in `config.json`) | In the room | Uses the overlap read from the ruler. `--overlap-px N` overrides the config value for one run |
| Geometry (`prepare --geometry`) | Before room access, or to explain the maths | Ignores `overlap_px` and computes the overlap from the `measured` values with forward and inverse ray tracing |

**3. Show the result**

Before blending (shows the bright band):

```bash
python3 main.py show --side left  --what original --offset-x 1280   # left laptop
python3 main.py show --side right --what original --offset-x 1280   # right laptop
```

After blending (the band should be gone):

```bash
python3 main.py show --side left  --what blended --offset-x 1280    # left laptop
python3 main.py show --side right --what blended --offset-x 1280    # right laptop
```

Press any key to close an image before starting the next step.

If there is no time to type commands, open the PNG files from `images/left/` and `images/right/` in an image viewer and go full screen on the projector. `show` is better because the window has no borders.


**4. Fine-tune (only if the two images aren't blended well)**

Use this when the result of `prepare` still has a visible band or seam.

```bash
python3 main.py tune --side left --offset-x 1280
```

`tune` is controlled with the keyboard. Press **a** / **d** to change the overlap by 1 px (**A** / **D** for 10 px) until the seam disappears, then **g** / **h** to change the gamma by 0.1 (try 1.8 to 2.4). The current values are printed in the terminal, and **t** shows or hides them on the image. Press **S** to save to `config.json`, or **Esc** to cancel. Copy the same two values into `config.json` on the other laptop, then run `prepare` and `show` again.

| Key | Action |
| --- | --- |
| `a` / `d` | Overlap −1 px / +1 px |
| `A` / `D` (Shift) | Overlap −10 px / +10 px |
| `g` / `h` | Gamma −0.1 / +0.1 |
| `t` | Show or hide the values on the image |
| `S` | Save to `config.json` and quit |
| `Esc` | Cancel without saving |

If a key does nothing, click the projector window once so it has keyboard focus.

## Command reference

Global options go before the command:

```bash
python3 main.py [--config config.json] [--out images] <command> [options]
```

| Command | Options | What it does |
| --- | --- | --- |
| `prepare` | `--image PATH`, `--overlap-px N`, `--geometry` | Builds masks, blended images and previews |
| `pattern` | `--side {left,right}`, `--offset-x N`, `--save FILE` | Shows the ruler pattern, or writes it to a file with `--save` |
| `tune` | `--side {left,right}`, `--offset-x N`, `--image PATH` | Live sliders for overlap and gamma |
| `show` | `--side {left,right}`, `--offset-x N`, `--what {original,blended,pattern}`, `--image PATH` | Shows one side full screen |

Defaults: `--image` is `images/original/panorama_lake.jpg`, `--offset-x` is 0, `--what` is `blended`.

## Output files

`prepare` writes the following into the output folder (`images/` by default).

| File | Content |
| --- | --- |
| `left/left_1_original.png`, `right/right_1_original.png` | Image for each projector, not blended |
| `left/left_2_blended.png`, `right/right_2_blended.png` | Image for each projector, blended |
| `masks/left_mask.png`, `masks/right_mask.png` | Blending masks |
| `masks/*_mask_typeA_step.png` | Step masks (geometry mode only) |
| `preview/preview_1_no_blending.png` | Simulated screen without blending |
| `preview/preview_2_blended.png` | Simulated screen with blending |

The source image is stretched to the full screen size (`2 × width − overlap_px` by `height`), so use a wide image with a similar shape for best results.

## Design

```
BlendingApp ──owns──► Configurator ──builds──► Projector (2)
     │                 MaskGenerator, ImageSplitter, ScreenSimulator use the Projectors
     └──creates──► ProjectorOutput  (parent: full-screen window on one projector)
                     ├── ImageOutput    final blended still image
                     ├── PatternOutput  ruler for measuring the overlap
                     └── TunerOutput    live sliders for overlap + gamma
```

| File | Class or function | Role |
| --- | --- | --- |
| `pbl4_g2/projector.py` | `Projector`, `intersect_ray_plane()` | Pinhole model, forward and inverse ray tracing, ray-plane intersection |
| `pbl4_g2/mask_generator.py` | `MaskGenerator` | Type A (1/counter) masks, Type B (smooth linear) masks, masks from a measured overlap |
| `pbl4_g2/image_splitter.py` | `ImageSplitter`, `apply_mask()` | Cuts the source per projector; multiplies an image by its mask |
| `pbl4_g2/screen_simulator.py` | `ScreenSimulator` | Simulates the screen for the preview |
| `pbl4_g2/configurator.py` | `Configurator` | Reads and writes `config.json`, builds the projectors, saves tuning |
| `pbl4_g2/projector_output.py` and children | `ProjectorOutput`, `ImageOutput`, `PatternOutput`, `TunerOutput` | Full-screen windows on the projector |
| `pbl4_g2/blending_app.py` | `BlendingApp`, `save_mask()` | One method per command: `prepare`, `pattern`, `tune`, `show` |
| `main.py` | `build_parser()`, `main()` | Command line |

### From UML to code (M+)

The files in `pbl4_g2/` were generated with **M+** (astah plugin) from the class diagrams in the `uml_diagrams` repository, then filled with our code:

1. The class diagrams (`PBL4_G2_UMLDiagram.asta`) list every class with its attributes, start values and operations.
2. M+ generated one Python file per class with empty methods.
3. Our code was written into the regions between `# ˅` and `# ˄`. Everything outside those regions is exactly what M+ generated, so M+ can generate again after a change to the diagrams and keeps the code inside the regions.

What this means when reading the code:

- Private names start with `__` (`self.__focal`, `self.__step_alpha()`), because M+ adds `__` to private members.
- Static methods are `@classmethod`s (M+ generates them that way). They are called in the same way.
- M+ sets every attribute to its start value from the diagram first, then our code inside the region sets the real value.
- Constructors have no default values, so every call passes all arguments.
- Functions that are not in a class (`<<module>>` boxes in the diagram) are not generated. `intersect_ray_plane()`, `apply_mask()` and `save_mask()` are written at the end of the file that uses them, and `build_parser()` and `main()` are in `main.py`.

Coordinate system for the geometry mode: the screen is the plane z = 0, x points right, y points down, and the projectors sit at z < 0 facing +z, so each optical axis is perpendicular to the screen. All lengths are in metres.

## Troubleshooting

| What you see | Cause | Fix |
| --- | --- | --- |
| Brighter band remains | Overlap too small or gamma too low | Raise overlap first, then gamma |
| Darker band | Overlap too big | Lower the overlap |
| Doubled or ghosted picture in the middle | Projectors not aligned | Repeat step 1 and move the projectors |
| Band only at the top or bottom | One projector is tilted | Level the projectors (lens shift or tilt); the software assumes they are level |
| Window opens on the laptop, not the projector | Wrong offset | Set `--offset-x` to the laptop screen width |
| `cannot read image` | Wrong path | Check the `--image` path |
