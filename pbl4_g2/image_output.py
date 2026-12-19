#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
from pbl4_g2.projector_output import ProjectorOutput


# ˄


class ImageOutput(ProjectorOutput):
    # ˅
    
    # ˄

    def __init__(self, side, image, offset_x):

        self.image = None

        # ˅
        super().__init__(side, offset_x, 0)
        self.image = image
        # ˄

    def run(self):
        # ˅
        self.open_window()
        self.show_frame(self.image)
        key = self.wait_key(0)
        self.close_window()
        return key
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
