from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np


FORWARD = 'FORWARD'
BACKWARD = 'BACKWARD'
STOP = 'STOP'

_GREEN = (80, 200, 80)
_RED = (70, 70, 230)
_YELLOW = (0, 220, 255)
_WHITE = (255, 255, 255)
_BLACK = (0, 0, 0)
_GREY = (160, 160, 160)


def speed_from_click(y: float, height: int, linear_speed: float,
                     dead_zone: float = 0.05,
                     proportional: bool = False) -> Tuple[float, str]:
    if height <= 0:
        return 0.0, STOP

    half = height / 2.0
    offset = half - float(y)           
    dead_px = max(0.0, dead_zone) * half

    if abs(offset) <= dead_px:
        return 0.0, STOP

    speed = abs(linear_speed)
    if proportional:
        span = max(half - dead_px, 1e-6)
        speed *= min(1.0, (abs(offset) - dead_px) / span)

    if offset > 0:
        return speed, FORWARD
    return -speed, BACKWARD


def image_to_bgr(encoding: str, height: int, width: int, step: int,
                 data) -> Optional[np.ndarray]:
    encoding = (encoding or '').lower()
    channels_by_encoding = {
        'rgb8': 3, 'bgr8': 3, 'rgba8': 4, 'bgra8': 4, 'mono8': 1, '8uc1': 1,
        '8uc3': 3, 'mono16': 1, '16uc1': 1,
        'yuv422': 2, 'uyvy': 2, 'yuv422_yuy2': 2, 'yuyv': 2,
    }
    channels = channels_by_encoding.get(encoding)
    if channels is None or height <= 0 or width <= 0:
        return None

    bytes_per_channel = 2 if encoding in ('mono16', '16uc1') else 1
    row_bytes = width * channels * bytes_per_channel
    step = step or row_bytes

    buf = np.frombuffer(data, dtype=np.uint8)
    if step < row_bytes or buf.size < step * height:
        return None
    rows = buf[:step * height].reshape(height, step)[:, :row_bytes]

    if bytes_per_channel == 2:
        img16 = np.ascontiguousarray(rows).view(np.uint16).reshape(height, width)
        img8 = cv2.convertScaleAbs(img16, alpha=255.0 / max(int(img16.max()), 1))
        return cv2.cvtColor(img8, cv2.COLOR_GRAY2BGR)

    img = np.ascontiguousarray(rows).reshape(height, width, channels)
    if encoding == 'rgb8':
        return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    if encoding in ('bgr8', '8uc3'):
        return img
    if encoding == 'rgba8':
        return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
    if encoding == 'bgra8':
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    if encoding in ('mono8', '8uc1'):
        return cv2.cvtColor(img.reshape(height, width), cv2.COLOR_GRAY2BGR)
    if encoding in ('yuv422', 'uyvy'):
        return cv2.cvtColor(img, cv2.COLOR_YUV2BGR_UYVY)
    return cv2.cvtColor(img, cv2.COLOR_YUV2BGR_YUY2)


def blank_frame(width: int, height: int, message: str) -> np.ndarray:
    frame = np.full((height, width, 3), 40, dtype=np.uint8)
    _put_text(frame, message, (12, 70), 0.55, _GREY)
    return frame


@dataclass
class OverlayState:
    linear_x: float = 0.0
    direction: str = STOP
    dead_zone: float = 0.05
    last_click: Optional[Tuple[int, int]] = None
    time_left: Optional[float] = None
    image_status: str = ''


def draw_overlay(frame: np.ndarray, state: OverlayState) -> np.ndarray:
    out = frame.copy()
    h, w = out.shape[:2]
    half = h // 2
    dead_px = int(round(max(0.0, state.dead_zone) * h / 2.0))

    tint = out.copy()
    cv2.rectangle(tint, (0, 0), (w, half - dead_px), _GREEN, -1)
    cv2.rectangle(tint, (0, half + dead_px), (w, h), _RED, -1)
    cv2.addWeighted(tint, 0.15, out, 0.85, 0, dst=out)

    cv2.line(out, (0, half), (w, half), _YELLOW, 2, cv2.LINE_AA)
    if dead_px > 0:
        cv2.line(out, (0, half - dead_px), (w, half - dead_px), _YELLOW, 1, cv2.LINE_AA)
        cv2.line(out, (0, half + dead_px), (w, half + dead_px), _YELLOW, 1, cv2.LINE_AA)

    _put_centered(out, 'FORWARD', half // 2, _GREEN)
    _put_centered(out, 'BACKWARD', half + half // 2, _RED)

    if state.last_click is not None:
        cx, cy = state.last_click
        color = {FORWARD: _GREEN, BACKWARD: _RED}.get(state.direction, _YELLOW)
        if state.direction != STOP:
            cv2.arrowedLine(out, (cx, half), (cx, cy), color, 2, cv2.LINE_AA,
                            tipLength=0.15)
        cv2.circle(out, (cx, cy), 9, _BLACK, 3, cv2.LINE_AA)
        cv2.circle(out, (cx, cy), 9, color, 2, cv2.LINE_AA)

    status = f'cmd_vel: linear.x = {state.linear_x:+.2f} m/s  [{state.direction}]'
    if state.time_left is not None:
        status += f'  ({state.time_left:.1f} s)'
    cv2.rectangle(out, (0, 0), (w, 26), _BLACK, -1)
    _put_text(out, status, (8, 18), 0.5, _WHITE, background=False)
    if state.image_status:
        _put_text(out, state.image_status, (8, 46), 0.45, _YELLOW)

    help_text = 'LMB: drive   RMB / SPACE: stop   Q / ESC: quit'
    cv2.rectangle(out, (0, h - 24), (w, h), _BLACK, -1)
    _put_text(out, help_text, (8, h - 8), 0.45, _WHITE, background=False)
    return out


def _put_text(img, text, org, scale, color, background=True):
    if background:
        (tw, th), base = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
        x, y = org
        cv2.rectangle(img, (x - 4, y - th - 4), (x + tw + 4, y + base + 2), _BLACK, -1)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)


def _put_centered(img, text, y, color):
    scale = 0.9
    (tw, th), base = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
    org = ((img.shape[1] - tw) // 2, y + th // 2)
    box = img[max(org[1] - th - 8, 0):org[1] + base + 6, max(org[0] - 10, 0):org[0] + tw + 10]
    box[:] = (box * 0.45).astype(img.dtype)      # darken the area behind the label
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 2, cv2.LINE_AA)
