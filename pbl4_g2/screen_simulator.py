#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file screen_simulator.py
@brief Simulates the screen with both projectors on, for the before/after preview.
"""
import cv2
import numpy as np

from pbl4_g2.projector import Projector
# ˄


class ScreenSimulator(object):
    # ˅
    """!
    @brief Simulates the screen when both projectors are on (for the preview).

    Pixel values are turned into light with the gamma, added, and turned back.
    """
    # ˄

    def __init__(self, projectors, gamma, pixels_per_m):

        self.gamma = 1.0

        self.ppm = 800.0

        self.projectors = []

        # ˅
        ## @fn __init__(self, projectors, gamma, pixels_per_m)
        #  @brief Build the simulator.
        #
        #  @param[in] projectors   List of Projector.
        #  @param[in] gamma        Projector display gamma.
        #  @param[in] pixels_per_m Preview resolution [px/m].

        ## @var projectors
        #  Projectors on the simulated screen.
        self.projectors = list(projectors)
        ## @var gamma
        #  Projector display gamma.
        self.gamma = float(gamma)
        ## @var ppm
        #  Preview resolution [px/m].
        self.ppm = float(pixels_per_m)
        # ˄

    def render(self, outputs):
        # ˅
        """!
        @brief Geometry mode: render the screen with inverse ray tracing.

        @param[in] outputs Dict projector name -> picture sent to that projector.
        @return Simulated screen picture (uint8).
        """
        prints = [p.footprint() for p in self.projectors]
        x0, x1 = min(f[0] for f in prints), max(f[1] for f in prints)
        y0, y1 = min(f[2] for f in prints), max(f[3] for f in prints)
        w, h = int(round((x1 - x0) * self.ppm)), int(round((y1 - y0) * self.ppm))
        xs = x0 + (np.arange(w) + 0.5) / self.ppm
        ys = y0 + (np.arange(h) + 0.5) / self.ppm
        xx, yy = np.meshgrid(xs, ys)
        points = np.stack([xx, yy, np.zeros_like(xx)], axis=-1)

        light = np.zeros((h, w, 3), np.float32)
        for proj in self.projectors:
            u, v = proj.screen_to_pixel(points)
            img = (outputs[proj.name].astype(np.float32) / 255.0) ** self.gamma
            light += cv2.remap(img, (u - 0.5).astype(np.float32), (v - 0.5).astype(np.float32),
                               cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        shown = np.clip(light, 0, 1) ** (1.0 / self.gamma)
        return (shown * 255 + 0.5).astype(np.uint8)
        # ˄

    @classmethod
    def render_measured(cls, outputs, overlap_px, gamma):
        # ˅
        """!
        @brief Measured mode: put the two pictures side by side with an overlap.

        @param[in] outputs    {"left": picture, "right": picture}.
        @param[in] overlap_px Overlap [px].
        @param[in] gamma      Projector display gamma.
        @return Simulated screen picture (uint8), 2 * width - overlap_px wide [px].
        """
        left = (outputs["left"].astype(np.float32) / 255.0) ** gamma
        right = (outputs["right"].astype(np.float32) / 255.0) ** gamma
        h, w = left.shape[:2]
        screen = np.zeros((h, 2 * w - overlap_px, 3), np.float32)
        screen[:, :w] += left
        screen[:, w - overlap_px:] += right
        return (np.clip(screen, 0, 1) ** (1.0 / gamma) * 255 + 0.5).astype(np.uint8)
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
