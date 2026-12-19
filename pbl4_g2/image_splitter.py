#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
import cv2
import numpy as np

from pbl4_g2.projector import Projector
# ˄


class ImageSplitter(object):
    # ˅
    
    # ˄

    def __init__(self, projectors):

        self.screen_rect = None

        self.projectors = []

        # ˅
        self.projectors = list(projectors)
        prints = [p.footprint() for p in self.projectors]
        self.screen_rect = (min(f[0] for f in prints), max(f[1] for f in prints),
                            max(f[2] for f in prints), min(f[3] for f in prints))
        # ˄

    def split(self, source):
        # ˅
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
        total = 2 * width - overlap_px
        wide = cv2.resize(source, (total, height), interpolation=cv2.INTER_AREA)
        return {"left": wide[:, :width].copy(), "right": wide[:, width - overlap_px:].copy()}
        # ˄

    # ˅
    
    # ˄


# ˅
def apply_mask(image, mask):
    out = image.astype(np.float32) * mask[..., None]
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)
# ˄
