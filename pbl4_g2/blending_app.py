#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file blending_app.py
@brief The application: one method per command.

main.py creates one BlendingApp and calls the method of the chosen command.
"""
import os
import sys

import cv2
import numpy as np

from pbl4_g2.configurator import Configurator
from pbl4_g2.image_output import ImageOutput
from pbl4_g2.image_splitter import ImageSplitter, apply_mask
from pbl4_g2.mask_generator import MaskGenerator
from pbl4_g2.pattern_output import PatternOutput
from pbl4_g2.screen_simulator import ScreenSimulator
from pbl4_g2.tuner_output import TunerOutput
# ˄


class BlendingApp(object):
    # ˅
    """!
    @brief The application: one method per command.
    """
    # ˄

    def __init__(self, config_path, output_dir):

        self.output_dir = "images"

        self.config = None

        self.projectors = []

        # ˅
        ## @fn __init__(self, config_path, output_dir)
        #  @brief Load the settings and build the projectors.
        #
        #  @param[in] config_path Path of the settings file.
        #  @param[in] output_dir  Folder for generated pictures.

        ## @var config
        #  Settings manager (Configurator).
        self.config = Configurator(config_path)
        ## @var output_dir
        #  Folder for generated pictures.
        self.output_dir = output_dir
        ## @var projectors
        #  Projectors built from the settings.
        self.projectors = self.config.projectors()
        # ˄

    def make_folders(self):
        # ˅
        """!
        @brief Create the left/, right/, masks/ and preview/ output folders.

        @return Dict folder name -> path.
        """
        folders = {k: os.path.join(self.output_dir, k) for k in ("left", "right", "masks", "preview")}
        for path in folders.values():
            os.makedirs(path, exist_ok=True)
        return folders
        # ˄

    @classmethod
    def read_image(cls, path):
        # ˅
        """!
        @brief Read a picture file.

        @param[in] path Picture file.
        @return The picture, or None if it cannot be read (a message is printed).
        """
        image = cv2.imread(path)
        if image is None:
            print(f"cannot read image {path}", file=sys.stderr)
        return image
        # ˄

    def prepare(self, image_path, overlap_px, geometry):
        # ˅
        """!
        @brief Command "prepare": masks, blended pictures and previews.

        Uses measured mode when an overlap is known (argument or config.json), otherwise
        geometry mode.

        @param[in] image_path Source picture.
        @param[in] overlap_px Overlap [px]; 0 uses the value in config.json.
        @param[in] geometry   True to ignore the overlap and use the geometry model.
        @return Exit code: 0 ok, 1 if the picture cannot be read.
        """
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
            sim = ScreenSimulator(self.projectors, gamma, 800)
            before, after = sim.render(parts), sim.render(outputs)
        cv2.imwrite(os.path.join(folders["preview"], "preview_1_no_blending.png"), before)
        cv2.imwrite(os.path.join(folders["preview"], "preview_2_blended.png"), after)
        print(f"wrote results to {self.output_dir}/  (left/, right/, masks/, preview/)")
        return 0
        # ˄

    def pattern(self, side, offset_x, save_path):
        # ˅
        """!
        @brief Command "pattern": show the ruler pattern, or save it to a file.

        @param[in] side      "left" or "right".
        @param[in] offset_x  X of the projector display on the desktop [px].
        @param[in] save_path File to write the pattern to; None shows it on the projector.
        @return Exit code 0.
        """
        w, h = self.config.resolution()
        out = PatternOutput(side, w, h, offset_x)
        if save_path:
            cv2.imwrite(save_path, out.make())
            print(f"wrote {save_path}")
        else:
            out.run()
        return 0
        # ˄

    def tune(self, side, image_path, offset_x):
        # ˅
        """!
        @brief Command "tune": change the overlap and gamma live on the projector.

        Always shows the measured-mode mask. Starts from the overlap in config.json, or one sixth
        of the projector width if none is set. Saves the chosen values to config.json when s or S
        is pressed.

        @param[in] side       "left" or "right".
        @param[in] image_path Source picture.
        @param[in] offset_x   X of the projector display on the desktop [px].
        @return Exit code: 0 when saved or cancelled, 1 if the picture cannot be read.
        @attention Enter the same values in config.json on the other laptop too.
        """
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
        # ˄

    def show(self, side, offset_x, what, image_path):
        # ˅
        """!
        @brief Command "show": show one side full-screen.

        @param[in] side       "left" or "right".
        @param[in] offset_x   X of the projector display on the desktop [px].
        @param[in] what       "original", "blended" or "pattern".
        @param[in] image_path Picture to show instead of the generated one.
        @return Exit code: 0 ok, 1 if the picture is not found.
        """
        w, h = self.config.resolution()
        if what == "pattern" and not image_path:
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
        # ˄

    # ˅
    
    # ˄


# ˅
def save_mask(path, mask):
    """!
    @brief Save a mask as a grey-scale PNG (0..1 becomes 0..255).

    @param[in] path File to write.
    @param[in] mask Mask (float) [0..1].
    """
    cv2.imwrite(path, (np.clip(mask, 0, 1) * 255 + 0.5).astype(np.uint8))
# ˄
