#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
import numpy as np
# ˄


class Projector(object):
    # ˅
    
    # ˄

    def __init__(self, name, position, resolution, throw_ratio):

        self.name = ""

        self.position = None

        self.width = 0

        self.height = 0

        self.throw_ratio = 0.0

        self.__focal = 1.0

        self.__pixel_pitch = 0.0

        # ˅
        self.name = name
        self.position = np.asarray(position, dtype=np.float64)
        self.width, self.height = int(resolution[0]), int(resolution[1])
        self.throw_ratio = float(throw_ratio)
        if self.position[2] >= 0:
            raise ValueError("projector must be in front of the screen (z < 0)")

        self.__focal = 1.0
        self.__pixel_pitch = (self.__focal / self.throw_ratio) / self.width
        # ˄

    def distance(self):
        # ˅
        return -self.position[2]
        # ˄

    def pixel_rays(self):
        # ˅
        u = (np.arange(self.width) + 0.5 - self.width / 2.0) * self.__pixel_pitch
        v = (np.arange(self.height) + 0.5 - self.height / 2.0) * self.__pixel_pitch
        uu, vv = np.meshgrid(u, v)
        return np.stack([uu, vv, np.full_like(uu, self.__focal)], axis=-1)
        # ˄

    def screen_points(self):
        # ˅
        rays = self.pixel_rays()
        origins = np.broadcast_to(self.position, rays.shape)
        return intersect_ray_plane(origins, rays, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        # ˄

    def screen_to_pixel(self, points):
        # ˅
        directions = self.position - points
        image_plane_point = self.position + np.array([0.0, 0.0, self.__focal])
        hits = intersect_ray_plane(points, directions, image_plane_point, (0.0, 0.0, 1.0))
        u = (hits[..., 0] - image_plane_point[0]) / self.__pixel_pitch + self.width / 2.0
        v = (hits[..., 1] - image_plane_point[1]) / self.__pixel_pitch + self.height / 2.0
        return u, v
        # ˄

    def footprint(self):
        # ˅
        half_w = self.distance() / self.throw_ratio / 2.0
        half_h = half_w * self.height / self.width
        x, y = self.position[0], self.position[1]
        return (x - half_w, x + half_w, y - half_h, y + half_h)
        # ˄

    def __repr__(self):
        # ˅
        x0, x1, y0, y1 = self.footprint()
        return (f"Projector({self.name}, {self.width}x{self.height}, "
                f"footprint x {x0:.3f}..{x1:.3f} m, y {y0:.3f}..{y1:.3f} m)")
        # ˄

    # ˅
    
    # ˄


# ˅
def intersect_ray_plane(origins, directions, plane_point, plane_normal):
    plane_point = np.asarray(plane_point, dtype=np.float64)
    plane_normal = np.asarray(plane_normal, dtype=np.float64)
    denom = directions @ plane_normal
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((plane_point - origins) @ plane_normal) / denom
    t = np.where(np.abs(denom) < 1e-12, np.nan, t)
    return origins + t[..., None] * directions
# ˄
