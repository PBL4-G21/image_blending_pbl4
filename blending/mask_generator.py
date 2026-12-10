## @file mask_generator.py
#  @brief Builds alpha-blending masks for overlapping projectors.
#
#  Two mask types, as in the PBL4 lecture:
#  - Type A (step):   alpha = 1 / (number of projectors lighting the point).
#                     Easy, but the steps leave visible "scratches".
#  - Type B (smooth): alpha ramps linearly from 1 to 0 across the overlap,
#                     so the masks of all projectors always sum to 1.

import numpy as np

from .projector import Projector


## @brief Creates one blending mask per projector.
class MaskGenerator:

    ## @brief 1 / counter masks (discontinuous).
    TYPE_STEP = "A"
    ## @brief Linear ramp masks (continuous).
    TYPE_SMOOTH = "B"

    ## @brief Create a generator for a set of projectors.
    #  @param projectors List of Projector objects lighting the same screen.
    #  @param gamma      Projector gamma. 1.0 = no correction; about 2.2 for
    #                    typical projectors, so the ramp looks linear to the eye.
    def __init__(self, projectors, gamma=1.0):
        if len(projectors) < 2:
            raise ValueError("need at least two projectors to blend")
        ## @brief Projectors to blend.
        self.projectors = list(projectors)
        ## @brief Gamma used in apply_gamma().
        self.gamma = float(gamma)

    ## @brief Masks for every projector.
    #  @param mask_type MaskGenerator.TYPE_STEP or MaskGenerator.TYPE_SMOOTH.
    #  @return Dict name -> float32 array (height, width) with values 0..1,
    #          already gamma-corrected.
    def generate(self, mask_type=TYPE_SMOOTH):
        masks = {}
        for proj in self.projectors:
            points = proj.screen_points()                 # forward ray tracing
            if mask_type == self.TYPE_STEP:
                alpha = self._step_alpha(proj, points)
            elif mask_type == self.TYPE_SMOOTH:
                alpha = self._smooth_alpha(proj, points)
            else:
                raise ValueError(f"unknown mask type {mask_type!r}")
            masks[proj.name] = self.apply_gamma(alpha).astype(np.float32)
        return masks

    ## @brief Type A: 1 / number of projectors that light each point.
    #  @param proj   Projector whose mask is built.
    #  @param points Its screen points, shape (h, w, 3).
    #  @return Alpha values, shape (h, w).
    def _step_alpha(self, proj, points):
        counter = np.ones(points.shape[:2])               # proj itself lights it
        for other in self.projectors:
            if other is proj:
                continue
            counter += self._is_lit_by(other, points)     # inverse ray tracing
        return 1.0 / counter

    ## @brief Type B: weight by horizontal distance to each footprint edge.
    #
    #  w_i(p) = d_i(p) / sum_j d_j(p), where d_i is the distance from p to the
    #  nearer left/right edge of projector i's lit area (0 outside it).
    #  For two side-by-side projectors this is exactly the linear 1 -> 0 ramp
    #  across the overlap, and the weights always sum to 1.
    #
    #  @param proj   Projector whose mask is built.
    #  @param points Its screen points, shape (h, w, 3).
    #  @return Alpha values, shape (h, w).
    def _smooth_alpha(self, proj, points):
        own = self._edge_distance(proj, points)
        total = own.copy()
        for other in self.projectors:
            if other is not proj:
                total += self._edge_distance(other, points)
        with np.errstate(divide="ignore", invalid="ignore"):
            alpha = np.where(total > 0, own / total, 1.0)
        return alpha

    ## @brief 1 where the screen points are lit by a projector, else 0.
    #  @param proj   Projector to test.
    #  @param points Screen points, shape (..., 3).
    #  @return Float array of 0/1, shape (...).
    @staticmethod
    def _is_lit_by(proj, points):
        u, v = proj.screen_to_pixel(points)
        inside = (u >= 0) & (u < proj.width) & (v >= 0) & (v < proj.height)
        return inside.astype(np.float64)

    ## @brief Horizontal distance (in that projector's pixels) to its nearer edge.
    #  @param proj   Projector whose lit area is used.
    #  @param points Screen points, shape (..., 3).
    #  @return Distance >= 0; 0 outside the lit area.
    @staticmethod
    def _edge_distance(proj, points):
        u, v = proj.screen_to_pixel(points)
        d = np.minimum(u, proj.width - u)
        inside = (v >= 0) & (v < proj.height)
        return np.where(inside, np.clip(d, 0.0, None), 0.0)

    ## @brief Gamma-correct a linear-light alpha so the projector emits it.
    #  @param alpha Linear alpha 0..1.
    #  @return alpha ** (1 / gamma).
    def apply_gamma(self, alpha):
        return np.power(np.clip(alpha, 0.0, 1.0), 1.0 / self.gamma)

    ## @brief Quick masks from a measured overlap, no geometry needed.
    #
    #  Use this in the room: project a test pattern, measure how many pixel
    #  columns overlap, and pass that number here.
    #
    #  @param width      Projector width in pixels.
    #  @param height     Projector height in pixels.
    #  @param overlap_px Number of overlapping pixel columns.
    #  @param gamma      Projector gamma (see __init__).
    #  @return Dict {"left": mask, "right": mask}, float32 (height, width).
    @staticmethod
    def from_overlap_pixels(width, height, overlap_px, gamma=1.0):
        if not 0 < overlap_px < width:
            raise ValueError("overlap_px must be between 1 and width - 1")
        ramp = np.ones(width)
        cols = np.arange(overlap_px) + 0.5
        ramp[width - overlap_px:] = 1.0 - cols / overlap_px     # 1 -> 0
        left = np.tile(ramp, (height, 1))
        right = left[:, ::-1]                                    # 0 -> 1
        g = 1.0 / float(gamma)
        return {"left": np.power(left, g).astype(np.float32),
                "right": np.power(right, g).astype(np.float32)}
