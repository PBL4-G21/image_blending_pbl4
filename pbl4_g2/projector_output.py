#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file projector_output.py
@brief Parent class of the full-screen windows that show pictures on a projector.
"""
from abc import *

import cv2
import numpy as np
# ˄


class ProjectorOutput(object, metaclass=ABCMeta):
    # ˅
    """!
    @brief Parent class: one full-screen OpenCV window on one projector.

    Abstract: each child class decides what is shown by implementing run().
    """
    # ˄

    def __init__(self, side, offset_x, offset_y):

        self.side = "left"

        self.offset_x = 0

        self.offset_y = 0

        self.window_name = ""

        # ˅
        ## @fn __init__(self, side, offset_x, offset_y)
        #  @brief Store the window settings; the window is opened later.
        #
        #  @param[in] side     "left" or "right".
        #  @param[in] offset_x X of the projector display on the desktop [px]: the width of the
        #                      main display if the projector is to its right, negative if it is
        #                      to its left.
        #  @param[in] offset_y Y of the projector display on the desktop [px].
        #  @exception ValueError If side is not "left" or "right".

        if side not in ("left", "right"):
            raise ValueError("side must be 'left' or 'right'")
        ## @var side
        #  "left" or "right".
        self.side = side
        ## @var offset_x
        #  X of the window on the desktop [px].
        self.offset_x = int(offset_x)
        ## @var offset_y
        #  Y of the window on the desktop [px].
        self.offset_y = int(offset_y)
        ## @var window_name
        #  Window title, e.g. "ImageOutput-left".
        self.window_name = f"{type(self).__name__}-{side}"
        # ˄

    def open_window(self):
        # ˅
        """!
        @brief Open the window on the projector and make it full-screen.

        A small black picture is shown first, then the window is moved to
        (offset_x, offset_y) and switched to full-screen.
        """
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.imshow(self.window_name, np.zeros((100, 100, 3), np.uint8))
        cv2.moveWindow(self.window_name, self.offset_x, self.offset_y)
        cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN,
                              cv2.WINDOW_FULLSCREEN)
        # ˄

    def show_frame(self, image):
        # ˅
        """!
        @brief Show one picture in the window.

        @param[in] image Picture (H x W x 3, uint8).
        """
        cv2.imshow(self.window_name, image)
        # ˄

    def wait_key(self, ms):
        # ˅
        """!
        @brief Wait for a key.

        @param[in] ms Time to wait [ms]; 0 waits until a key is pressed.
        @return Key code 0..255; 255 if no key was pressed.
        """
        return cv2.waitKey(ms) & 0xFF
        # ˄

    def close_window(self):
        # ˅
        """!
        @brief Close the window.
        """
        cv2.destroyWindow(self.window_name)
        # ˄

    @abstractmethod
    def run(self):
        # ˅
        """!
        @brief Show the output. Abstract: each child class implements this.

        @exception NotImplementedError If a child class calls this parent version.
        """
        raise NotImplementedError("child classes implement run()")
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
