## @file test_blending.py
#  @brief Unit tests for the geometry and the blending masks (run: python -m pytest).

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from blending import Projector, MaskGenerator, ScreenSimulator, intersect_ray_plane  # noqa: E402


def make_pair():
    left = Projector("left", (-0.55, 0.0, -2.0), (320, 180), 1.5)
    right = Projector("right", (0.55, 0.0, -2.0), (320, 180), 1.5)
    return [left, right]


def test_ray_plane_intersection():
    hit = intersect_ray_plane(np.array([0.0, 0.0, -2.0]), np.array([1.0, 0.0, 1.0]),
                              (0, 0, 0), (0, 0, 1))
    assert np.allclose(hit, [2.0, 0.0, 0.0])


def test_forward_then_inverse_returns_pixel_centres():
    proj = make_pair()[0]
    u, v = proj.screen_to_pixel(proj.screen_points())
    assert np.allclose(u, np.arange(proj.width) + 0.5)
    assert np.allclose(v[:, 0], np.arange(proj.height) + 0.5)


def test_smooth_masks_sum_to_one_on_screen():
    projs = make_pair()
    masks = MaskGenerator(projs, gamma=1.0).generate(MaskGenerator.TYPE_SMOOTH)
    outputs = {n: (m * 255).astype(np.uint8)[..., None].repeat(3, axis=2) for n, m in masks.items()}
    screen = ScreenSimulator(projs, gamma=1.0, pixels_per_m=200).render(outputs)
    lit = screen[10:-10, 10:-10, 0]
    assert abs(int(lit.max()) - int(lit.min())) <= 3   # uniform brightness


def test_step_masks_are_half_in_overlap():
    projs = make_pair()
    masks = MaskGenerator(projs).generate(MaskGenerator.TYPE_STEP)
    assert np.isclose(masks["left"][:, 0].mean(), 1.0)
    assert np.isclose(masks["left"][:, -1].mean(), 0.5)


def test_measured_overlap_masks_sum_to_one():
    m = MaskGenerator.from_overlap_pixels(100, 10, 20)
    overlap_sum = m["left"][:, 80:] + m["right"][:, :20]
    assert np.allclose(overlap_sum, 1.0)


# ---- v1.2: Configurator, ProjectorOutput family, measured mode ---------

import json  # noqa: E402
import pytest  # noqa: E402
import main  # noqa: E402
from blending import (Configurator, ImageSplitter, ProjectorOutput, ImageOutput,  # noqa: E402
                      PatternOutput, TunerOutput, VideoOutput, apply_mask)


def test_all_outputs_share_one_parent():
    for child in (ImageOutput, PatternOutput, TunerOutput, VideoOutput):
        assert issubclass(child, ProjectorOutput)
    with pytest.raises(NotImplementedError):
        ProjectorOutput("left").run()
    with pytest.raises(ValueError):
        ProjectorOutput("middle")


def test_pattern_marks_inner_edge():
    left = PatternOutput("left", 400, 200).make()
    right = PatternOutput("right", 400, 200).make()
    assert left.shape == (200, 400, 3)
    assert left[100, 399].any() and right[100, 0].any()


def test_configurator_reads_and_saves(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"gamma": 1.0, "projectors": [
        {"name": "left", "position_m": [-0.4, 0, -2], "resolution": [1280, 800], "throw_ratio": 1.5},
        {"name": "right", "position_m": [0.4, 0, -2], "resolution": [1280, 800], "throw_ratio": 1.5}]}))
    cfg = Configurator(str(path))
    assert cfg.resolution() == (1280, 800) and cfg.overlap_px() == 0
    assert [p.name for p in cfg.projectors()] == ["left", "right"]
    cfg.save_tuning(373, 2.24)
    again = Configurator(str(path))
    assert again.overlap_px() == 373 and again.gamma() == 2.24
    assert len(again.data["projectors"]) == 2                  # other settings kept


def test_tuner_frame_fades_on_inner_side():
    part = np.full((10, 100, 3), 200, np.uint8)
    out = TunerOutput("left", part, 20, 1.0).frame()
    assert out[0, 0, 0] == 200 and out[0, -1, 0] < 10


def test_measured_simulation_is_uniform():
    w, h, ov = 120, 20, 30
    src = np.full((h, 2 * w - ov, 3), 180, np.uint8)
    parts = ImageSplitter.split_by_overlap(src, w, h, ov)
    masks = MaskGenerator.from_overlap_pixels(w, h, ov, 2.2)
    outs = {k: apply_mask(parts[k], masks[k]) for k in parts}
    screen = ScreenSimulator.render_measured(outs, ov, 2.2)
    assert screen.shape[1] == 2 * w - ov
    assert int(screen.max()) - int(screen.min()) <= 3


def test_video_frames_blend_like_images():
    w, h, ov = 120, 20, 30
    frame = np.full((40, 400, 3), 180, np.uint8)
    left = VideoOutput("left", "x.mp4", w, h, ov, 2.2).blend_frame(frame)
    right = VideoOutput("right", "x.mp4", w, h, ov, 2.2).blend_frame(frame)
    screen = ScreenSimulator.render_measured({"left": left, "right": right}, ov, 2.2)
    assert int(screen.max()) - int(screen.min()) <= 3


def test_app_prepare_end_to_end(tmp_path):
    code = main.main(["--out", str(tmp_path), "prepare", "--image", "images/source/panorama_lake.jpg"])
    assert code == 0
    for f in ("left/left_1_original.png", "left/left_2_blended.png",
              "right/right_1_original.png", "right/right_2_blended.png",
              "masks/left_mask.png", "preview/preview_2_blended.png"):
        assert (tmp_path / f).exists(), f


def test_ready_to_show_is_shipped():
    import cv2
    for side in ("left", "right"):
        for n in ("0_pattern", "1_original", "2_blended"):
            img = cv2.imread(f"ready_to_show/{side}/{side}_{n}.png")
            assert img is not None and img.shape == (800, 1280, 3)
