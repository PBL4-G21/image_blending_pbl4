#!/usr/bin/env python
# -*- coding: utf-8 -*-
# ˅
"""!
@file configurator.py
@brief Reads and writes config.json and builds the Projector objects.

The "measured" block holds the numbers measured in the room. The "projectors"
block is rebuilt from it every time the projectors are requested.
"""
import json

from pbl4_g2.projector import Projector
# ˄


class Configurator(object):
    # ˅
    """!
    @brief Settings manager: config.json in, Projector objects out.

    Loads config.json, turns the measured room values into projector parameters,
    and saves the values chosen in the tuner.
    """
    # ˄

    def __init__(self, path):

        self.path = "config.json"

        self.data = {}

        # ˅
        ## @fn __init__(self, path)
        #  @brief Open the settings file and load it.
        #
        #  @param[in] path Path of the JSON settings file.
        #  @exception FileNotFoundError If the file does not exist.

        ## @var path
        #  Path of the JSON settings file.
        self.path = path
        ## @var data
        #  Settings read from the file (dict).
        self.data = {}
        self.load()
        # ˄

    def load(self):
        # ˅
        """!
        @brief Read the settings file again.

        @return The loaded settings (dict).
        """
        with open(self.path, encoding="utf-8") as f:
            self.data = json.load(f)
        return self.data
        # ˄

    def update_json(self):
        # ˅
        """!
        @brief Write the current settings back to the settings file.

        @attention Overwrites the whole file.
        """
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        # ˄

    def update_projectors(self):
        # ˅
        """!
        @brief Rebuild the "projectors" block from the "measured" block and save it.

        The two lenses are placed symmetrically at x = -sep/2 and x = +sep/2 (y = 0,
        z = -d). Throw ratio = distance_to_screen_m / projected_image_width_m.

        @exception KeyError   If a value is missing in the "measured" block.
        @exception ValueError If a value is not a number, or the resolution is not written as
                              "width x height" with spaces, e.g. "1280 x 800".
        @attention Overwrites the "projectors" block in config.json. The file must already
                   contain two entries in "projectors".
        """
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
        """!
        @brief Build one Projector per entry in the settings.

        Calls update_projectors() first, so the result always follows the measured values.

        @return List of Projector (left, right).
        @attention Rewrites config.json as a side effect.
        """
        self.update_projectors()
        return [Projector(p["name"], p["position_m"], p["resolution"], p["throw_ratio"])
                for p in self.data["projectors"]]
        # ˄

    def resolution(self):
        # ˅
        """!
        @brief Projector resolution, taken from the first projector.

        @return (width, height) [px].
        """
        w, h = self.data["projectors"][0]["resolution"]
        return int(w), int(h)
        # ˄

    def overlap_px(self):
        # ˅
        """!
        @brief Measured overlap of the two pictures.

        @return Overlap [px]; 0 if not set (geometry mode is then used).
        """
        return int(self.data.get("overlap_px", 0))
        # ˄

    def gamma(self):
        # ˅
        """!
        @brief Projector display gamma used for the masks.

        @return Gamma; 2.2 if not set.
        """
        return float(self.data.get("gamma", 2.2))
        # ˄

    def save_tuning(self, overlap_px, gamma):
        # ˅
        """!
        @brief Store the values chosen in the tuner and save the file.

        @param[in] overlap_px Overlap [px].
        @param[in] gamma      Projector display gamma (rounded to 2 decimals).
        @return The updated settings (dict).
        """
        self.data["overlap_px"] = int(overlap_px)
        self.data["gamma"] = round(float(gamma), 2)
        self.update_json()
        return self.data
        # ˄

    # ˅
    
    # ˄


# ˅

# ˄
