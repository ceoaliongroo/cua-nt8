from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return max(0, self.right - self.left)

    @property
    def height(self) -> int:
        return max(0, self.bottom - self.top)

    def as_bbox(self) -> tuple[int, int, int, int]:
        return (self.left, self.top, self.right, self.bottom)

    def inset(self, padding: int) -> "Rect":
        return Rect(
            left=self.left + padding,
            top=self.top + padding,
            right=self.right - padding,
            bottom=self.bottom - padding,
        )


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    rect: Rect


@dataclass(frozen=True)
class ChartRegion:
    hwnd: int
    chart_id: str
    label: str
    color_hint: str
    rect: Rect
    source_title: str


@dataclass(frozen=True)
class RunPaths:
    run_id: str
    run_dir: Path
    full_window_path: Path
    overlay_path: Path
    workspace_map_path: Path
