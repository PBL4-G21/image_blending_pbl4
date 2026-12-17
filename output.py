import cv2
import numpy as np

from mask_generator import MaskGenerator

class ProjectorOutput:
    def __init__(self, side, offset_x=0, offset_y=0):
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        self.side = side
        self.offset_x = int(offset_x)
        self.offset_y = int(offset_y)
        self.window_name = f"{type(self).__name__}-{side}"

    def open_window(self):
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.moveWindow(self.window_name, self.offset_x, self.offset_y)
        cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN,
                              cv2.WINDOW_FULLSCREEN)

    def show_frame(self, image):
        cv2.imshow(self.window_name, image)

    def wait_key(self, ms=0):
        return cv2.waitKey(ms) & 0xFF

    def close_window(self):
        cv2.destroyWindow(self.window_name)

    def run(self):
        raise NotImplementedError("child classes implement run()")


class ImageOutput(ProjectorOutput):

    def __init__(self, side, image, offset_x=0):
        super().__init__(side, offset_x)
        self.image = image

    def run(self):
        self.open_window()
        self.show_frame(self.image)
        key = self.wait_key(0)
        self.close_window()
        return key

class PatternOutput(ProjectorOutput):

    __test__ = False

    def __init__(self, side, width, height, offset_x=0):
        super().__init__(side, offset_x)
        self.width = int(width)
        self.height = int(height)

    def make(self):
        img = np.zeros((self.height, self.width, 3), np.uint8)
        colour = (0, 0, 255) if self.side == "left" else (255, 128, 0)
        mid = self.height // 2
        for d in range(0, self.width, 10):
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

    def run(self):
        self.open_window()
        self.show_frame(self.make())
        key = self.wait_key(0)
        self.close_window()
        return key


class TunerOutput(ProjectorOutput):
    def __init__(self, side, part, overlap_px, gamma, offset_x=0):
        super().__init__(side, offset_x)
        self.part = part
        self.overlap_px = int(overlap_px)
        self.gamma = float(gamma)

    def frame(self):
        h, w = self.part.shape[:2]
        ov = min(max(self.overlap_px, 1), w - 1)
        mask = MaskGenerator.from_overlap_pixels(w, h, ov, self.gamma)[self.side]
        out = self.part.astype(np.float32) * mask[..., None]
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)

    def run(self):
        self.open_window()
        w = self.part.shape[1]
        steps = {ord("a"): (-1, 0.0),  ord("d"): (1, 0.0),
                 ord("A"): (-10, 0.0), ord("D"): (10, 0.0),
                 ord("g"): (0, -0.1),  ord("h"): (0, 0.1)}
        show_values = False
        result = None
        print("a/d overlap -1/+1, A/D -10/+10, g/h gamma -0.1/+0.1, "
              "t values on image, S save, Esc cancel")
        print(f"overlap px = {self.overlap_px}, gamma = {self.gamma:.1f}")

        while True:
            image = self.frame()
            if show_values:
                text = f"overlap {self.overlap_px}  gamma {self.gamma:.1f}"
                cv2.putText(image, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX,
                            1.0, (0, 255, 255), 2, cv2.LINE_AA)
            self.show_frame(image)

            key = self.wait_key(30)
            if key in steps:
                d_overlap, d_gamma = steps[key]
                self.overlap_px = min(max(self.overlap_px + d_overlap, 1), w - 1)
                self.gamma = round(min(max(self.gamma + d_gamma, 0.1), 4.0), 1)
                print(f"overlap px = {self.overlap_px}, gamma = {self.gamma:.1f}")
            elif key == ord("t"):
                show_values = not show_values
            elif key in (ord("s"), ord("S")):
                result = (self.overlap_px, self.gamma)
                break
            elif key == 27:
                break

        self.close_window()
        cv2.waitKey(1)                 # lets macOS actually close the window
        return result
