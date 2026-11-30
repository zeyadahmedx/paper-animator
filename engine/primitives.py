"""Reusable 3Blue1Brown-style Manim primitives and color palette."""

from __future__ import annotations

import numpy as np
from manim import (
    BLACK,
    GREY_B,
    GREY_D,
    GREEN_C,
    ORIGIN,
    WHITE,
    ArrowTriangleFilledTip,
    Line,
    Rectangle,
    RoundedRectangle,
    Text,
    TipableVMobject,
    VGroup,
)

BG_COLOR = "#0f111a"
SURFACE_BG = "#161b26"
TEXT_MUTED = "#9aa5b8"


def make_matrix_grid(
    rows: int,
    cols: int,
    values: np.ndarray,
    color: str,
    cell_w: float = 0.28,
    cell_h: float = 0.28,
    gap: float = 0.04,
    stroke_color: str = GREY_D,
    stroke_width: float = 0.8,
) -> VGroup:
    """Create a 3b1b-style shaded matrix grid."""
    cells = VGroup()
    sx = cell_w + gap
    sy = cell_h + gap
    for r in range(rows):
        for c in range(cols):
            v = float(values[r, c])
            rect = Rectangle(
                width=cell_w,
                height=cell_h,
                stroke_color=stroke_color,
                stroke_width=stroke_width,
                fill_color=color if v > 0 else BLACK,
                fill_opacity=np.clip(v, 0.14, 0.92) if v > 0 else 0.9,
            )
            rect.move_to(np.array([c * sx, -r * sy, 0.0]))
            cells.add(rect)
    cells.move_to(ORIGIN)
    return cells


def make_arrow(
    start: np.ndarray,
    end: np.ndarray,
    color: str = WHITE,
    stroke_width: float = 1.8,
    buff: float = 0.14,
    tip_length: float = 0.15,
    tip_width: float = 0.095,
    path_arc: float = 0.0,
) -> Line:
    """Create a slim 3b1b-style arrow without oversized triangular tips."""
    dist = float(np.linalg.norm(np.array(end) - np.array(start))) - 2.0 * buff
    tl, tw = tip_length, tip_width
    if dist > 0 and tl > 0.35 * dist:
        scale = (0.35 * dist) / tl
        tl *= scale
        tw *= scale
    line = Line(
        start,
        end,
        buff=buff,
        stroke_width=stroke_width,
        color=color,
        path_arc=path_arc,
    )
    line.add_tip(tip_shape=ArrowTriangleFilledTip, tip_length=tl, tip_width=tw)
    return line


def make_bypass_arrow(
    x0: float,
    y0: float,
    y_bus: float,
    x1: float,
    y1: float,
    color: str = GREEN_C,
    stroke_width: float = 1.8,
    radius: float = 0.24,
    tip_length: float = 0.15,
    tip_width: float = 0.095,
) -> TipableVMobject:
    """Build a rounded bypass arrow routed cleanly below formulas."""
    p = TipableVMobject(stroke_color=color, stroke_width=stroke_width)
    p.start_new_path(np.array([x0, y0, 0.0]))
    p.add_line_to(np.array([x0, y_bus + radius, 0.0]))
    p.add_cubic_bezier_curve_to(
        np.array([x0, y_bus, 0.0]),
        np.array([x0, y_bus, 0.0]),
        np.array([x0 + radius, y_bus, 0.0]),
    )
    p.add_line_to(np.array([x1 - radius, y_bus, 0.0]))
    p.add_cubic_bezier_curve_to(
        np.array([x1, y_bus, 0.0]),
        np.array([x1, y_bus, 0.0]),
        np.array([x1, y_bus + radius, 0.0]),
    )
    p.add_line_to(np.array([x1, y1, 0.0]))
    p.add_tip(tip_shape=ArrowTriangleFilledTip, tip_length=tip_length, tip_width=tip_width)
    return p


def make_chip(
    label: str,
    color: str = GREY_B,
    font_size: int = 20,
    fill_color: str = SURFACE_BG,
    fill_opacity: float = 0.9,
    corner_radius: float = 0.14,
    pad_x: float = 0.28,
    pad_y: float = 0.16,
    stroke_width: float = 1.4,
) -> VGroup:
    """Create a rounded badge/pill around text for clean diagram callouts."""
    txt = Text(label, font_size=font_size, color=color)
    box = RoundedRectangle(
        width=txt.width + pad_x,
        height=txt.height + pad_y,
        corner_radius=corner_radius,
        stroke_color=color,
        stroke_width=stroke_width,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
    )
    txt.move_to(box.get_center())
    return VGroup(box, txt)
