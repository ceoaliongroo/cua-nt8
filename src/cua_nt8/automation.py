from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np
from PIL import ImageGrab
from pywinauto import Desktop
from pywinauto.keyboard import send_keys
from rapidocr_onnxruntime import RapidOCR
import win32api
import win32con

from cua_nt8.layout import resolve_workspace_regions
from cua_nt8.models import ChartRegion, Rect
from cua_nt8.windows import focus_window, list_visible_windows


def select_asset(asset: str, config: dict, timeout_seconds: float = 8.0) -> list[ChartRegion]:
    spec = parse_asset_spec(asset)
    current = _safe_workspace_for_root(config, spec["root"])
    if current is not None:
        return current

    click_market_analyzer_row(spec)
    time.sleep(1.0)
    repair_workspace_asset(spec["root"], config)

    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        regions = _safe_workspace_for_root(config, spec["root"])
        if regions is not None:
            return regions
        time.sleep(0.25)

    raise RuntimeError(f"Asset selection did not propagate to the four chart windows for {asset}.")


def reset_weekly_to_latest(asset: str) -> None:
    weekly = _weekly_window(asset)
    weekly.set_focus()
    time.sleep(0.3)
    send_keys("{END}", pause=0.03)
    time.sleep(0.8)


def move_weekly_back(asset: str, bars_back: int) -> None:
    weekly = _weekly_window(asset)
    weekly.set_focus()
    time.sleep(0.3)
    send_keys(f"{{LEFT {bars_back}}}", pause=0.01)
    time.sleep(0.8)


def capture_workspace(charts: list[ChartRegion], output_path: Path) -> str:
    rect = union_rect([chart.rect for chart in charts])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ImageGrab.grab(bbox=rect.as_bbox(), all_screens=True).save(output_path)
    return str(output_path)


def wait_until_charts_ready(charts: list[ChartRegion], timeout_seconds: float = 60.0) -> None:
    rect = union_rect([chart.rect for chart in charts])
    engine = RapidOCR()
    deadline = time.time() + timeout_seconds
    clear_streak = 0

    while time.time() < deadline:
        screenshot = ImageGrab.grab(bbox=rect.as_bbox(), all_screens=True)
        result, _ = engine(np.array(screenshot))
        texts = [re.sub(r"[^A-Z]", "", str(item[1]).upper()) for item in (result or [])]
        loading_tokens = [text for text in texts if text in {"LOADING", "LOADING"} or text.startswith("LOADING")]
        if loading_tokens:
            clear_streak = 0
        else:
            clear_streak += 1
            if clear_streak >= 2:
                return
        time.sleep(0.6)

    raise RuntimeError("Charts did not finish loading before capture.")


def union_rect(rects: list[Rect]) -> Rect:
    return Rect(
        left=min(rect.left for rect in rects),
        top=min(rect.top for rect in rects),
        right=max(rect.right for rect in rects),
        bottom=max(rect.bottom for rect in rects),
    )


def parse_asset_spec(asset: str) -> dict[str, str | None]:
    normalized = re.sub(r"[^A-Z0-9]", "", asset.upper())
    match = re.match(r"^([A-Z]{1,3})(.*)$", normalized)
    if not match:
        raise RuntimeError(f"Could not parse asset spec: {asset}")
    root = match.group(1)
    suffix = match.group(2) or None
    return {"raw": normalized, "root": root, "suffix": suffix}


def click_market_analyzer_row(spec: dict[str, str | None]) -> None:
    market_window = Desktop(backend="win32").window(handle=69456)
    focus_window(69456, 800)
    time.sleep(0.3)
    rect = market_window.rectangle()
    screenshot = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
    result, _ = RapidOCR()(np.array(screenshot))
    if not result:
        raise RuntimeError("OCR could not read the Market Analyzer rows.")

    match = find_market_row(result, rect.left, rect.top, spec)
    if match is None:
        raise RuntimeError(f"Could not find a visible Market Analyzer row for {spec['raw']}.")

    click_x, click_y, _matched_text = match
    _left_click(click_x, click_y)


def find_market_row(result, offset_x: int, offset_y: int, spec: dict[str, str | None]) -> tuple[int, int, str] | None:
    best: tuple[int, int, str] | None = None
    best_score = -1
    suffix_aliases = contract_suffix_aliases(str(spec["suffix"])) if spec["suffix"] else []

    for box, text, score in result:
        norm = re.sub(r"[^A-Z0-9]", "", str(text).upper())
        if not norm.startswith(spec["root"]):
            continue
        if not _looks_like_contract_row(norm):
            continue

        row_score = int(float(score) * 1000)
        if suffix_aliases and any(alias in norm for alias in suffix_aliases):
            row_score += 10000

        ys = [point[1] for point in box]
        xs = [point[0] for point in box]
        center_x = offset_x + int(sum(xs) / len(xs))
        center_y = offset_y + int(sum(ys) / len(ys))
        if not suffix_aliases:
            row_score = max(row_score, 100000 - center_y)
        if row_score > best_score:
            best_score = row_score
            best = (center_x, center_y, norm)
    return best


def contract_suffix_aliases(suffix: str) -> list[str]:
    suffix = re.sub(r"[^A-Z0-9]", "", suffix.upper())
    if not suffix:
        return []

    month_map = {
        "F": "JAN",
        "G": "FEB",
        "H": "MAR",
        "J": "APR",
        "K": "MAY",
        "M": "JUN",
        "N": "JUL",
        "Q": "AUG",
        "U": "SEP",
        "V": "OCT",
        "X": "NOV",
        "Z": "DEC",
    }
    aliases = {suffix}
    if len(suffix) == 3 and suffix[0] in month_map and suffix[1:].isdigit():
        aliases.add(month_map[suffix[0]] + suffix[1:])
    for code, month in month_map.items():
        if suffix.startswith(month) and suffix[len(month):].isdigit():
            aliases.add(code + suffix[len(month):])
    return sorted(aliases)


def repair_workspace_asset(asset_root: str, config: dict) -> None:
    regions = _resolve_workspace(config, [])
    for chart in regions["charts"]:
        if asset_root in chart.source_title:
            continue
        chart_window = Desktop(backend="win32").window(handle=chart.hwnd)
        chart_window.set_focus()
        time.sleep(0.25)
        send_keys(asset_root.upper(), pause=0.04)
        send_keys("{ENTER}", pause=0.03)
        time.sleep(0.8)


def _resolve_workspace(config: dict, title_pattern_overrides: list[str]):
    windows = list_visible_windows()
    return resolve_workspace_regions(windows, config, title_pattern_overrides)


def _safe_workspace_for_root(config: dict, asset_root: str) -> list[ChartRegion] | None:
    try:
        regions = _resolve_workspace(config, [f"Chart - {asset_root}"])
    except RuntimeError:
        return None
    chart_titles = [chart.source_title for chart in regions["charts"]]
    if sum(asset_root in title for title in chart_titles) >= 4:
        return regions["charts"]
    return None


def _weekly_window(asset: str):
    title = f"Chart - {parse_asset_spec(asset)['root']} WEEK"
    return Desktop(backend="win32").window(title=title)


def _looks_like_contract_row(norm_text: str) -> bool:
    return bool(re.match(r"^[A-Z]{1,3}(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC|[FGHJKMNQUVXZ])\d{2}$", norm_text))


def _left_click(x: int, y: int) -> None:
    win32api.SetCursorPos((x, y))
    time.sleep(0.05)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.03)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
