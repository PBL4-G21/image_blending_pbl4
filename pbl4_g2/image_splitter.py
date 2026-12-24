#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file image_splitter.py
@brief Cuts the source picture for each projector and applies the blending masks.
"""
import cv2
import numpy as np

from pbl4_g2.projector import Projector
# ˄


class ImageSplitter(object):
    # ˅
    """!
    @brief Cuts the source picture into one picture per projector.
    """
    # ˄

    def __init__(self, projectors):

        self.screen_rect = None

        self.projectors = []

        # ˅
        ## @fn __init__(self, projectors)
        #  @brief Build the splitter and work out the screen rectangle.
        #
        #  The rectangle is the full width covered by the projectors and the height that all
        #  of them light.
        #
        #  @param[in] projectors List of Projector.

        ## @var projectors
        #  Projectors to cut pictures for.
        self.projectors = list(projectors)
        prints = [p.footprint() for p in self.projectors]
        ## @var screen_rect
        #  Screen area the source picture is mapped to: (x0, x1, y0, y1) [m].
        self.screen_rect = (min(f[0] for f in prints), max(f[1] for f in prints),
                            max(f[2] for f in prints), min(f[3] for f in prints))
        # ˄

    def split(self, source):
        # ˅
        """!
        @brief Geometry mode: cut the source with forward ray tracing.

        The source is stretched over the screen rectangle; each projector pixel takes the
        colour of the screen point it lights.

        @param[in] source Source picture (H x W x 3, uint8).
        @return Dict projector name -> picture.
        """
        h_src, w_src = source.shape[:2]
        x0, x1, y0, y1 = self.screen_rect
        parts = {}
        for proj in self.projectors:
            pts = proj.screen_points()
            map_x = ((pts[..., 0] - x0) / (x1 - x0) * w_src - 0.5).astype(np.float32)
            map_y = ((pts[..., 1] - y0) / (y1 - y0) * h_src - 0.5).astype(np.float32)
            parts[proj.name] = cv2.remap(source, map_x, map_y, cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        return parts
        # ˄

    @classmethod
    def split_by_overlap(cls, source, width, height, overlap_px):
        # ˅
        """!
        @brief Measured mode: cut the source using an overlap in pixels.

        The source is resized to (2 * width - overlap_px) x height; left = first width
        columns, right = last width columns.

        @param[in] source     Source picture (H x W x 3, uint8).
        @param[in] width      Projector image width [px].
        @param[in] height     Projector image height [px].
        @param[in] overlap_px Overlap [px].
        @return {"left": picture, "right": picture}.
        """
        total = 2 * width - overlap_px
        wide = cv2.resize(source, (total, height), interpolation=cv2.INTER_AREA)
        return {"left": wide[:, :width].copy(), "right": wide[:, width - overlap_px:].copy()}
        # ˄

    # ˅
    
    # ˄


# ˅
def apply_mask(image, mask):
    """!
    @brief Multiply a picture by a blending mask.

    @param[in] image Picture (H x W x 3, uint8).
    @param[in] mask  Mask (H x W, float) [0..1].
    @return New uint8 picture; the input is not changed.
    """
    out = image.astype(np.float32) * mask[..., None]
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)
# ˄
