from __future__ import annotations

from __future__ import annotations

from itertools import combinations

from cua_nt8.models import ChartRegion, Rect, WindowInfo
from cua_nt8.windows import filter_windows_by_patterns


def resolve_workspace_regions(windows: list[WindowInfo], config: dict, title_pattern_overrides: list[str]) -> dict[str, object]:
    window_config = config["window"]
    chart_patterns = title_pattern_overrides or window_config["chart_title_patterns"]
    market_patterns = window_config["market_analyzer_title_patterns"]
    min_chart_width = window_config.get("min_chart_width", 700)
    min_chart_height = window_config.get("min_chart_height", 400)

    chart_candidates = filter_windows_by_patterns(
        windows,
        patterns=chart_patterns,
        min_width=min_chart_width,
        min_height=min_chart_height,
    )
    market_candidates = filter_windows_by_patterns(windows, patterns=market_patterns)

    if len(chart_candidates) < 4:
        raise RuntimeError(
            f"Only found {len(chart_candidates)} candidate chart windows. "
            "Open the 4-chart workspace or pass --title-pattern."
        )

    selected_windows = _choose_chart_quad(chart_candidates)
    market_window = _choose_market_window(market_candidates)
    workspace_rect = _union_rect([window.rect for window in selected_windows] + ([market_window.rect] if market_window else []))

    by_position = _assign_positions(selected_windows)
    position_specs = {
        spec["position"]: spec
        for spec in config["workspace"]["positions"]
    }
    charts = [
        ChartRegion(
            hwnd=window.hwnd,
            chart_id=position_specs[position]["id"],
            label=position_specs[position]["label"],
            color_hint=position_specs[position].get("color_hint", ""),
            rect=window.rect,
            source_title=window.title,
        )
        for position, window in by_position.items()
    ]

    return {
        "workspace_rect": workspace_rect,
        "market_analyzer": market_window.rect if market_window else None,
        "charts": charts,
    }


def _choose_chart_quad(chart_candidates: list[WindowInfo]) -> list[WindowInfo]:
    best_score = None
    best_combo = None
    for combo in combinations(chart_candidates, 4):
        score = _score_combo(list(combo))
        if best_score is None or score > best_score:
            best_score = score
            best_combo = list(combo)
    if not best_combo:
        raise RuntimeError("Could not select a consistent 4-chart workspace from visible windows.")
    return best_combo


def _score_combo(combo: list[WindowInfo]) -> float:
    asset_counts: dict[str, int] = {}
    for window in combo:
        asset = _extract_asset_token(window.title)
        asset_counts[asset] = asset_counts.get(asset, 0) + 1
    asset_bonus = max(asset_counts.values()) * 1000

    assigned = _assign_positions(combo)
    top_left = assigned["top_left"]
    top_right = assigned["top_right"]
    bottom_left = assigned["bottom_left"]
    bottom_right = assigned["bottom_right"]

    width_penalty = sum(abs(window.rect.width - combo[0].rect.width) for window in combo)
    height_penalty = sum(abs(window.rect.height - combo[0].rect.height) for window in combo)
    column_alignment_penalty = abs(top_left.rect.left - bottom_left.rect.left) + abs(top_right.rect.left - bottom_right.rect.left)
    row_alignment_penalty = abs(top_left.rect.top - top_right.rect.top) + abs(bottom_left.rect.top - bottom_right.rect.top)
    row_separation_bonus = abs(_center_y(bottom_left) - _center_y(top_left)) + abs(_center_y(bottom_right) - _center_y(top_right))
    column_separation_bonus = abs(_center_x(top_right) - _center_x(top_left)) + abs(_center_x(bottom_right) - _center_x(bottom_left))
    overlap_penalty = _overlap_penalty(combo)

    return (
        asset_bonus
        + row_separation_bonus
        + column_separation_bonus
        - width_penalty
        - height_penalty
        - column_alignment_penalty
        - row_alignment_penalty
        - overlap_penalty
    )


def _assign_positions(combo: list[WindowInfo]) -> dict[str, WindowInfo]:
    by_y = sorted(combo, key=lambda window: (_center_y(window), _center_x(window)))
    top_row = sorted(by_y[:2], key=_center_x)
    bottom_row = sorted(by_y[2:], key=_center_x)
    return {
        "top_left": top_row[0],
        "top_right": top_row[1],
        "bottom_left": bottom_row[0],
        "bottom_right": bottom_row[1],
    }


def _choose_market_window(candidates: list[WindowInfo]) -> WindowInfo | None:
    if not candidates:
        return None
    return max(candidates, key=lambda window: window.rect.width * window.rect.height)


def _union_rect(rects: list[Rect]) -> Rect:
    return Rect(
        left=min(rect.left for rect in rects),
        top=min(rect.top for rect in rects),
        right=max(rect.right for rect in rects),
        bottom=max(rect.bottom for rect in rects),
    )


def _extract_asset_token(title: str) -> str:
    if " - " not in title:
        return title.strip().lower()
    suffix = title.split(" - ", 1)[1].strip()
    return suffix.split(" ", 1)[0].lower()


def _center_x(window: WindowInfo) -> int:
    return window.rect.left + window.rect.width // 2


def _center_y(window: WindowInfo) -> int:
    return window.rect.top + window.rect.height // 2


def _overlap_penalty(combo: list[WindowInfo]) -> int:
    penalty = 0
    for index, window in enumerate(combo):
        for other in combo[index + 1 :]:
            overlap_width = max(0, min(window.rect.right, other.rect.right) - max(window.rect.left, other.rect.left))
            overlap_height = max(0, min(window.rect.bottom, other.rect.bottom) - max(window.rect.top, other.rect.top))
            penalty += overlap_width * overlap_height
    return penalty
