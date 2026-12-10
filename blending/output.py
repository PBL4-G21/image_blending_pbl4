## @file output.py
#  @brief Everything that appears full screen on a projector.
#
#  ProjectorOutput is the parent class: it owns the full-screen window on
#  the projector attached to this laptop. The four child classes only say
#  WHAT to show:
#  - ImageOutput:   the final blended still image
#  - PatternOutput: a ruler pattern for measuring the overlap
#  - TunerOutput:   live sliders for overlap and gamma
#  - VideoOutput:   a blended video (extra feature)

import datetime
import time

import cv2
import numpy as np

from .mask_generator import MaskGenerator


## @brief Parent class: a full-screen window on one projector.
#
#  In H708/H709 each projector is driven by its own MacBook Air, so every
#  laptop runs one output for its own side.
class ProjectorOutput:

    ## @brief Create the output (the window opens in run()).
    #  @param side     "left" or "right".
    #  @param offset_x Left edge of the projector display on the desktop
    #                  (0 if mirrored, laptop width e.g. 1440 if extended).
    #  @param offset_y Top edge of the projector display, usually 0.
    def __init__(self, side, offset_x=0, offset_y=0):
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        ## @brief Which projector this laptop drives.
        self.side = side
        ## @brief x of the projector display in pixels.
        self.offset_x = int(offset_x)
        ## @brief y of the projector display in pixels.
        self.offset_y = int(offset_y)
        ## @brief OpenCV window name, e.g. "ImageOutput-left".
        self.window_name = f"{type(self).__name__}-{side}"

    ## @brief Open the window full screen on the projector.
    def open_window(self):
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.moveWindow(self.window_name, self.offset_x, self.offset_y)
        cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN,
                              cv2.WINDOW_FULLSCREEN)

    ## @brief Put one frame on the projector.
    #  @param image BGR uint8 image at projector resolution.
    def show_frame(self, image):
        cv2.imshow(self.window_name, image)

    ## @brief Wait for a key press.
    #  @param ms Milliseconds to wait (0 = forever).
    #  @return Key code (Esc = 27).
    def wait_key(self, ms=0):
        return cv2.waitKey(ms) & 0xFF

    ## @brief Close the window.
    def close_window(self):
        cv2.destroyWindow(self.window_name)

    ## @brief Show the output until the user quits. Each child class defines it.
    #  @return Child-specific result.
    def run(self):
        raise NotImplementedError("child classes implement run()")


## @brief Child: the final blended still image.
class ImageOutput(ProjectorOutput):

    ## @brief Create the output.
    #  @param side     "left" or "right".
    #  @param image    Blended BGR image for this side.
    #  @param offset_x x of the projector display.
    def __init__(self, side, image, offset_x=0):
        super().__init__(side, offset_x)
        ## @brief Blended image to show.
        self.image = image

    ## @brief Show the image until a key is pressed.
    #  @return Key code that closed the window.
    def run(self):
        self.open_window()
        self.show_frame(self.image)
        key = self.wait_key(0)
        self.close_window()
        return key


## @brief Child: ruler pattern for reading the overlap width on the screen.
#
#  Lines every 10 px, labels every 100 px, counted from the inner edge (the
#  edge facing the other projector), so you read the overlap directly where
#  the other projector's image ends.
class PatternOutput(ProjectorOutput):

    ## @brief Tells pytest this is not a test class.
    __test__ = False

    ## @brief Create the output.
    #  @param side     "left" or "right".
    #  @param width    Projector width in pixels.
    #  @param height   Projector height in pixels.
    #  @param offset_x x of the projector display.
    def __init__(self, side, width, height, offset_x=0):
        super().__init__(side, offset_x)
        ## @brief Projector width in pixels.
        self.width = int(width)
        ## @brief Projector height in pixels.
        self.height = int(height)

    ## @brief Draw the ruler pattern.
    #  @return BGR uint8 image of size (height, width).
    def make(self):
        img = np.zeros((self.height, self.width, 3), np.uint8)
        colour = (0, 0, 255) if self.side == "left" else (255, 128, 0)   # red / blue
        mid = self.height // 2
        for d in range(0, self.width, 10):                               # d = px from inner edge
            x = self.width - 1 - d if self.side == "left" else d
            length = 60 if d % 100 == 0 else 35 if d % 50 == 0 else 15
            cv2.line(img, (x, mid - length), (x, mid + length), colour, 1)
            if d % 100 == 0 and 0 < d < self.width - 40:
                text = str(d)
                (tw, _), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
                cv2.putText(img, text, (x - tw // 2, mid + 100), cv2.FONT_HERSHEY_SIMPLEX,
                            0.8, colour, 2, cv2.LINE_AA)
        cv2.rectangle(img, (0, 0), (self.width - 1, self.height - 1), (255, 255, 255), 2)
        cv2.putText(img, self.side.upper(), (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 2.0,
                    (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(img, "numbers = px from the inner edge", (40, self.height - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 200, 200), 2, cv2.LINE_AA)
        return img

    ## @brief Show the pattern until a key is pressed.
    #  @return Key code that closed the window.
    def run(self):
        self.open_window()
        self.show_frame(self.make())
        key = self.wait_key(0)
        self.close_window()
        return key


## @brief Child: live sliders for overlap and gamma on one projector.
class TunerOutput(ProjectorOutput):

    ## @brief Create the output.
    #  @param side       "left" or "right".
    #  @param part       This side's image before blending (BGR uint8).
    #  @param overlap_px Starting overlap in pixels.
    #  @param gamma      Starting gamma.
    #  @param offset_x   x of the projector display.
    def __init__(self, side, part, overlap_px, gamma, offset_x=0):
        super().__init__(side, offset_x)
        ## @brief Unblended image for this side.
        self.part = part
        ## @brief Current overlap in pixels.
        self.overlap_px = int(overlap_px)
        ## @brief Current gamma.
        self.gamma = float(gamma)

    ## @brief Blended frame for the current slider values.
    #  @return BGR uint8 image.
    def frame(self):
        h, w = self.part.shape[:2]
        ov = min(max(self.overlap_px, 1), w - 1)
        mask = MaskGenerator.from_overlap_pixels(w, h, ov, self.gamma)[self.side]
        out = self.part.astype(np.float32) * mask[..., None]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)

    ## @brief Show sliders until S (save) or Esc (cancel).
    #  @return (overlap_px, gamma) if saved, otherwise None.
    def run(self):
        self.open_window()
        w = self.part.shape[1]
        cv2.createTrackbar("overlap px", self.window_name, self.overlap_px, w - 1, lambda v: None)
        cv2.createTrackbar("gamma x10", self.window_name, int(self.gamma * 10), 40, lambda v: None)
        while True:
            self.overlap_px = max(1, cv2.getTrackbarPos("overlap px", self.window_name))
            self.gamma = max(1, cv2.getTrackbarPos("gamma x10", self.window_name)) / 10.0
            self.show_frame(self.frame())
            key = self.wait_key(30)
            if key in (ord("s"), ord("S")):
                self.close_window()
                return self.overlap_px, self.gamma
            if key == 27:
                self.close_window()
                return None


## @brief Child (extra feature): a blended video on one projector.
#
#  Both laptops play the same file; give both the same --start-at clock time
#  to start together (sync is only as good as the laptop clocks, ~0.1-0.5 s).
class VideoOutput(ProjectorOutput):

    ## @brief Create the output.
    #  @param side       "left" or "right".
    #  @param path       Video file path (.mp4, .mov ...).
    #  @param width      Projector width in pixels.
    #  @param height     Projector height in pixels.
    #  @param overlap_px Overlapping pixel columns.
    #  @param gamma      Projector gamma.
    #  @param offset_x   x of the projector display.
    def __init__(self, side, path, width, height, overlap_px, gamma, offset_x=0):
        super().__init__(side, offset_x)
        ## @brief Video file path.
        self.path = path
        ## @brief Projector width in pixels.
        self.width = int(width)
        ## @brief Projector height in pixels.
        self.height = int(height)
        ## @brief Overlapping pixel columns.
        self.overlap_px = int(overlap_px)
        ## @brief Mask for this side, computed once and reused for every frame.
        self.mask = MaskGenerator.from_overlap_pixels(width, height, overlap_px, gamma)[side]

    ## @brief Blend one video frame for this side.
    #  @param frame Full video frame (BGR uint8, any size).
    #  @return BGR uint8 image at projector resolution.
    def blend_frame(self, frame):
        total = 2 * self.width - self.overlap_px
        wide = cv2.resize(frame, (total, self.height), interpolation=cv2.INTER_AREA)
        start = 0 if self.side == "left" else self.width - self.overlap_px
        part = wide[:, start:start + self.width].astype(np.float32)
        return np.clip(part * self.mask[..., None] + 0.5, 0, 255).astype(np.uint8)

    ## @brief Wait until a wall-clock time like "14:30:00" (today).
    #  @param start_at Time string HH:MM:SS, or None to start at once.
    @staticmethod
    def wait_until(start_at):
        if not start_at:
            return
        now = datetime.datetime.now()
        target = datetime.datetime.combine(now.date(), datetime.time.fromisoformat(start_at))
        delay = (target - now).total_seconds()
        if delay > 0:
            print(f"starting in {delay:.1f} s ...")
            time.sleep(delay)

    ## @brief Play the video. Esc stops, Space pauses.
    #  @param loop     Restart at the end if True.
    #  @param start_at Optional HH:MM:SS start time for syncing two laptops.
    #  @return Number of frames shown.
    def run(self, loop=True, start_at=None):
        cap = cv2.VideoCapture(self.path)
        if not cap.isOpened():
            raise IOError(f"cannot open video {self.path}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.open_window()
        self.wait_until(start_at)
        t0, shown, paused = time.time(), 0, False
        while True:
            if not paused:
                ok, frame = cap.read()
                if not ok:
                    if not loop:
                        break
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    t0, shown = time.time(), 0
                    continue
                self.show_frame(self.blend_frame(frame))
                shown += 1
            key = self.wait_key(max(1, int((t0 + shown / fps - time.time()) * 1000)))
            if key == 27:
                break
            if key == 32:
                paused = not paused
        cap.release()
        self.close_window()
        return shown
