## @file main.py
#  @brief Command-line entry point for the PBL4 G2 two-projector blending system.
#
#  @mainpage PBL4 G2 - Two-projector alpha blending
#
#  @section intro Overview
#  Two projectors light one flat screen and overlap in the middle. Without
#  correction the overlap is lit twice. This program builds smooth blending
#  masks so the overlap has the same brightness as the rest of the image.
#
#  @section design Design
#  - BlendingApp runs the commands and owns the other objects.
#  - Configurator reads/writes config.json and builds the Projector objects.
#  - Projector, MaskGenerator, ImageSplitter, ScreenSimulator do the maths.
#  - ProjectorOutput is the parent of everything shown full screen:
#    ImageOutput, PatternOutput, TunerOutput, VideoOutput.
#
#  @section workflow Workflow in the room (one MacBook per projector)
#  1. `python main.py pattern --side left` / `--side right`: ruler pattern,
#     read the overlap in pixels on the screen.
#  2. `python main.py tune --side left --image images/panorama_lake.jpg`:
#     move the sliders until the seam disappears, press S to save.
#  3. `python main.py prepare --image images/panorama_lake.jpg`: blended images.
#  4. `python main.py show --side left` (and right): final full-screen output.
#  5. Extra: `python main.py play --side left --video sample_video.mp4
#     --start-at 14:30:00` (same time on both laptops).

import argparse
import os
import sys

import cv2
import numpy as np

from blending import (MaskGenerator, ImageSplitter, ScreenSimulator, apply_mask,
                      Configurator, ImageOutput, PatternOutput, TunerOutput, VideoOutput)


## @brief Save a 0..1 mask as an 8-bit grey PNG.
#  @param path File to write.
#  @param mask Float mask.
def save_mask(path, mask):
    cv2.imwrite(path, (np.clip(mask, 0, 1) * 255 + 0.5).astype(np.uint8))


## @brief The application: one method per command.
class BlendingApp:

    ## @brief Create the app.
    #  @param config_path Path of config.json.
    #  @param output_dir  Folder for generated images.
    def __init__(self, config_path="config.json", output_dir="ready_to_show"):
        ## @brief Settings (config.json).
        self.config = Configurator(config_path)
        ## @brief Folder for generated images.
        self.output_dir = output_dir
        ## @brief Projectors from the settings, left first.
        self.projectors = self.config.projectors()

    ## @brief Create the output sub-folders: one per laptop, plus masks and preview.
    #  @return Dict folder name -> path.
    def make_folders(self):
        folders = {k: os.path.join(self.output_dir, k) for k in ("left", "right", "masks", "preview")}
        for path in folders.values():
            os.makedirs(path, exist_ok=True)
        return folders

    ## @brief Load an image or report an error.
    #  @param path Image file path.
    #  @return BGR image, or None if it cannot be read.
    @staticmethod
    def read_image(path):
        image = cv2.imread(path)
        if image is None:
            print(f"cannot read image {path}", file=sys.stderr)
        return image

    ## @brief Build masks, blended images and a simulated before/after preview.
    #  @param image_path Source image.
    #  @param overlap_px Overlap to use (0 = take it from config.json).
    #  @param geometry   True = ignore measured overlap, use ray tracing.
    #  @return Process exit code.
    def prepare(self, image_path, overlap_px=0, geometry=False):
        source = self.read_image(image_path)
        if source is None:
            return 1
        folders = self.make_folders()
        gamma = self.config.gamma()
        overlap = 0 if geometry else (overlap_px or self.config.overlap_px())

        if overlap:
            print(f"measured mode: overlap {overlap} px, gamma {gamma}")
            w, h = self.config.resolution()
            masks = MaskGenerator.from_overlap_pixels(w, h, overlap, gamma)
            parts = ImageSplitter.split_by_overlap(source, w, h, overlap)
        else:
            print("geometry mode:")
            for p in self.projectors:
                print(" ", p)
            gen = MaskGenerator(self.projectors, gamma)
            masks = gen.generate(MaskGenerator.TYPE_SMOOTH)
            for name, m in gen.generate(MaskGenerator.TYPE_STEP).items():
                save_mask(os.path.join(folders["masks"], f"{name}_mask_typeA_step.png"), m)
            parts = ImageSplitter(self.projectors).split(source)

        outputs = {}
        for name, mask in masks.items():
            save_mask(os.path.join(folders["masks"], f"{name}_mask.png"), mask)
            outputs[name] = apply_mask(parts[name], mask)
            cv2.imwrite(os.path.join(folders[name], f"{name}_1_original.png"), parts[name])
            cv2.imwrite(os.path.join(folders[name], f"{name}_2_blended.png"), outputs[name])

        if overlap:
            before = ScreenSimulator.render_measured(parts, overlap, gamma)
            after = ScreenSimulator.render_measured(outputs, overlap, gamma)
        else:
            sim = ScreenSimulator(self.projectors, gamma)
            before, after = sim.render(parts), sim.render(outputs)
        cv2.imwrite(os.path.join(folders["preview"], "preview_1_no_blending.png"), before)
        cv2.imwrite(os.path.join(folders["preview"], "preview_2_blended.png"), after)
        print(f"wrote results to {self.output_dir}/  (left/, right/, masks/, preview/)")
        return 0

    ## @brief Show (or save) the ruler pattern for one side.
    #  @param side      "left" or "right".
    #  @param offset_x  x of the projector display.
    #  @param save_path Write the pattern to this file instead of showing it.
    #  @return Process exit code.
    def pattern(self, side, offset_x=0, save_path=None):
        w, h = self.config.resolution()
        out = PatternOutput(side, w, h, offset_x)
        if save_path:
            cv2.imwrite(save_path, out.make())
            print(f"wrote {save_path}")
        else:
            out.run()
        return 0

    ## @brief Live sliders for overlap and gamma; S saves to config.json.
    #  @param side       "left" or "right".
    #  @param image_path Image to tune with.
    #  @param offset_x   x of the projector display.
    #  @return Process exit code.
    def tune(self, side, image_path, offset_x=0):
        source = self.read_image(image_path)
        if source is None:
            return 1
        w, h = self.config.resolution()
        overlap = self.config.overlap_px() or w // 6
        part = ImageSplitter.split_by_overlap(source, w, h, overlap)[side]
        result = TunerOutput(side, part, overlap, self.config.gamma(), offset_x).run()
        if result is None:
            print("cancelled, nothing saved")
            return 0
        self.config.save_tuning(*result)
        print(f"saved overlap_px={result[0]}, gamma={result[1]:.1f} to {self.config.path}")
        print("Use the SAME values on the other laptop, then run 'prepare'.")
        return 0

    ## @brief Show one image full screen on this side's projector.
    #  @param side       "left" or "right".
    #  @param offset_x   x of the projector display.
    #  @param what       "original" (no blending), "blended" or "pattern".
    #  @param image_path Show this file instead (overrides what).
    #  @return Process exit code.
    def show(self, side, offset_x=0, what="blended", image_path=None):
        if what == "pattern" and not image_path:
            w, h = self.config.resolution()
            PatternOutput(side, w, h, offset_x).run()
            return 0
        if not image_path:
            number = "1_original" if what == "original" else "2_blended"
            image_path = os.path.join(self.output_dir, side, f"{side}_{number}.png")
        image = cv2.imread(image_path)
        if image is None:
            print(f"{image_path} not found - run 'prepare' first", file=sys.stderr)
            return 1
        print(f"showing {image_path} (any key closes)")
        ImageOutput(side, image, offset_x).run()
        return 0

    ## @brief Extra feature: play a blended video on one side.
    #  @param side       "left" or "right".
    #  @param video_path Video file.
    #  @param offset_x   x of the projector display.
    #  @param overlap_px Overlap to use (0 = take it from config.json).
    #  @param start_at   HH:MM:SS start time (same on both laptops).
    #  @param loop       Restart at the end.
    #  @return Process exit code.
    def play(self, side, video_path, offset_x=0, overlap_px=0, start_at=None, loop=True):
        overlap = overlap_px or self.config.overlap_px()
        if not overlap:
            print("set overlap_px in config.json first (pattern / tune)", file=sys.stderr)
            return 1
        w, h = self.config.resolution()
        out = VideoOutput(side, video_path, w, h, overlap, self.config.gamma(), offset_x)
        print(f"played {out.run(loop, start_at)} frames")
        return 0


## @brief Build the command-line parser.
#  @return argparse.ArgumentParser.
def build_parser():
    parser = argparse.ArgumentParser(description="PBL4 two-projector blending")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--out", default="ready_to_show",
                        help="folder for generated images (default: ready_to_show)")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_side(p):
        p.add_argument("--side", required=True, choices=["left", "right"])
        p.add_argument("--offset-x", type=int, default=0,
                       help="x of the projector display, e.g. 1440 for an extended screen")

    p = sub.add_parser("prepare", help="build masks and blended images")
    p.add_argument("--image", required=True)
    p.add_argument("--overlap-px", type=int, default=0,
                   help="measured overlap in pixels (overrides config.json)")
    p.add_argument("--geometry", action="store_true",
                   help="ignore measured overlap and use the geometry model")

    pt = sub.add_parser("pattern", help="show a ruler pattern to measure the overlap")
    add_side(pt)
    pt.add_argument("--save", help="write the pattern to this file instead of showing it")

    t = sub.add_parser("tune", help="live sliders for overlap and gamma")
    add_side(t)
    t.add_argument("--image", required=True)

    v = sub.add_parser("play", help="extra: play a blended video on one side")
    add_side(v)
    v.add_argument("--video", required=True)
    v.add_argument("--overlap-px", type=int, default=0)
    v.add_argument("--start-at", help="HH:MM:SS clock time to start (same on both laptops)")
    v.add_argument("--once", action="store_true", help="do not loop")

    s = sub.add_parser("show", help="show one side full screen")
    add_side(s)
    s.add_argument("--what", choices=["original", "blended", "pattern"], default="blended",
                   help="original = without blending (shows the bright band), blended = final")
    s.add_argument("--image", help="show this image file instead")
    return parser


## @brief Parse arguments and run a command.
#  @param argv Arguments (None = sys.argv).
#  @return Process exit code.
def main(argv=None):
    a = build_parser().parse_args(argv)
    app = BlendingApp(a.config, a.out)
    if a.command == "prepare":
        return app.prepare(a.image, a.overlap_px, a.geometry)
    if a.command == "pattern":
        return app.pattern(a.side, a.offset_x, a.save)
    if a.command == "tune":
        return app.tune(a.side, a.image, a.offset_x)
    if a.command == "show":
        return app.show(a.side, a.offset_x, a.what, a.image)
    return app.play(a.side, a.video, a.offset_x, a.overlap_px, a.start_at, not a.once)


if __name__ == "__main__":
    sys.exit(main())
