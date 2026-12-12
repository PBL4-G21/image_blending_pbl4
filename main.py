import argparse
import os
import sys

import cv2
import numpy as np

from mask_generator import MaskGenerator
from image_splitter import ImageSplitter, ScreenSimulator, apply_mask
from configurator import Configurator
from output import ImageOutput, PatternOutput, TunerOutput

ORIGINAL = "images/original/panorama_lake.jpg"

def save_mask(path, mask):
    cv2.imwrite(path, (np.clip(mask, 0, 1) * 255 + 0.5).astype(np.uint8))


class BlendingApp:
    def __init__(self, config_path="config.json", output_dir="images"):
        self.config = Configurator(config_path)
        self.output_dir = output_dir
        self.projectors = self.config.projectors()

    def make_folders(self):
        folders = {k: os.path.join(self.output_dir, k) for k in ("left", "right", "masks", "preview")}
        for path in folders.values():
            os.makedirs(path, exist_ok=True)
        return folders

    @staticmethod
    def read_image(path):
        image = cv2.imread(path)
        if image is None:
            print(f"cannot read image {path}", file=sys.stderr)
        return image

    def prepare(self, image_path=ORIGINAL, overlap_px=0, geometry=False):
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

    def pattern(self, side, offset_x=0, save_path=None):
        w, h = self.config.resolution()
        out = PatternOutput(side, w, h, offset_x)
        if save_path:
            cv2.imwrite(save_path, out.make())
            print(f"wrote {save_path}")
        else:
            out.run()
        return 0

    def tune(self, side, image_path=ORIGINAL, offset_x=0):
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

    def show(self, side, offset_x=0, what="blended", image_path=None):
        w, h = self.config.resolution()
        if what == "pattern" and not image_path:
            # w, h = self.config.resolution()
            PatternOutput(side, w, h, offset_x).run()
            return 0
        if not image_path:
            number = "1_original" if what == "original" else "2_blended"
            image_path = os.path.join(self.output_dir, side, f"{side}_{number}.png")
        image = self.read_image(image_path)
        if image is None:
            print(f"{image_path} not found - run 'prepare' first", file=sys.stderr)
            return 1
        image = cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA)
        print(f"showing {image_path} (any key closes)")
        ImageOutput(side, image, offset_x).run()
        return 0

def build_parser():
    parser = argparse.ArgumentParser(description="PBL4 two-projector blending")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--out", default="images",
                        help="folder for generated images (default: images)")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_side(p):
        p.add_argument("--side", required=True, choices=["left", "right"])
        p.add_argument("--offset-x", type=int, default=0,
                       help="x of the projector display, e.g. 1440 for an extended screen")

    p = sub.add_parser("prepare", help="build masks and blended images")
    p.add_argument("--image", default=ORIGINAL)
    p.add_argument("--overlap-px", type=int, default=0,
                   help="measured overlap in pixels (overrides config.json)")
    p.add_argument("--geometry", action="store_true",
                   help="ignore measured overlap and use the geometry model")

    pt = sub.add_parser("pattern", help="show a ruler pattern to measure the overlap")
    add_side(pt)
    pt.add_argument("--save", help="write the pattern to this file instead of showing it")

    t = sub.add_parser("tune", help="live sliders for overlap and gamma")
    add_side(t)
    t.add_argument("--image", default=ORIGINAL)

    s = sub.add_parser("show", help="show one side full screen")
    add_side(s)
    s.add_argument("--what", choices=["original", "blended", "pattern"], default="blended",
                   help="original = without blending (shows the bright band), blended = final")
    s.add_argument("--image", help="show this image file instead")
    return parser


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


if __name__ == "__main__":
    sys.exit(main())
