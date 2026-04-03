from __future__ import annotations

import time
from pathlib import Path

from PIL import ImageGrab
from pywinauto import Desktop
from pywinauto.keyboard import send_keys

from cua_nt8.layout import resolve_workspace_regions
from cua_nt8.models import ChartRegion, Rect
from cua_nt8.windows import list_visible_windows


def select_asset(asset: str, config: dict, timeout_seconds: float = 6.0) -> list[ChartRegion]:
    for chart_id in ["annual", "quarterly", "monthly", "weekly"]:
        regions = _resolve_workspace(config, [])
        chart = next(chart for chart in regions["charts"] if chart.chart_id == chart_id)
        chart_window = Desktop(backend="win32").window(title=chart.source_title)
        chart_window.set_focus()
        time.sleep(0.25)
        send_keys(asset.upper(), pause=0.04)
        send_keys("{ENTER}", pause=0.03)
        time.sleep(0.5)

    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            regions = _resolve_workspace(config, [f"Chart - {asset.upper()}"])
            chart_titles = [chart.source_title for chart in regions["charts"]]
            if sum(asset.upper() in title for title in chart_titles) >= 4:
                return regions["charts"]
        except RuntimeError:
            pass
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


def union_rect(rects: list[Rect]) -> Rect:
    return Rect(
        left=min(rect.left for rect in rects),
        top=min(rect.top for rect in rects),
        right=max(rect.right for rect in rects),
        bottom=max(rect.bottom for rect in rects),
    )


def _resolve_workspace(config: dict, title_pattern_overrides: list[str]):
    windows = list_visible_windows()
    return resolve_workspace_regions(windows, config, title_pattern_overrides)


def _weekly_window(asset: str):
    title = f"Chart - {asset.upper()} WEEK"
    return Desktop(backend="win32").window(title=title)
