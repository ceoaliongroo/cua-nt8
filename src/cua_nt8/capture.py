from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from PIL import ImageDraw, ImageGrab

from cua_nt8.models import ChartRegion, Rect, RunPaths


def make_run_paths(run_root: Path) -> RunPaths:
    run_id = datetime.now().strftime("%Y%m%dT%H%M%S%f")
    run_dir = run_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    return RunPaths(
        run_id=run_id,
        run_dir=run_dir,
        full_window_path=run_dir / "window-full.png",
        overlay_path=run_dir / "window-overlay.png",
        workspace_map_path=run_dir / "workspace-map.json",
    )


def grab_rect(rect: Rect):
    return ImageGrab.grab(bbox=rect.as_bbox(), all_screens=True)


def save_workspace_artifacts(
    workspace_rect: Rect,
    market_rect: Rect | None,
    charts: list[ChartRegion],
    run_paths: RunPaths,
) -> None:
    image = grab_rect(workspace_rect)
    image.save(run_paths.full_window_path)

    overlay = image.copy()
    draw = ImageDraw.Draw(overlay)
    if market_rect is not None:
        _draw_relative(draw, workspace_rect, market_rect, "market_analyzer", "#ffb703")
    for chart in charts:
        _draw_relative(draw, workspace_rect, chart.rect, chart.chart_id, "#fb8500")
    overlay.save(run_paths.overlay_path)

    payload = {
        "workspace_rect": _rect_to_dict(workspace_rect),
        "market_analyzer_rect": _rect_to_dict(market_rect) if market_rect is not None else None,
        "charts": [
            {
                "hwnd": chart.hwnd,
                "chart_id": chart.chart_id,
                "label": chart.label,
                "color_hint": chart.color_hint,
                "source_title": chart.source_title,
                "rect": _rect_to_dict(chart.rect),
            }
            for chart in charts
        ],
    }
    run_paths.workspace_map_path.write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )


def save_chart_captures(
    charts: list[ChartRegion],
    output_root: Path,
    asset: str,
    trade_date: str,
    run_id: str,
    phase: str | None = None,
) -> list[dict[str, str]]:
    dated_dir = output_root / trade_date
    dated_dir.mkdir(parents=True, exist_ok=True)
    captures: list[dict[str, str]] = []

    for chart in charts:
        phase_suffix = f"_{phase}" if phase else ""
        filename = f"{_sanitize(asset)}_{trade_date}_{chart.chart_id}{phase_suffix}_{run_id}.png"
        path = dated_dir / filename
        grab_rect(chart.rect).save(path)
        captures.append(
            {
                "hwnd": chart.hwnd,
                "chart_id": chart.chart_id,
                "label": chart.label,
                "path": str(path),
                "source_title": chart.source_title,
                "phase": phase or "",
            }
        )
    return captures


def infer_asset_name(window_title: str, asset_override: str | None = None) -> str:
    if asset_override:
        return asset_override.strip()
    match = re.search(r"\b([A-Z]{1,4}(?:\s+\d{2}-\d{2})?)\b", window_title)
    if match:
        return match.group(1).replace(" ", "")
    fallback = re.sub(r"[^A-Za-z0-9]+", "_", window_title).strip("_")
    return fallback[:40] or "UNKNOWN"


def today_string() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _draw_relative(draw: ImageDraw.ImageDraw, base_rect: Rect, target_rect: Rect, label: str, color: str) -> None:
    left = target_rect.left - base_rect.left
    top = target_rect.top - base_rect.top
    right = target_rect.right - base_rect.left
    bottom = target_rect.bottom - base_rect.top
    draw.rectangle((left, top, right, bottom), outline=color, width=4)
    draw.text((left + 8, top + 8), label, fill=color)


def _rect_to_dict(rect: Rect) -> dict[str, int]:
    return {
        "left": rect.left,
        "top": rect.top,
        "right": rect.right,
        "bottom": rect.bottom,
        "width": rect.width,
        "height": rect.height,
    }


def _sanitize(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", value.strip()) or "UNKNOWN"
