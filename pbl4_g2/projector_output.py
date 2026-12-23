#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
from abc import *

import cv2
import numpy as np
# ˄


class ProjectorOutput(object, metaclass=ABCMeta):
    # ˅
    
    # ˄

    def __init__(self, side, offset_x, offset_y):

        self.side = "left"

        self.offset_x = 0

        self.offset_y = 0

        self.window_name = ""

        # ˅
        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        self.side = side
        self.offset_x = int(offset_x)
        self.offset_y = int(offset_y)
        self.window_name = f"{type(self).__name__}-{side}"
        # ˄

    def open_window(self):
        # ˅
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.imshow(self.window_name, np.zeros((100, 100, 3), np.uint8))
        cv2.moveWindow(self.window_name, self.offset_x, self.offset_y)
        cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN,
                              cv2.WINDOW_FULLSCREEN)
        # ˄

    def show_frame(self, image):
        # ˅
        cv2.imshow(self.window_name, image)
        # ˄

    def wait_key(self, ms):
        # ˅
        return cv2.waitKey(ms) & 0xFF
        # ˄

    def close_window(self):
        # ˅
        cv2.destroyWindow(self.window_name)
        # ˄

    @abstractmethod
    def run(self):
        # ˅
        raise NotImplementedError("child classes implement run()")
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
