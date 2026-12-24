#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file mask_generator.py
@brief Blending masks for two overlapping projectors.

A mask is a factor 0..1 for each projector pixel. In the overlap the masks of both
projectors add up to 1, so the overlap is not brighter than the rest of the picture.
Gamma correction (alpha^(1/gamma)) makes the LIGHT, not the pixel value, add up to 1.
"""
import numpy as np

from pbl4_g2.projector import Projector
# ˄


class MaskGenerator(object):
    # ˅
    """!
    @brief Builds the blending mask of each projector.

    Three kinds of masks:
      - Type A (step): 1 / number of projectors lighting the point;
      - Type B (smooth): linear fade from the distance to each image edge;
      - measured: linear fade over a given overlap (from_overlap_pixels()).
    """

    ## @var TYPE_STEP
    #  Mask type A: step mask (1 / number of projectors).

    ## @var TYPE_SMOOTH
    #  Mask type B: smooth linear mask.

    # ˄

    TYPE_STEP = "A"

    TYPE_SMOOTH = "B"

    def __init__(self, projectors, gamma):

        self.gamma = 1.0

        self.projectors = []

        # ˅
        ## @fn __init__(self, projectors, gamma)
        #  @brief Build the generator.
        #
        #  @param[in] projectors List of Projector (at least two).
        #  @param[in] gamma      Projector display gamma (1.0 = no correction).
        #  @exception ValueError If fewer than two projectors are given.

        if len(projectors) < 2:
            raise ValueError("need at least two projectors to blend")
        ## @var projectors
        #  Projectors to build masks for.
        self.projectors = list(projectors)
        ## @var gamma
        #  Projector display gamma.
        self.gamma = float(gamma)
        # ˄

    def generate(self, mask_type):
        # ˅
        """!
        @brief Geometry mode: the mask of every projector.

        @param[in] mask_type TYPE_STEP or TYPE_SMOOTH.
        @return Dict projector name -> mask, float32 array (height, width) [0..1].
        @exception ValueError If mask_type is unknown.
        """
        masks = {}
        for proj in self.projectors:
            points = proj.screen_points()
            if mask_type == self.TYPE_STEP:
                alpha = self.__step_alpha(proj, points)
            elif mask_type == self.TYPE_SMOOTH:
                alpha = self.__smooth_alpha(proj, points)
            else:
                raise ValueError(f"unknown mask type {mask_type!r}")
            masks[proj.name] = self.apply_gamma(alpha).astype(np.float32)
        return masks
        # ˄

    def __step_alpha(self, proj, points):
        # ˅
        """!
        @brief Type A: 1 divided by the number of projectors lighting each point.

        @param[in] proj   Projector the mask is for.
        @param[in] points Screen points of its pixels [m].
        @return Mask before gamma correction.
        """
        counter = np.ones(points.shape[:2])
        for other in self.projectors:
            if other is proj:
                continue
            counter += self.__is_lit_by(other, points)
        return 1.0 / counter
        # ˄

    def __smooth_alpha(self, proj, points):
        # ˅
        """!
        @brief Type B: own edge distance divided by the sum of all edge distances.

        1 away from the overlap, falling towards 0 at the image edge, so the masks of all
        projectors add up to 1 at every point.

        @param[in] proj   Projector the mask is for.
        @param[in] points Screen points of its pixels [m].
        @return Mask before gamma correction.
        """
        own = self.__edge_distance(proj, points)
        total = own.copy()
        for other in self.projectors:
            if other is not proj:
                total += self.__edge_distance(other, points)
        with np.errstate(divide="ignore", invalid="ignore"):
            alpha = np.where(total > 0, own / total, 1.0)
        return alpha
        # ˄

    @classmethod
    def __is_lit_by(cls, proj, points):
        # ˅
        """!
        @brief Which screen points a projector lights.

        @param[in] proj   Projector to check.
        @param[in] points Screen points, array (..., 3) [m].
        @return 1.0 inside the projector image, otherwise 0.0.
        """
        u, v = proj.screen_to_pixel(points)
        inside = (u >= 0) & (u < proj.width) & (v >= 0) & (v < proj.height)
        return inside.astype(np.float64)
        # ˄

    @classmethod
    def __edge_distance(cls, proj, points):
        # ˅
        """!
        @brief Horizontal distance from each point to the nearer left/right image edge.

        @param[in] proj   Projector to measure against.
        @param[in] points Screen points, array (..., 3) [m].
        @return Distance [px]; 0 outside the image.
        """
        u, v = proj.screen_to_pixel(points)
        d = np.minimum(u, proj.width - u)
        inside = (v >= 0) & (v < proj.height)
        return np.where(inside, np.clip(d, 0.0, None), 0.0)
        # ˄

    def apply_gamma(self, alpha):
        # ˅
        """!
        @brief Gamma correction of a mask: alpha^(1/gamma).

        @param[in] alpha Mask values (clipped to 0..1 first).
        @return Corrected mask.
        """
        return np.power(np.clip(alpha, 0.0, 1.0), 1.0 / self.gamma)
        # ˄

    @classmethod
    def from_overlap_pixels(cls, width, height, overlap_px, gamma):
        # ˅
        """!
        @brief Measured mode: left and right masks from an overlap in pixels.

        The left mask is 1 and falls linearly to 0 across its last overlap_px columns; the
        right mask is its mirror image. Gamma correction is applied.

        @param[in] width      Projector image width [px].
        @param[in] height     Projector image height [px].
        @param[in] overlap_px Overlap [px], 1 .. width - 1.
        @param[in] gamma      Projector display gamma (1.0 = no correction).
        @return {"left": mask, "right": mask}, float32 arrays (height, width) [0..1].
        @exception ValueError If overlap_px is out of range.
        """
        if not 0 < overlap_px < width:
            raise ValueError("overlap_px must be between 1 and width - 1")
        ramp = np.ones(width)
        cols = np.arange(overlap_px) + 0.5
        ramp[width - overlap_px:] = 1.0 - cols / overlap_px
        left = np.tile(ramp, (height, 1))
        right = left[:, ::-1]
        g = 1.0 / float(gamma)
        return {"left": np.power(left, g).astype(np.float32),
                "right": np.power(right, g).astype(np.float32)}
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
