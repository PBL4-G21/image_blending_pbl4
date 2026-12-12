import numpy as np


class MaskGenerator:
    TYPE_STEP = "A"
    TYPE_SMOOTH = "B"

    def __init__(self, projectors, gamma=1.0):
        if len(projectors) < 2:
            raise ValueError("need at least two projectors to blend")
        self.projectors = list(projectors)
        self.gamma = float(gamma)

    def generate(self, mask_type=TYPE_SMOOTH):
        masks = {}
        for proj in self.projectors:
            points = proj.screen_points()
            if mask_type == self.TYPE_STEP:
                alpha = self._step_alpha(proj, points)
            elif mask_type == self.TYPE_SMOOTH:
                alpha = self._smooth_alpha(proj, points)
            else:
                raise ValueError(f"unknown mask type {mask_type!r}")
            masks[proj.name] = self.apply_gamma(alpha).astype(np.float32)
        return masks

    def _step_alpha(self, proj, points):
        counter = np.ones(points.shape[:2])
        for other in self.projectors:
            if other is proj:
                continue
            counter += self._is_lit_by(other, points)
        return 1.0 / counter

    def _smooth_alpha(self, proj, points):
        own = self._edge_distance(proj, points)
        total = own.copy()
        for other in self.projectors:
            if other is not proj:
                total += self._edge_distance(other, points)
        with np.errstate(divide="ignore", invalid="ignore"):
            alpha = np.where(total > 0, own / total, 1.0)
        return alpha

    @staticmethod
    def _is_lit_by(proj, points):
        u, v = proj.screen_to_pixel(points)
        inside = (u >= 0) & (u < proj.width) & (v >= 0) & (v < proj.height)
        return inside.astype(np.float64)

    @staticmethod
    def _edge_distance(proj, points):
        u, v = proj.screen_to_pixel(points)
        d = np.minimum(u, proj.width - u)
        inside = (v >= 0) & (v < proj.height)
        return np.where(inside, np.clip(d, 0.0, None), 0.0)

    def apply_gamma(self, alpha):
        return np.power(np.clip(alpha, 0.0, 1.0), 1.0 / self.gamma)

    @staticmethod
    def from_overlap_pixels(width, height, overlap_px, gamma=1.0):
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
