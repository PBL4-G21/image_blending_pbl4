## @file projector.py
#  @brief Pinhole (frustum) model of one projector and the ray-plane geometry.
#
#  Coordinate system (all lengths in metres):
#  - The screen is the plane z = 0, x to the right, y downward.
#  - Projectors sit at z < 0 and point along +z, so their optical axis is
#    perpendicular to the screen (simplified requirement of PBL4 AY2026).

import numpy as np


## @brief Intersect rays with a plane (vectorised).
#
#  Solves  origin + t * direction  for the point lying on the plane
#  n . (p - p0) = 0, i.e. t = n . (p0 - origin) / (n . direction).
#
#  @param origins     Ray origins, shape (..., 3).
#  @param directions  Ray directions, shape (..., 3). Need not be unit length.
#  @param plane_point Any point p0 on the plane, shape (3,).
#  @param plane_normal Plane normal n, shape (3,).
#  @return Intersection points, shape (..., 3). Rays parallel to the plane
#          give NaN.
def intersect_ray_plane(origins, directions, plane_point, plane_normal):
    plane_point = np.asarray(plane_point, dtype=np.float64)
    plane_normal = np.asarray(plane_normal, dtype=np.float64)
    denom = directions @ plane_normal
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((plane_point - origins) @ plane_normal) / denom
    t = np.where(np.abs(denom) < 1e-12, np.nan, t)
    return origins + t[..., None] * directions


## @brief One projector modelled as a pinhole camera run in reverse.
#
#  Forward ray tracing: pixel -> ray -> point on the screen.
#  Inverse ray tracing: point on the screen -> ray back to the lens ->
#  intersection with the projector's image plane -> pixel.
class Projector:

    ## @brief Create a projector.
    #  @param name        Label used in file names and windows, e.g. "left".
    #  @param position    Lens centre (x, y, z) in metres; z must be < 0.
    #  @param resolution  (width, height) of the projected image in pixels.
    #  @param throw_ratio Distance / image width (from the projector manual,
    #                     typically 1.2-2.0).
    def __init__(self, name, position, resolution, throw_ratio):
        ## @brief Label of this projector.
        self.name = name
        ## @brief Lens centre in metres.
        self.position = np.asarray(position, dtype=np.float64)
        ## @brief Projector width and height in pixels.
        self.width, self.height = int(resolution[0]), int(resolution[1])
        ## @brief Distance / image width.
        self.throw_ratio = float(throw_ratio)
        if self.position[2] >= 0:
            raise ValueError("projector must be in front of the screen (z < 0)")

        ## @brief Distance from the lens to the virtual image plane (z = 1 m ahead).
        self._focal = 1.0
        ## @brief Size of one pixel on that virtual image plane, in metres.
        self._pixel_pitch = (self._focal / self.throw_ratio) / self.width

    ## @brief Distance from the lens to the screen in metres.
    #  @return Positive distance.
    def distance(self):
        return -self.position[2]

    ## @brief Rays through the centre of every pixel (forward ray tracing).
    #  @return Unit-free direction vectors, shape (height, width, 3).
    def pixel_rays(self):
        u = (np.arange(self.width) + 0.5 - self.width / 2.0) * self._pixel_pitch
        v = (np.arange(self.height) + 0.5 - self.height / 2.0) * self._pixel_pitch
        uu, vv = np.meshgrid(u, v)
        return np.stack([uu, vv, np.full_like(uu, self._focal)], axis=-1)

    ## @brief Screen point hit by every pixel (ray-plane intersection).
    #  @return Points on the screen plane z = 0, shape (height, width, 3).
    def screen_points(self):
        rays = self.pixel_rays()
        origins = np.broadcast_to(self.position, rays.shape)
        return intersect_ray_plane(origins, rays, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))

    ## @brief Pixel coordinates at which screen points appear (inverse ray tracing).
    #
    #  The ray from each screen point back to the lens is intersected with
    #  the projector's image plane z = position.z + focal.
    #
    #  @param points Screen points, shape (..., 3).
    #  @return (u, v) float pixel coordinates, each shape (...). Pixel
    #          centres are at integer + 0.5.
    def screen_to_pixel(self, points):
        directions = self.position - points
        image_plane_point = self.position + np.array([0.0, 0.0, self._focal])
        hits = intersect_ray_plane(points, directions, image_plane_point, (0.0, 0.0, 1.0))
        u = (hits[..., 0] - image_plane_point[0]) / self._pixel_pitch + self.width / 2.0
        v = (hits[..., 1] - image_plane_point[1]) / self._pixel_pitch + self.height / 2.0
        return u, v

    ## @brief Rectangle lit on the screen.
    #  @return (x_min, x_max, y_min, y_max) in metres.
    def footprint(self):
        half_w = self.distance() / self.throw_ratio / 2.0
        half_h = half_w * self.height / self.width
        x, y = self.position[0], self.position[1]
        return (x - half_w, x + half_w, y - half_h, y + half_h)

    ## @brief Readable summary for logs.
    #  @return One-line description.
    def __repr__(self):
        x0, x1, y0, y1 = self.footprint()
        return (f"Projector({self.name}, {self.width}x{self.height}, "
                f"footprint x {x0:.3f}..{x1:.3f} m, y {y0:.3f}..{y1:.3f} m)")
