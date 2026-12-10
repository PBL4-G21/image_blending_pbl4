## @file image_splitter.py
#  @brief Cuts one source image into the part each projector must show.

import cv2
import numpy as np


## @brief Maps a source image onto the screen and samples it per projector.
#
#  The source image is stretched over the area that every projector row
#  shares: the full width of the union of the footprints, and the height
#  range lit by all projectors (so no black bands appear top or bottom).
class ImageSplitter:

    ## @brief Create a splitter.
    #  @param projectors List of Projector objects.
    def __init__(self, projectors):
        ## @brief Projectors sharing the screen.
        self.projectors = list(projectors)
        prints = [p.footprint() for p in self.projectors]
        ## @brief Screen rectangle (x_min, x_max, y_min, y_max) the image is shown on.
        self.screen_rect = (min(f[0] for f in prints), max(f[1] for f in prints),
                            max(f[2] for f in prints), min(f[3] for f in prints))

    ## @brief Image each projector should show, before blending.
    #  @param source BGR image (any size).
    #  @return Dict name -> BGR uint8 image at that projector's resolution.
    def split(self, source):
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


    ## @brief Split for the measured mode (overlap known in pixels, no geometry).
    #  @param source     BGR image.
    #  @param width      Projector width in pixels.
    #  @param height     Projector height in pixels.
    #  @param overlap_px Overlapping pixel columns.
    #  @return Dict {"left": image, "right": image}.
    @staticmethod
    def split_by_overlap(source, width, height, overlap_px):
        total = 2 * width - overlap_px
        wide = cv2.resize(source, (total, height), interpolation=cv2.INTER_AREA)
        return {"left": wide[:, :width].copy(), "right": wide[:, width - overlap_px:].copy()}


## @brief Multiply an image by its mask in linear light.
#  @param image BGR uint8 image.
#  @param mask  Gamma-corrected mask 0..1, same height and width.
#  @return Blended BGR uint8 image.
def apply_mask(image, mask):
    out = image.astype(np.float32) * mask[..., None]
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


## @brief Simulates what the screen shows when all projectors are on.
#
#  Every projector's output is converted to light (pixel ** gamma), placed
#  on the screen by inverse ray tracing, and added. Uniform result = good
#  blending; a bright band = overlap not compensated.
class ScreenSimulator:

    ## @brief Create a simulator.
    #  @param projectors     Projector objects.
    #  @param gamma          Projector gamma (same as in MaskGenerator).
    #  @param pixels_per_m   Resolution of the simulated screen image.
    def __init__(self, projectors, gamma=1.0, pixels_per_m=800):
        ## @brief Projectors on the screen.
        self.projectors = list(projectors)
        ## @brief Display gamma.
        self.gamma = float(gamma)
        ## @brief Simulated pixels per metre.
        self.ppm = float(pixels_per_m)

    ## @brief Render the combined screen image.
    #  @param outputs Dict name -> BGR uint8 image actually sent to each projector.
    #  @return BGR uint8 image of the whole lit screen area.
    def render(self, outputs):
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

    ## @brief Simulated screen for the measured mode: both sides side by side.
    #  @param outputs    Dict {"left": img, "right": img} as sent to the projectors.
    #  @param overlap_px Overlapping pixel columns.
    #  @param gamma      Projector gamma.
    #  @return BGR uint8 image of the combined screen.
    @staticmethod
    def render_measured(outputs, overlap_px, gamma):
        left = (outputs["left"].astype(np.float32) / 255.0) ** gamma
        right = (outputs["right"].astype(np.float32) / 255.0) ** gamma
        h, w = left.shape[:2]
        screen = np.zeros((h, 2 * w - overlap_px, 3), np.float32)
        screen[:, :w] += left
        screen[:, w - overlap_px:] += right
        return (np.clip(screen, 0, 1) ** (1.0 / gamma) * 255 + 0.5).astype(np.uint8)
