from __future__ import annotations

import ctypes
from ctypes import wintypes
import time

from cua_nt8.models import Rect, WindowInfo


user32 = ctypes.windll.user32

EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

SW_RESTORE = 9


def _get_window_text(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, len(buffer))
    return buffer.value.strip()


def _get_window_rect(hwnd: int) -> Rect | None:
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return Rect(rect.left, rect.top, rect.right, rect.bottom)


def list_visible_windows() -> list[WindowInfo]:
    windows: list[WindowInfo] = []

    @EnumWindowsProc
    def enum_handler(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        title = _get_window_text(hwnd)
        if not title:
            return True
        rect = _get_window_rect(hwnd)
        if rect is None or rect.width <= 0 or rect.height <= 0:
            return True
        windows.append(WindowInfo(hwnd=hwnd, title=title, rect=rect))
        return True

    user32.EnumWindows(enum_handler, 0)
    return windows


def find_nt8_window(title_patterns: list[str], min_width: int = 1200, min_height: int = 700) -> WindowInfo:
    lowered_patterns = [pattern.lower() for pattern in title_patterns]
    candidates = []
    for window in list_visible_windows():
        if window.rect.width < min_width or window.rect.height < min_height:
            continue
        lowered = window.title.lower()
        score = sum(pattern in lowered for pattern in lowered_patterns)
        if "chart" in lowered:
            score += 3
        if "ninjatrader" in lowered:
            score += 2
        if "control center" in lowered:
            score -= 2
        if score:
            candidates.append((score, window.rect.width * window.rect.height, window))
    if not candidates:
        joined = ", ".join(title_patterns)
        raise RuntimeError(
            f"No visible NinjaTrader chart window matched title patterns: {joined}. "
            "Try `python -m cua_nt8 list-windows` and pass --title-pattern."
        )
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return candidates[0][2]


def focus_window(hwnd: int, settle_delay_ms: int = 600) -> None:
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)
    time.sleep(settle_delay_ms / 1000)


def filter_windows_by_patterns(
    windows: list[WindowInfo],
    *,
    patterns: list[str],
    min_width: int = 0,
    min_height: int = 0,
) -> list[WindowInfo]:
    lowered_patterns = [pattern.lower() for pattern in patterns]
    matches: list[WindowInfo] = []
    for window in windows:
        if window.rect.width < min_width or window.rect.height < min_height:
            continue
        lowered = window.title.lower()
        if any(pattern in lowered for pattern in lowered_patterns):
            matches.append(window)
    return matches
