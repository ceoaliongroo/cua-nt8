from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from cua_nt8.capture import infer_asset_name, make_run_paths, save_chart_captures, save_workspace_artifacts, today_string
from cua_nt8.config import DEFAULT_CAPTURES_DIR, DEFAULT_CONFIG_PATH, DEFAULT_DB_PATH, DEFAULT_RUNS_DIR, load_config
from cua_nt8.layout import resolve_workspace_regions
from cua_nt8.storage import commit, connect, ensure_schema, insert_capture, insert_detection, insert_run
from cua_nt8.windows import list_visible_windows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Minimal CUA runner for NinjaTrader NT8.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH, help="Path to workspace config JSON.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Path to SQLite database.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list-windows", help="List visible desktop windows to help target NT8.")

    detect = subparsers.add_parser("detect", help="Run phase 0 workspace detection.")
    detect.add_argument("--output-root", type=Path, default=DEFAULT_RUNS_DIR)
    detect.add_argument("--title-pattern", action="append", default=[], help="Extra title pattern override.")

    capture = subparsers.add_parser("capture", help="Run phase 1 chart capture.")
    capture.add_argument("--asset", help="Asset name override for generated filenames.")
    capture.add_argument("--date", default=today_string(), help="Trade date in YYYY-MM-DD.")
    capture.add_argument("--output-root", type=Path, default=DEFAULT_CAPTURES_DIR)
    capture.add_argument("--title-pattern", action="append", default=[], help="Extra title pattern override.")

    mvp = subparsers.add_parser("mvp", help="Run phase 0 and phase 1 in sequence.")
    mvp.add_argument("--asset", help="Asset name override for generated filenames.")
    mvp.add_argument("--date", default=today_string(), help="Trade date in YYYY-MM-DD.")
    mvp.add_argument("--runs-root", type=Path, default=DEFAULT_RUNS_DIR)
    mvp.add_argument("--captures-root", type=Path, default=DEFAULT_CAPTURES_DIR)
    mvp.add_argument("--title-pattern", action="append", default=[], help="Extra title pattern override.")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    config = load_config(args.config)
    connection = connect(args.db)
    ensure_schema(connection)
    try:
        if args.command == "list-windows":
            result = run_list_windows()
        elif args.command == "detect":
            result = run_detect(
                config=config,
                output_root=args.output_root,
                connection=connection,
                title_pattern_overrides=args.title_pattern,
            )
        elif args.command == "capture":
            result = run_capture(
                config=config,
                output_root=args.output_root,
                asset_override=args.asset,
                trade_date=args.date,
                connection=connection,
                title_pattern_overrides=args.title_pattern,
            )
        else:
            result = run_mvp(
                config=config,
                runs_root=args.runs_root,
                captures_root=args.captures_root,
                asset_override=args.asset,
                trade_date=args.date,
                connection=connection,
                title_pattern_overrides=args.title_pattern,
            )
        print(json.dumps(result, indent=2))
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        raise SystemExit(1) from exc


def run_list_windows() -> dict[str, object]:
    from cua_nt8.windows import list_visible_windows

    windows = list_visible_windows()
    return {
        "windows": [
            {
                "hwnd": window.hwnd,
                "title": window.title,
                "rect": window.rect.as_bbox(),
                "width": window.rect.width,
                "height": window.rect.height,
            }
            for window in windows
        ]
    }


def run_detect(*, config: dict, output_root: Path, connection, title_pattern_overrides: list[str]) -> dict[str, object]:
    run_paths = make_run_paths(output_root)
    regions = _resolve_workspace(config, title_pattern_overrides)
    charts = regions["charts"]

    save_workspace_artifacts(
        workspace_rect=regions["workspace_rect"],
        market_rect=regions["market_analyzer"],
        charts=charts,
        run_paths=run_paths,
    )

    started_at = datetime.now().isoformat(timespec="seconds")
    insert_run(
        connection,
        run_id=run_paths.run_id,
        started_at=started_at,
        command="detect",
        status="ok",
        asset=None,
        window_title="workspace",
        run_dir=str(run_paths.run_dir),
    )
    if regions["market_analyzer"] is not None:
        insert_detection(
            connection,
            run_id=run_paths.run_id,
            region_id="market_analyzer",
            label="market_analyzer",
            rect=regions["market_analyzer"].as_bbox(),
        )
    for chart in charts:
        insert_detection(
            connection,
            run_id=run_paths.run_id,
            region_id=chart.chart_id,
            label=chart.label,
            rect=chart.rect.as_bbox(),
        )
    commit(connection)

    return {
        "phase": "phase_0",
        "run_id": run_paths.run_id,
        "window_title": "workspace",
        "run_dir": str(run_paths.run_dir),
        "artifacts": {
            "full_window": str(run_paths.full_window_path),
            "overlay": str(run_paths.overlay_path),
            "workspace_map": str(run_paths.workspace_map_path),
        },
        "charts": [
            {
                "chart_id": chart.chart_id,
                "label": chart.label,
                "source_title": chart.source_title,
                "rect": chart.rect.as_bbox(),
            }
            for chart in charts
        ],
    }


def run_capture(
    *,
    config: dict,
    output_root: Path,
    asset_override: str | None,
    trade_date: str,
    connection,
    title_pattern_overrides: list[str],
) -> dict[str, object]:
    regions = _resolve_workspace(config, title_pattern_overrides)
    charts = regions["charts"]
    run_paths = make_run_paths(DEFAULT_RUNS_DIR)
    asset = infer_asset_name(charts[0].source_title, asset_override)
    started_at = datetime.now().isoformat(timespec="seconds")

    insert_run(
        connection,
        run_id=run_paths.run_id,
        started_at=started_at,
        command="capture",
        status="ok",
        asset=asset,
        window_title="workspace",
        run_dir=str(run_paths.run_dir),
    )

    captures = save_chart_captures(
        charts=charts,
        output_root=output_root,
        asset=asset,
        trade_date=trade_date,
        run_id=run_paths.run_id,
    )
    for capture in captures:
        insert_capture(
            connection,
            run_id=run_paths.run_id,
            chart_id=capture["chart_id"],
            label=capture["label"],
            asset=asset,
            trade_date=trade_date,
            path=capture["path"],
        )
    commit(connection)

    return {
        "phase": "phase_1",
        "run_id": run_paths.run_id,
        "window_title": "workspace",
        "asset": asset,
        "trade_date": trade_date,
        "captures": captures,
    }


def run_mvp(
    *,
    config: dict,
    runs_root: Path,
    captures_root: Path,
    asset_override: str | None,
    trade_date: str,
    connection,
    title_pattern_overrides: list[str],
) -> dict[str, object]:
    detect_result = run_detect(
        config=config,
        output_root=runs_root,
        connection=connection,
        title_pattern_overrides=title_pattern_overrides,
    )
    capture_result = run_capture(
        config=config,
        output_root=captures_root,
        asset_override=asset_override,
        trade_date=trade_date,
        connection=connection,
        title_pattern_overrides=title_pattern_overrides,
    )
    return {
        "phase": "phase_0_phase_1",
        "detect": detect_result,
        "capture": capture_result,
    }


def _resolve_workspace(config: dict, title_pattern_overrides: list[str]):
    windows = list_visible_windows()
    regions = resolve_workspace_regions(windows, config, title_pattern_overrides)
    return regions
