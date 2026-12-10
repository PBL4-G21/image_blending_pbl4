## @file configurator.py
#  @brief Configurator: one place that reads and writes config.json.

import json

from .projector import Projector


## @brief Loads the settings, builds the Projector objects, saves tuning results.
#
#  Every other part of the program asks the Configurator for settings,
#  so the file format lives in one class only.
class Configurator:

    ## @brief Create a configurator and load the file.
    #  @param path Path of config.json.
    def __init__(self, path="config.json"):
        ## @brief Path of the JSON settings file.
        self.path = path
        ## @brief Settings as loaded from the file.
        self.data = {}
        self.load()

    ## @brief (Re)load the settings from disk.
    #  @return Dict with all settings.
    def load(self):
        with open(self.path, encoding="utf-8") as f:
            self.data = json.load(f)
        return self.data

    ## @brief Build one Projector object per entry in "projectors".
    #  @return List of Projector, left first.
    def projectors(self):
        return [Projector(p["name"], p["position_m"], p["resolution"], p["throw_ratio"])
                for p in self.data["projectors"]]

    ## @brief Projector resolution (both projectors are the same model).
    #  @return (width, height) in pixels.
    def resolution(self):
        w, h = self.data["projectors"][0]["resolution"]
        return int(w), int(h)

    ## @brief Measured overlap in pixels.
    #  @return Overlap in pixels, or 0 if not measured yet.
    def overlap_px(self):
        return int(self.data.get("overlap_px", 0))

    ## @brief Projector gamma.
    #  @return Gamma (default 2.2).
    def gamma(self):
        return float(self.data.get("gamma", 2.2))

    ## @brief Save measured overlap and gamma, keeping every other setting.
    #  @param overlap_px Overlapping pixel columns.
    #  @param gamma      Projector gamma.
    #  @return The updated settings dict.
    def save_tuning(self, overlap_px, gamma):
        self.data["overlap_px"] = int(overlap_px)
        self.data["gamma"] = round(float(gamma), 2)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)
        return self.data
