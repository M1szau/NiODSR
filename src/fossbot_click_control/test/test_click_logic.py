"""Unit tests of the ROS-independent part of the click interface."""

from fossbot_click_control.click_logic import (
    BACKWARD, draw_overlay, FORWARD, image_to_bgr, OverlayState, speed_from_click, STOP)
import numpy as np
import pytest


H = 480


def test_click_above_center_drives_forward():
    speed, direction = speed_from_click(10, H, 0.2)
    assert direction == FORWARD
    assert speed == pytest.approx(0.2)


def test_click_below_center_drives_backward():
    speed, direction = speed_from_click(470, H, 0.2)
    assert direction == BACKWARD
    assert speed == pytest.approx(-0.2)


def test_click_on_center_line_stops():
    assert speed_from_click(H / 2, H, 0.2) == (0.0, STOP)
    # 0.05 of half the height = 12 px
    assert speed_from_click(H / 2 - 11, H, 0.2)[1] == STOP
    assert speed_from_click(H / 2 + 13, H, 0.2)[1] == BACKWARD


def test_without_dead_zone_only_exact_center_stops():
    assert speed_from_click(239, H, 0.2, dead_zone=0.0)[1] == FORWARD
    assert speed_from_click(241, H, 0.2, dead_zone=0.0)[1] == BACKWARD


def test_proportional_speed():
    full, _ = speed_from_click(0, H, 0.3, dead_zone=0.0, proportional=True)
    half, _ = speed_from_click(H * 3 / 4, H, 0.3, dead_zone=0.0, proportional=True)
    assert full == pytest.approx(0.3)
    assert half == pytest.approx(-0.15)


def test_negative_speed_parameter_is_treated_as_magnitude():
    assert speed_from_click(0, H, -0.2) == (pytest.approx(0.2), FORWARD)


def test_rgb8_conversion_swaps_channels():
    rgb = np.zeros((2, 3, 3), dtype=np.uint8)
    rgb[..., 0] = 255                     # pure red in RGB
    bgr = image_to_bgr('rgb8', 2, 3, 9, rgb.tobytes())
    assert bgr.shape == (2, 3, 3)
    assert (bgr[..., 2] == 255).all() and (bgr[..., 0] == 0).all()


def test_row_padding_is_respected():
    data = bytes([7] * 4 + [0] * 4) * 2   # 4 mono pixels + 4 bytes padding per row
    img = image_to_bgr('mono8', 2, 4, 8, data)
    assert img.shape == (2, 4, 3)
    assert (img == 7).all()


def test_broken_or_unknown_images_are_rejected():
    assert image_to_bgr('rgb8', 10, 10, 30, b'\x00' * 10) is None
    assert image_to_bgr('weird', 1, 1, 3, b'\x00' * 3) is None


def test_overlay_keeps_size_and_does_not_modify_input():
    frame = np.zeros((H, 640, 3), dtype=np.uint8)
    out = draw_overlay(frame, OverlayState(linear_x=0.2, direction=FORWARD,
                                           last_click=(320, 50), time_left=1.5))
    assert out.shape == frame.shape
    assert not frame.any()
    assert out.any()
