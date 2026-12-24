#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file tuner_output.py
@brief Full-screen window for changing the overlap and gamma with keys.
"""
import cv2
import numpy as np

from pbl4_g2.mask_generator import MaskGenerator
from pbl4_g2.projector_output import ProjectorOutput
# ˄


class TunerOutput(ProjectorOutput):
    # ˅
    """!
    @brief Live tuner on the projector: change the overlap and gamma with keys.
    """
    # ˄

    def __init__(self, side, part, overlap_px, gamma, offset_x):

        self.part = None

        self.overlap_px = 0

        self.gamma = 2.2

        # ˅
        ## @fn __init__(self, side, part, overlap_px, gamma, offset_x)
        #  @brief Build the tuner.
        #
        #  @param[in] side       "left" or "right".
        #  @param[in] part       This side's part of the source picture, not blended.
        #  @param[in] overlap_px Starting overlap [px].
        #  @param[in] gamma      Starting projector display gamma.
        #  @param[in] offset_x   X of the projector display on the desktop [px].

        super().__init__(side, offset_x, 0)
        ## @var part
        #  This side's part of the source picture.
        self.part = part
        ## @var overlap_px
        #  Current overlap [px].
        self.overlap_px = int(overlap_px)
        ## @var gamma
        #  Current projector display gamma.
        self.gamma = float(gamma)
        # ˄

    def frame(self):
        # ˅
        """!
        @brief Blended picture for the current overlap and gamma.

        @return Picture (uint8).
        """
        h, w = self.part.shape[:2]
        ov = min(max(self.overlap_px, 1), w - 1)
        mask = MaskGenerator.from_overlap_pixels(w, h, ov, self.gamma)[self.side]
        out = self.part.astype(np.float32) * mask[..., None]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)
        # ˄

    def run(self):
        # ˅
        """!
        @brief Run the tuner until S or Esc.

        Keys: a/d overlap -1/+1 px, A/D -10/+10 px, g/h gamma -0.1/+0.1 (0.1 .. 4.0),
        t shows the values on the picture, s or S saves, Esc cancels. The values are also printed.

        @return (overlap_px, gamma) after s or S; None after Esc.
        """
        self.open_window()
        w = self.part.shape[1]
        steps = {ord("a"): (-1, 0.0),  ord("d"): (1, 0.0),
                 ord("A"): (-10, 0.0), ord("D"): (10, 0.0),
                 ord("g"): (0, -0.1),  ord("h"): (0, 0.1)}
        show_values = False
        result = None
        print("a/d overlap -1/+1, A/D -10/+10, g/h gamma -0.1/+0.1, "
              "t values on image, S save, Esc cancel")
        print(f"overlap px = {self.overlap_px}, gamma = {self.gamma:.1f}")

        while True:
            image = self.frame()
            if show_values:
                text = f"overlap {self.overlap_px}  gamma {self.gamma:.1f}"
                cv2.putText(image, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                            1.0, (0, 255, 255), 2, cv2.LINE_AA)
            self.show_frame(image)

            key = self.wait_key(30)
            if key in steps:
                d_overlap, d_gamma = steps[key]
                self.overlap_px = min(max(self.overlap_px + d_overlap, 1), w - 1)
                self.gamma = round(min(max(self.gamma + d_gamma, 0.1), 4.0), 1)
                print(f"overlap px = {self.overlap_px}, gamma = {self.gamma:.1f}")
            elif key == ord("t"):
                show_values = not show_values
            elif key in (ord("s"), ord("S")):
                result = (self.overlap_px, self.gamma)
                break
            elif key == 27:
                break

        self.close_window()
        cv2.waitKey(1)                 # lets macOS actually close the window
        return result
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
