#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file projector.py
@brief Pinhole model of a projector and ray-plane geometry.

Coordinate system: the screen is the plane z = 0, x points right, y points down,
and the projectors sit at z < 0 facing +z. All lengths are in metres.
"""
import numpy as np
# ˄


class Projector(object):
    # ˅
    """!
    @brief One projector, modelled as a pinhole camera in reverse.

    Each pixel is a ray from the lens. The image plane is at focal length 1 in front of
    the lens, and the pixel pitch is chosen so the projected width matches the throw
    ratio. The optical axis is perpendicular to the screen.
    """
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
        ## @fn __init__(self, name, position, resolution, throw_ratio)
        #  @brief Build the projector.
        #
        #  @param[in] name        "left" or "right".
        #  @param[in] position    Lens position (x, y, z) [m]; z must be negative.
        #  @param[in] resolution  (width, height) [px].
        #  @param[in] throw_ratio Distance to the screen / projected picture width.
        #  @exception ValueError If the projector is not in front of the screen (z >= 0).

        ## @var name
        #  "left" or "right".
        self.name = name
        ## @var position
        #  Lens position (x, y, z) [m].
        self.position = np.asarray(position, dtype=np.float64)
        ## @var width
        #  Width of the projector image [px].

        ## @var height
        #  Height of the projector image [px].
        self.width, self.height = int(resolution[0]), int(resolution[1])
        ## @var throw_ratio
        #  Distance to the screen / projected picture width.
        self.throw_ratio = float(throw_ratio)
        if self.position[2] >= 0:
            raise ValueError("projector must be in front of the screen (z < 0)")

        ## @var __focal
        #  Distance from the lens to the image plane (model units).
        self.__focal = 1.0
        ## @var __pixel_pitch
        #  Size of one pixel on the image plane (model units).
        self.__pixel_pitch = (self.__focal / self.throw_ratio) / self.width
        # ˄

    def distance(self):
        # ˅
        """!
        @brief Distance from the lens to the screen.

        @return Distance [m], positive.
        """
        return -self.position[2]
        # ˄

    def pixel_rays(self):
        # ˅
        """!
        @brief Direction of the ray through the centre of each pixel.

        @return Array (height, width, 3) of ray directions.
        """
        u = (np.arange(self.width) + 0.5 - self.width / 2.0) * self.__pixel_pitch
        v = (np.arange(self.height) + 0.5 - self.height / 2.0) * self.__pixel_pitch
        uu, vv = np.meshgrid(u, v)
        return np.stack([uu, vv, np.full_like(uu, self.__focal)], axis=-1)
        # ˄

    def screen_points(self):
        # ˅
        """!
        @brief Forward ray tracing: where each pixel lands on the screen.

        @return Array (height, width, 3) of screen points (z = 0) [m].
        """
        rays = self.pixel_rays()
        origins = np.broadcast_to(self.position, rays.shape)
        return intersect_ray_plane(origins, rays, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        # ˄

    def screen_to_pixel(self, points):
        # ˅
        """!
        @brief Inverse ray tracing: which pixel lights each screen point.

        Traces a ray from each point back to the lens and intersects it with the image plane.

        @param[in] points Screen points, array (..., 3) [m].
        @return (u, v) pixel coordinates [px], floats. Values outside 0..width or 0..height
                mean this projector does not light the point.
        """
        directions = self.position - points
        image_plane_point = self.position + np.array([0.0, 0.0, self.__focal])
        hits = intersect_ray_plane(points, directions, image_plane_point, (0.0, 0.0, 1.0))
        u = (hits[..., 0] - image_plane_point[0]) / self.__pixel_pitch + self.width / 2.0
        v = (hits[..., 1] - image_plane_point[1]) / self.__pixel_pitch + self.height / 2.0
        return u, v
        # ˄

    def footprint(self):
        # ˅
        """!
        @brief Rectangle this projector covers on the screen.

        @return (x0, x1, y0, y1) [m].
        """
        half_w = self.distance() / self.throw_ratio / 2.0
        half_h = half_w * self.height / self.width
        x, y = self.position[0], self.position[1]
        return (x - half_w, x + half_w, y - half_h, y + half_h)
        # ˄

    def __repr__(self):
        # ˅
        """!
        @brief Short description used when the projector is printed.

        @return Name, resolution and footprint as text.
        """
        x0, x1, y0, y1 = self.footprint()
        return (f"Projector({self.name}, {self.width}x{self.height}, "
                f"footprint x {x0:.3f}..{x1:.3f} m, y {y0:.3f}..{y1:.3f} m)")
        # ˄

    # ˅
    
    # ˄


# ˅
def intersect_ray_plane(origins, directions, plane_point, plane_normal):
    """!
    @brief Intersect rays with a plane.

    For each ray, t in origin + t * direction is chosen so the point lies on the plane:
    t = ((plane_point - origin) . n) / (direction . n).

    @param[in] origins      Ray start points, array (..., 3) [m].
    @param[in] directions   Ray directions, same shape as origins.
    @param[in] plane_point  Any point on the plane (3 values) [m].
    @param[in] plane_normal Normal vector of the plane (3 values).
    @return Intersection points (..., 3) [m]; NaN for rays parallel to the plane.
    """
    plane_point = np.asarray(plane_point, dtype=np.float64)
    plane_normal = np.asarray(plane_normal, dtype=np.float64)
    denom = directions @ plane_normal
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((plane_point - origins) @ plane_normal) / denom
    t = np.where(np.abs(denom) < 1e-12, np.nan, t)
    return origins + t[..., None] * directions
# ˄
