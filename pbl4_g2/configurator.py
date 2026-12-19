#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
import json

from pbl4_g2.projector import Projector
# ˄


class Configurator(object):
    # ˅
    
    # ˄

    def __init__(self, path):

        self.path = "config.json"

        self.data = {}

        # ˅
        self.path = path
        self.data = {}
        self.load()
        # ˄

    def load(self):
        # ˅
        with open(self.path, encoding="utf-8") as f:
            self.data = json.load(f)
        return self.data
        # ˄

    def update_json(self):
        # ˅
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        # ˄

    def update_projectors(self):
        # ˅
        m = self.data["measured"]
        d = float(m["distance_to_screen_m"])
        sep = float(m["distance_between_lenses_m"])
        width = float(m["projected_image_width_m"])
        res = [int(x) for x in m["resolution"].split(" x ")]
        throw = d / width
        self.data["projectors"][0] = {"name": "left",  "position_m": [-sep / 2, 0.0, -d], "resolution": res, "throw_ratio": throw}
        self.data["projectors"][1] = {"name": "right",  "position_m": [sep / 2, 0.0, -d], "resolution": res, "throw_ratio": throw}
        self.update_json()
        # ˄

    def projectors(self):
        # ˅
        self.update_projectors()
        return [Projector(p["name"], p["position_m"], p["resolution"], p["throw_ratio"])
                for p in self.data["projectors"]]
        # ˄

    def resolution(self):
        # ˅
        w, h = self.data["projectors"][0]["resolution"]
        return int(w), int(h)
        # ˄

    def overlap_px(self):
        # ˅
        return int(self.data.get("overlap_px", 0))
        # ˄

    def gamma(self):
        # ˅
        return float(self.data.get("gamma", 2.2))
        # ˄

    def save_tuning(self, overlap_px, gamma):
        # ˅
        self.data["overlap_px"] = int(overlap_px)
        self.data["gamma"] = round(float(gamma), 2)
        self.update_json()
        return self.data
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
