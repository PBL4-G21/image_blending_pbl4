#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
import cv2
import numpy as np

from pbl4_g2.projector_output import ProjectorOutput
# ˄


class PatternOutput(ProjectorOutput):
    # ˅
    
    # ˄

    def __init__(self, side, width, height, offset_x):

        self.width = 0

        self.height = 0

        # ˅
        super().__init__(side, offset_x, 0)
        self.width = int(width)
        self.height = int(height)
        # ˄

    def make(self):
        # ˅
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
        # ˄

    def run(self):
        # ˅
        self.open_window()
        self.show_frame(self.make())
        key = self.wait_key(0)
        self.close_window()
        return key
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
