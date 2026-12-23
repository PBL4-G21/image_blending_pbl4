# PBL4 G2-1 – Two-Projector Alpha Blending

Two projectors light one flat screen and overlap in the middle. The overlap strip is lit twice, so it is brighter than the rest of the image. This program builds a mask for each projector that fades its image out across the strip, so the two images add up to normal brightness and the seam disappears.

## Contents

- [Requirements](#requirements)
- [Project structure](#project-structure)
- [Two ways to get the overlap](#two-ways-to-get-the-overlap)
- [Configuration](#configuration)
- [Displays: resolution and --offset-x](#displays-resolution-and---offset-x)
- [Running in the room](#running-in-the-room)
- [Gamma](#gamma)
- [How the masks are calculated](#how-the-masks-are-calculated)
- [Command reference](#command-reference)
- [Output files](#output-files)
- [Trying it without projectors](#trying-it-without-projectors)
- [Design](#design)
- [Troubleshooting](#troubleshooting)

## Requirements

- Python 3
- One laptop per projector, each with the projector connected as an **extended display** (not mirrored)
- Packages:

```bash
pip3 install -r requirements.txt
```

The program was tested on macOS (MacBook Air). The window commands (`pattern`, `show`, `tune`) need a normal `opencv-python` install, not `opencv-python-headless`, because they open windows.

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
│   ├── mask_generator.py      blending masks (step, smooth, from a given overlap)
│   ├── image_splitter.py      ImageSplitter, apply_mask()
│   ├── screen_simulator.py    ScreenSimulator (before/after preview)
│   ├── projector_output.py    abstract full-screen window on one projector
│   ├── image_output.py        final blended image
│   ├── pattern_output.py      ruler for measuring the overlap
│   └── tuner_output.py        live keyboard controls for overlap and gamma
└── images/
    ├── original/          source image (panorama_lake.jpg)
    ├── left/              generated: left image, before and after blending
    ├── right/             generated: right image, before and after blending
    ├── masks/             generated: blending masks
    └── preview/           generated: simulated screen, before and after
```

The `left/`, `right/`, `masks/` and `preview/` folders are created by `prepare`.

## Two ways to get the overlap

`prepare` needs to know how much the two images overlap. There are two ways to get that, and they do **not** update each other.

| | Geometry mode | Measured mode |
| --- | --- | --- |
| Input | The tape-measure values in the `measured` block of `config.json` | `overlap_px`, read from the ruler pattern or set with `tune` |
| Command | `python3 main.py prepare --geometry` | `python3 main.py prepare` |
| When to use | You can measure the room with a tape measure. This is the mode we tested in the room | Last resort if there is no tape measure: read the overlap off the `pattern` ruler |
| How it works | Forward and inverse ray tracing of both projectors (see [How the masks are calculated](#how-the-masks-are-calculated)) | A straight ramp across `overlap_px` columns |
| Printed at start | `geometry mode:` and one line per projector | `measured mode: overlap N px, gamma G` |

Things to know:

- **Plain `prepare` picks measured mode whenever `overlap_px` is set in `config.json`**, even if you filled in the whole `measured` block. If you measured with a tape, always run `prepare --geometry`.
- **`tune` writes `overlap_px` into `config.json`** (together with gamma) when you press **S**. After tuning, plain `prepare` therefore switches to measured mode. `overlap_px` in the config is not a final measurement unless you read it from the ruler on purpose.
- **Geometry mode never writes `overlap_px`.** It works out the overlap in memory only. The two numbers can differ, and that is not a bug. Compare them only if you measured both in the same session without moving the projectors.
- **Geometry mode overlap in pixels** is about `(projected_image_width_m − distance_between_lenses_m) / projected_image_width_m × resolution width`. For example, (1.2 − 0.85) / 1.2 × 1280 ≈ 373 px.

## Configuration

All settings live in `config.json`. Edit the `measured` block with the numbers from the room. Do not edit the `projectors` block by hand: it is rebuilt from `measured` every time the program starts, so hand edits are overwritten.

| Key | Meaning |
| --- | --- |
| `measured.resolution` | Resolution of the signal the projector receives, as `"width x height"` with spaces around the `x`, e.g. `"1280 x 800"` |
| `measured.distance_between_lenses_m` | Distance between the two lenses in metres |
| `measured.projected_image_width_m` | Width of one projected image on the screen in metres |
| `measured.distance_to_screen_m` | Distance from the lenses to the screen in metres |
| `overlap_px` | Overlap in pixel columns. Used only in measured mode (and written by `tune`) |
| `gamma` | Projector gamma, default 2.2. Used in both modes. See [Gamma](#gamma) |
| `projectors` | Generated from `measured` (position, resolution, throw ratio) |

The throw ratio is computed as `distance_to_screen_m / projected_image_width_m`. Both laptops must use the same `config.json` values.

Tips for the `measured` block:

- **Measure everything in one session, with the projectors in their final position.** If you move a projector after measuring, the numbers no longer describe the setup. Different setups give different overlaps.
- **`distance_between_lenses_m` is used as the distance between the centres of the two projected images.** If the lens is not in the middle of the projector, measure between the image centres on the wall instead.
- **All four values must be real numbers** (the resolution a string in the format above). A missing value, text such as `TODO`, or a resolution written as `1280x800` makes every command stop at startup, including `pattern` and `tune`.

## Displays: resolution and --offset-x

These are two different things that are easy to mix up.

**Resolution** (`measured.resolution`) is the size of the image the projector receives, for example 1280 x 800. All generated images, the ruler pattern and the masks have exactly this size, and `show` resizes the image to it.

- It must equal the resolution the projector's display is actually set to, with no scaling. Check it in System Settings → Displays for the projector.
- If the display has a different size or shape, the full-screen window shows gray or black strips (letterboxing), and the ruler no longer counts true pixels.
- A laptop screen or an iPad has a different shape from a 16:10 projector, so strips there are normal. When you test on one, use it for checking the blend only and do not measure the overlap from it.
- If you change the resolution, run `prepare` again, because the old PNGs keep the old size.

**`--offset-x`** only chooses which screen the window opens on. It does not change the image, the resolution, or the blending. It is the x position, on the combined desktop, where the projector's screen starts. The default is 0, which is the main display.

| Projector position | `--offset-x` | Example |
| --- | --- | --- |
| To the **right** of the main display | The width of the main display | `1470` for a MacBook whose screen is 1470 wide |
| To the **left** of the main display | Minus the projector's width | `-1280` for a 1280-wide projector |
| Mirrored, or only one screen | `0` | |

- Use the main display's width as macOS reports it (System Settings → Displays, the "looks like" size). Another laptop may have a different width, so check yours.
- Set the displays to **extended** and line them up so their tops are at the same height (the same y). The offset only moves the window sideways.
- If the window still opens on the laptop, check the arrangement in System Settings → Displays and the sign of the offset. As a fallback you can drag the window to the projector.

## Running in the room

One laptop drives the left projector and one drives the right. Run every `--side left` command on the left laptop and every `--side right` command on the right laptop. Take photos of the screen at each step.

Commands below use `--offset-x 1470`. Replace it with the value for your layout (see [Displays](#displays-resolution-and---offset-x)).

**0. Set up the projectors**

1. Put both projectors in their final position at the same height, pointing straight at the screen. Do not move them after measuring.
2. Use the **same picture mode and settings on both projectors**, and turn off dynamic features (dynamic contrast, eco mode, auto iris, auto brightness). They change the brightness depending on the image, so the blend would drift.
3. Set each projector's display to its resolution, unscaled, and put the same value in `measured.resolution`.

**1. Measure**

**Geometry mode:**

With a tape measure, fill in the `measured` block of `config.json` (lens distance, image width, distance to screen, resolution). Use the same `config.json` values on both laptops.

**Measured mode:**

To check the alignment on the wall, show the ruler:

```bash
python3 main.py pattern --side left  --offset-x 1470   # left laptop
python3 main.py pattern --side right --offset-x 1470   # right laptop
```

The left projector shows a red ruler and the right projector shows a blue ruler. Both count pixels from the inner edge (the edge facing the other projector). Press any key to close the pattern.

If you have **no tape measure**, use measured mode instead: find where the blue image starts on the red ruler and read the number. That is the overlap in pixels. Enter it as `overlap_px` in `config.json`.

**2. Build the final images**

```bash
python3 main.py prepare --geometry     # geometry mode (tape measurements)
python3 main.py prepare                # measured mode (uses overlap_px)
```

Run the same command on both laptops, with the same source image and the same `config.json`. A leftover `--overlap-px N` on one laptop makes the two images disagree.

**3. Show the result**

Before blending (shows the bright band):

```bash
python3 main.py show --side left  --what original --offset-x 1470   # left laptop
python3 main.py show --side right --what original --offset-x 1470   # right laptop
```

After blending (the band should be gone):

```bash
python3 main.py show --side left  --what blended --offset-x 1470    # left laptop
python3 main.py show --side right --what blended --offset-x 1470    # right laptop
```

Press any key to close an image before starting the next step.

To check the alignment, show `original` with a sharp image such as text or vertical lines. In the overlap the two copies must sit exactly on top of each other. If one is shifted sideways or up and down, the setup does not match the numbers (see [Troubleshooting](#troubleshooting)).

If there is no time to type commands, open the PNG files from `images/left/` and `images/right/` in an image viewer and go full screen on the projector. `show` is better because the window has no borders.

**4. Fine-tune (only if the two images aren't blended well)**

Use this when the result still has a visible band or seam.

```bash
python3 main.py tune --side left --offset-x 1470
```

`tune` is controlled with the keyboard. Press **g** / **h** to change the gamma by 0.1 (try 1.8 to 2.4). In measured mode, press **a** / **d** to change the overlap by 1 px (**A** / **D** for 10 px) until the seam disappears. The current values are printed in the terminal, and **t** shows or hides them on the image. Press **S** to save to `config.json`, or **Esc** to cancel. Copy the same values into `config.json` on the other laptop, then run `prepare` and `show` again.

| Key | Action |
| --- | --- |
| `a` / `d` | Overlap −1 px / +1 px |
| `A` / `D` (Shift) | Overlap −10 px / +10 px |
| `g` / `h` | Gamma −0.1 / +0.1 |
| `t` | Show or hide the values on the image |
| `S` | Save `overlap_px` and `gamma` to `config.json` and quit |
| `Esc` | Cancel without saving |

If a key does nothing, click the projector window once so it has keyboard focus.

Notes for tuning:

- **`tune` always shows the measured-mode mask**, built from `overlap_px` in the config (or one sixth of the width if none is set). In geometry mode, use `tune` for the gamma only, and set the overlap to the value from the formula in [Two ways to get the overlap](#two-ways-to-get-the-overlap) so the seam is where geometry mode puts it. The overlap value that `tune` saves is not used by `prepare --geometry`.

## Gamma

A projector does not turn a pixel value into light in a straight line. Roughly, `light = (pixel / 255) ^ gamma`, so a pixel value of 128 gives only about 22% of the light at gamma 2.2. In the overlap the *light* of the two projectors must add up to 1, so the masks are built as a straight ramp in light and then corrected with `mask = ramp ^ (1 / gamma)`. The projector's own curve then undoes the correction.

- **Gamma belongs to the projector and its picture mode, not to the image or the room.** The program cannot read it from the hardware. The value in `config.json` is a setting you find with `tune`.
- **Our value is 1.8.** We found it with `tune` by eye, as the value that made the two images look most blended. It is valid for these projectors with the same picture mode and settings on both. If you change the picture mode or use other projectors, tune again.
- **Both projectors need the same curve.** The code uses one gamma for both. If they differ, no single number fixes both.
- **It only changes the overlap strip.** Outside the overlap the mask is exactly 1, whatever the gamma.
- **Reading the seam:** a *bright* band means the configured gamma is too high, so lower it. A *dark* band means it is too low, so raise it. (A band can also come from a wrong overlap, see Troubleshooting.)
- **The preview cannot show a wrong gamma.** See [Output files](#output-files).

## How the masks are calculated

A mask is an image of numbers from 0 to 1, the same size as the projector image. Each pixel of the picture is multiplied by the mask value at the same position: 1 keeps it, 0 switches it off. Outside the overlap the mask is 1. Inside the overlap the left mask fades from 1 to 0 and the right mask fades from 0 to 1, so the light from the two projectors always adds up to 1.

**Measured mode** (`MaskGenerator.from_overlap_pixels`): the last `overlap_px` columns of the left mask get a straight ramp `1 − (i + 0.5) / overlap_px`, with `i` the column inside the overlap. The right mask is the left mask mirrored. The `+ 0.5` puts each value at the pixel centre, so the two ramps add up to exactly 1 in every column.

**Geometry mode** (`MaskGenerator.generate`):

1. *Forward ray tracing:* a ray from the lens through each pixel hits the screen plane at a point (`Projector.screen_points`).
2. *Inverse ray tracing:* from that screen point, find which pixel of each projector lights it, and whether that pixel is inside the image (`Projector.screen_to_pixel`).
3. Two mask types are built from this:
   - **Type A (step):** `alpha = 1 / counter`, where the counter is the number of projectors lighting the point. In the overlap this is a hard 0.5. The jump leaves visible "scratches", so Type A is only saved for comparison (`masks/*_mask_typeA_step.png`).
   - **Type B (smooth):** `alpha_i = d_i / (d_1 + d_2)`, where `d` is the horizontal distance, in that projector's pixels, from the point to the nearer left or right edge of its image (0 outside it). For two side-by-side projectors this is the same linear ramp as in measured mode. Type B is the one used for the blended images.

**Gamma** is applied last in both modes: `mask = alpha ^ (1 / gamma)`. For example, at gamma 1.8:

| Share of the light from this projector | Mask value sent to the projector |
| --- | --- |
| 75% | 0.85 |
| 50% | 0.68 |
| 25% | 0.46 |

So at the middle of the overlap each mask is 0.68, and the two projectors together give 0.5 + 0.5 = 1 of the light. The pixel masks add up to more than 1 there, which is correct.

`apply_mask` multiplies the image by the mask for every colour channel, rounds, and clips to 0–255. The result is the `_2_blended.png` file.

## Command reference

Global options go before the command:

```bash
python3 main.py [--config config.json] [--out images] <command> [options]
```

| Command | Options | What it does |
| --- | --- | --- |
| `prepare` | `--image PATH`, `--overlap-px N`, `--geometry` | Builds masks, blended images and previews |
| `pattern` | `--side {left,right}`, `--offset-x N`, `--save FILE` | Shows the ruler pattern, or writes it to a file with `--save` (the folder must already exist) |
| `tune` | `--side {left,right}`, `--offset-x N`, `--image PATH` | Live keyboard controls for overlap and gamma |
| `show` | `--side {left,right}`, `--offset-x N`, `--what {original,blended,pattern}`, `--image PATH` | Shows one side full screen |

Defaults: `--image` is `images/original/panorama_lake.jpg`, `--offset-x` is 0, `--what` is `blended`.

`--offset-x` is explained in [Displays](#displays-resolution-and---offset-x). `--image` on `show` displays any image file instead of the prepared one. `--overlap-px N` on `prepare` overrides the config for one run, and `--geometry` ignores `overlap_px` altogether.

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

`pattern --save images/left/left_0_pattern.png` writes the ruler image to a file (used for the `*_0_pattern.png` files).

The source image is stretched to the full screen size (`2 × width − overlap_px` by `height` in measured mode), so use a wide image with a similar shape for best results.

**What the preview is.** The two preview images are a computer simulation of the whole screen: each image is converted to light, the left and right are added in the overlap, and the sum is converted back to pixel values. It is good for checking the maths and for a before/after comparison. It is not a photo of the wall:

- It assumes the gamma you entered is exactly right. The mask and the simulator use the same number and cancel out, so the blended preview looks seamless for any gamma. A wrong gamma only shows on the wall.
- It assumes perfect alignment, identical projectors, and no black level, ambient light or lens effects.

Do not show the preview files on the projectors. Their width is not the projector's.

## Trying it without projectors

- **`prepare`** only reads and writes files, so it runs on any computer. The previews show the effect of the blending.
- **`pattern --save FILE`** writes the ruler to a file without opening a window.
- **`show`, `pattern` and `tune`** open an OpenCV window, so a monitor or an iPad as an extended display can stand in for a projector. Its shape differs from the projector, so expect gray strips, and do not take overlap measurements from it. With a second display use `--offset-x` as described above.

## Design

```
BlendingApp ──owns──► Configurator ──builds──► Projector (2)
     │                 MaskGenerator, ImageSplitter, ScreenSimulator use the Projectors
     └──creates──► ProjectorOutput  (parent: full-screen window on one projector)
                     ├── ImageOutput    final blended still image
                     ├── PatternOutput  ruler for measuring the overlap
                     └── TunerOutput    live keyboard controls for overlap + gamma
```

| File | Class or function | Role |
| --- | --- | --- |
| `pbl4_g2/projector.py` | `Projector`, `intersect_ray_plane()` | Pinhole model, forward and inverse ray tracing, ray-plane intersection |
| `pbl4_g2/mask_generator.py` | `MaskGenerator` | Type A (1/counter) masks, Type B (smooth linear) masks, masks from a given overlap |
| `pbl4_g2/image_splitter.py` | `ImageSplitter`, `apply_mask()` | Cuts the source per projector; multiplies an image by its mask |
| `pbl4_g2/screen_simulator.py` | `ScreenSimulator` | Simulates the screen for the preview |
| `pbl4_g2/configurator.py` | `Configurator` | Reads and writes `config.json`, rebuilds the projectors from `measured`, saves tuning |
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

Coordinate system for the geometry mode: the screen is the plane z = 0, x points right, y points down, and the projectors sit at z < 0 facing +z, so each optical axis is perpendicular to the screen. All lengths are in metres. The model assumes the two projectors are level and at the same height, with no lens shift or keystone.

## Troubleshooting

| What you see | Cause | Fix |
| --- | --- | --- |
| Bright band remains in the overlap | Overlap too small (measured mode), or gamma set too high | Raise the overlap, or lower the gamma with `tune` |
| Dark band in the overlap | Overlap too big (measured mode), or gamma set too low | Lower the overlap, or raise the gamma with `tune` |
| Doubled or ghosted picture in the middle | Projectors not aligned, or the setup does not match the numbers | Repeat step 1 and move the projectors. In geometry mode, measure everything again in one session without moving anything |
| One image sits further left or right than the other | In geometry mode the tape measurements were taken in a different setup; in measured mode `overlap_px` is off by about that shift | Re-measure with the projectors fixed in place (geometry), or read the overlap again from the ruler (measured mode) |
| One image is higher than the other, tilted, or bigger | Projectors at different height, tilted, or different zoom or distance | Level and match the projectors; the software assumes they are level and equal |
| Band only at the top or bottom | One projector is tilted | Level the projectors (lens shift or tilt) |
| Result looks different from what you set | Plain `prepare` used measured mode because `overlap_px` is in the config | Run `prepare --geometry`, or delete `overlap_px` |
| `prepare` output differs between the two laptops | Different `config.json`, source image, or a leftover `--overlap-px` | Use identical files and the same command on both |
| Gray or white strips around the image in full screen | Display resolution or shape differs from `measured.resolution` | Set the projector display to the config resolution, unscaled, and run `prepare` again |
| Window opens on the laptop, not the projector | Displays mirrored, tops not aligned, or wrong `--offset-x` | Use extended displays, align them, and set the offset as in [Displays](#displays-resolution-and---offset-x). As a fallback, drag the window |
| Every command stops with a `ValueError` or `KeyError` at startup | A value in the `measured` block is missing, is text, or the resolution is not written as `"1280 x 800"` | Fix the `measured` block |
| A key does nothing in `tune` | The projector window does not have keyboard focus | Click the window once |
| `cannot read image` | Wrong path | Check the `--image` path |
