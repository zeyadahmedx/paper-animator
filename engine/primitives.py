"""Reusable 3Blue1Brown-style Manim primitives and color palette."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from manim import (
    BLACK,
    DOWN,
    GREEN_C,
    GREY_B,
    GREY_D,
    LEFT,
    ORIGIN,
    RIGHT,
    UP,
    WHITE,
    ArrowTriangleFilledTip,
    Line,
    MathTex,
    Mobject,
    Rectangle,
    RoundedRectangle,
    Text,
    TipableVMobject,
    VGroup,
)

# Core dark-canvas surfaces and text
BG_COLOR = "#0f111a"
SURFACE_BG = "#161b26"
TEXT_MUTED = "#9aa5b8"

# Semantic 3b1b-inspired accent palette
ACCENT_BLUE = "#58c4dd"
ACCENT_GOLD = "#f7c948"
ACCENT_GREEN = "#83c167"
ACCENT_RED = "#fc6255"
ACCENT_PURPLE = "#9a72ac"
ACCENT_TEAL = "#5cd0b3"

PALETTE: dict[str, str] = {
    "bg": BG_COLOR,
    "surface": SURFACE_BG,
    "muted": TEXT_MUTED,
    "blue": ACCENT_BLUE,
    "gold": ACCENT_GOLD,
    "green": ACCENT_GREEN,
    "red": ACCENT_RED,
    "purple": ACCENT_PURPLE,
    "teal": ACCENT_TEAL,
}

# Safe layout bounds for standard 16:9 Manim frames (14.22 x 8.0)
FRAME_WIDTH = 14.2
FRAME_HEIGHT = 8.0
SAFE_MARGIN_X = 0.8
SAFE_MARGIN_Y = 0.6
SAFE_WIDTH = FRAME_WIDTH - 2.0 * SAFE_MARGIN_X  # 12.6
SAFE_HEIGHT = FRAME_HEIGHT - 2.0 * SAFE_MARGIN_Y  # 6.8

_DEFAULT_BAR_COLORS: tuple[str, ...] = (
    ACCENT_BLUE,
    ACCENT_TEAL,
    ACCENT_GOLD,
    ACCENT_GREEN,
    ACCENT_PURPLE,
)


def _as_point3d(point: np.ndarray | Sequence[float]) -> np.ndarray:
    """Normalize a 2D or 3D point-like sequence into a 3D float ndarray."""
    raw = np.asarray(point, dtype=float)
    flat = raw.reshape(-1)
    if flat.size == 2:
        return np.array([flat[0], flat[1], 0.0], dtype=float)
    if flat.size == 3:
        return flat.copy()
    raise ValueError(f"Expected a 2D or 3D point, got shape {raw.shape}")


def fit_to_frame(
    mobject: Mobject,
    max_width: float = SAFE_WIDTH,
    max_height: float = SAFE_HEIGHT,
) -> Mobject:
    """Scale `mobject` down (never up) so it fits within the safe bounds."""
    if max_width <= 0 or max_height <= 0:
        raise ValueError("max_width and max_height must be positive")
    width = float(mobject.width)
    height = float(mobject.height)
    scale_factor = 1.0
    if width > max_width and width > 0:
        scale_factor = min(scale_factor, max_width / width)
    if height > max_height and height > 0:
        scale_factor = min(scale_factor, max_height / height)
    if scale_factor < 1.0:
        mobject.scale(scale_factor)
    return mobject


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
    negative_color: str | None = ACCENT_RED,
    show_values: bool = False,
    value_fmt: str = ".2f",
    value_font_size: int = 20,
    value_color: str = WHITE,
) -> VGroup:
    """Create a 3b1b-style shaded matrix grid with optional cell labels.

    Positive values shade toward `color`; negative values shade toward
    `negative_color` (or `BLACK` if `negative_color` is `None`). Zero and
    non-finite NaN cells render dark without raising errors.
    """
    if rows <= 0 or cols <= 0:
        raise ValueError(f"rows and cols must be positive, got ({rows}, {cols})")
    if cell_w <= 0 or cell_h <= 0:
        raise ValueError(f"cell_w and cell_h must be positive, got ({cell_w}, {cell_h})")
    if gap < 0:
        raise ValueError(f"gap must be non-negative, got {gap}")

    arr = np.asarray(values, dtype=float)
    if arr.ndim != 2 or arr.shape != (rows, cols):
        raise ValueError(
            f"values must have shape ({rows}, {cols}), got {arr.shape}"
        )

    cells = VGroup()
    sx = cell_w + gap
    sy = cell_h + gap
    label_max_w = cell_w * 0.82
    label_max_h = cell_h * 0.72

    for r in range(rows):
        for c in range(cols):
            v = float(arr[r, c])
            if np.isnan(v):
                fill_color = BLACK
                fill_opacity = 0.9
            elif v > 0:
                fill_color = color
                fill_opacity = float(np.clip(v, 0.14, 0.92))
            elif v < 0 and negative_color is not None:
                fill_color = negative_color
                fill_opacity = float(np.clip(abs(v), 0.14, 0.92))
            else:
                fill_color = BLACK
                fill_opacity = 0.9

            rect = Rectangle(
                width=cell_w,
                height=cell_h,
                stroke_color=stroke_color,
                stroke_width=stroke_width,
                fill_color=fill_color,
                fill_opacity=fill_opacity,
            )
            pos = np.array([c * sx, -r * sy, 0.0], dtype=float)
            rect.move_to(pos)

            if show_values:
                display_val = 0.0 if v == 0.0 else v
                label = Text(
                    format(display_val, value_fmt),
                    font_size=value_font_size,
                    color=value_color,
                )
                fit_to_frame(label, max_width=label_max_w, max_height=label_max_h)
                label.move_to(rect.get_center())
                cells.add(VGroup(rect, label))
            else:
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
    """Create a slim 3b1b-style arrow without oversized triangular tips.

    Zero-length arrows return an invisible placeholder line without a tip, and
    very short arrows smoothly shrink their buffer and tip dimensions to avoid
    division errors or inverted geometry.
    """
    start_pt = _as_point3d(start)
    end_pt = _as_point3d(end)
    raw_dist = float(np.linalg.norm(end_pt - start_pt))

    if raw_dist <= 1e-6:
        return Line(
            start_pt,
            end_pt,
            buff=0.0,
            stroke_width=0.0,
            stroke_opacity=0.0,
            color=color,
        )

    effective_buff = max(0.0, float(buff))
    if raw_dist <= 2.0 * effective_buff:
        effective_buff = 0.25 * raw_dist

    effective_dist = raw_dist - 2.0 * effective_buff
    tl = max(0.0, float(tip_length))
    tw = max(0.0, float(tip_width))
    if effective_dist > 0.0 and tl > 0.35 * effective_dist:
        scale = (0.35 * effective_dist) / tl
        tl *= scale
        tw *= scale

    line = Line(
        start_pt,
        end_pt,
        buff=effective_buff,
        stroke_width=stroke_width,
        color=color,
        path_arc=path_arc,
    )
    if effective_dist > 1e-6 and tl > 1e-6 and tw > 1e-6:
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
    """Build a smooth rounded bypass arrow routed cleanly around diagrams.

    Uses quarter-circle cubic Bezier corners (k = 0.55228475) and clamps the
    corner radius so short horizontal or vertical spans never self-intersect.
    """
    dx = float(x1 - x0)
    sign_x = 1.0 if dx >= 0.0 else -1.0
    sign_y = -1.0 if y_bus <= min(y0, y1) else 1.0

    avail_x = abs(dx) / 2.0
    avail_y0 = abs(y0 - y_bus)
    avail_y1 = abs(y1 - y_bus)
    r = max(0.0, min(float(radius), avail_x, avail_y0 * 0.45, avail_y1 * 0.45))

    # Exact cubic Bezier approximation for a 90-degree circular arc.
    k = 0.55228475 * r

    p = TipableVMobject(stroke_color=color, stroke_width=stroke_width)
    p.start_new_path(np.array([x0, y0, 0.0]))
    if r > 1e-4:
        p.add_line_to(np.array([x0, y_bus - sign_y * r, 0.0]))
        p.add_cubic_bezier_curve_to(
            np.array([x0, y_bus - sign_y * (r - k), 0.0]),
            np.array([x0 + sign_x * (r - k), y_bus, 0.0]),
            np.array([x0 + sign_x * r, y_bus, 0.0]),
        )
        p.add_line_to(np.array([x1 - sign_x * r, y_bus, 0.0]))
        p.add_cubic_bezier_curve_to(
            np.array([x1 - sign_x * (r - k), y_bus, 0.0]),
            np.array([x1, y_bus - sign_y * (r - k), 0.0]),
            np.array([x1, y_bus - sign_y * r, 0.0]),
        )
    else:
        p.add_line_to(np.array([x0, y_bus, 0.0]))
        p.add_line_to(np.array([x1, y_bus, 0.0]))
    end_leg = abs(y1 - (y_bus - sign_y * r))
    tl = max(0.0, float(tip_length))
    tw = max(0.0, float(tip_width))
    if end_leg > 0.0 and tl > 0.45 * end_leg:
        scale = (0.45 * end_leg) / tl
        tl *= scale
        tw *= scale

    has_tip = tl > 1e-6 and tw > 1e-6
    shaft_y1 = y1 + sign_y * tl if has_tip else y1
    p.add_line_to(np.array([x1, shaft_y1, 0.0]))

    if has_tip:
        # Place the tip explicitly instead of p.add_tip(), because Manim's
        # reset_endpoints_based_on_tip() rotates the entire multi-segment path.
        tip = ArrowTriangleFilledTip(
            length=tl,
            width=tw,
            fill_color=color,
            fill_opacity=1.0,
            stroke_color=color,
            stroke_width=0.0,
        )
        # ArrowTriangleFilledTip points LEFT (-x) by default.
        angle = (-np.pi / 2.0) if sign_y < 0.0 else (np.pi / 2.0)
        tip.rotate(angle)
        tip.move_to(np.array([x1, y1 + sign_y * (tl / 2.0), 0.0]))
        p.add(tip)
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


def make_title_header(
    title: str,
    subtitle: str | None = None,
    title_color: str = WHITE,
    subtitle_color: str = TEXT_MUTED,
    title_font_size: int = 36,
    subtitle_font_size: int = 22,
    buff: float = 0.14,
    underline: bool = True,
    underline_color: str = ACCENT_BLUE,
    underline_width: float | None = None,
    underline_stroke_width: float = 2.0,
    max_width: float | None = SAFE_WIDTH,
) -> VGroup:
    """Create a centered title/subtitle header with an optional accent rule.

    Callers position the returned group explicitly (e.g., `.to_edge(UP, buff=0.45)`).
    """
    title_mob = Text(title, font_size=title_font_size, color=title_color)
    items: list[Mobject] = [title_mob]
    if subtitle:
        items.append(Text(subtitle, font_size=subtitle_font_size, color=subtitle_color))

    header = VGroup(*items).arrange(DOWN, buff=buff)
    if underline:
        rule_w = (
            float(underline_width)
            if underline_width is not None
            else max(float(header.width) + 0.6, 3.2)
        )
        rule = Line(
            LEFT * (rule_w / 2.0),
            RIGHT * (rule_w / 2.0),
            color=underline_color,
            stroke_width=underline_stroke_width,
        )
        rule.next_to(header, DOWN, buff=buff)
        header.add(rule)

    if max_width is not None and max_width > 0:
        fit_to_frame(header, max_width=max_width, max_height=SAFE_HEIGHT)
    return header


def make_equation_box(
    tex: str,
    label: str | None = None,
    color: str = ACCENT_BLUE,
    font_size: int = 34,
    label_font_size: int = 16,
    label_color: str | None = None,
    tex_color: str = WHITE,
    fill_color: str = SURFACE_BG,
    fill_opacity: float = 0.92,
    corner_radius: float = 0.16,
    pad_x: float = 0.55,
    pad_y: float = 0.34,
    stroke_width: float = 1.6,
    label_buff: float = 0.12,
    max_width: float | None = SAFE_WIDTH,
) -> VGroup:
    """Frame a LaTeX equation inside a rounded card with an optional top tag."""
    eq = MathTex(tex, font_size=font_size, color=tex_color)
    box = RoundedRectangle(
        width=eq.width + pad_x,
        height=eq.height + pad_y,
        corner_radius=corner_radius,
        stroke_color=color,
        stroke_width=stroke_width,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
    )
    eq.move_to(box.get_center())
    group = VGroup(box, eq)

    if label:
        tag = make_chip(
            label,
            color=label_color or color,
            font_size=label_font_size,
            fill_color=BG_COLOR,
            fill_opacity=1.0,
            corner_radius=0.1,
            pad_x=0.22,
            pad_y=0.1,
            stroke_width=1.2,
        )
        tag.next_to(box, UP, buff=label_buff, aligned_edge=LEFT)
        group.add(tag)

    if max_width is not None and max_width > 0:
        fit_to_frame(group, max_width=max_width, max_height=SAFE_HEIGHT)
    return group


def make_layer_block(
    title: str,
    subtitle: str | None = None,
    width: float = 2.6,
    height: float = 1.0,
    color: str = ACCENT_BLUE,
    fill_color: str = SURFACE_BG,
    fill_opacity: float = 0.92,
    corner_radius: float = 0.16,
    stroke_width: float = 1.8,
    title_font_size: int = 24,
    subtitle_font_size: int = 16,
    title_color: str = WHITE,
    subtitle_color: str = TEXT_MUTED,
    text_buff: float = 0.08,
    accent_bar: bool = True,
) -> VGroup:
    """Create a neural-network/architecture block with guaranteed inner margins."""
    if width <= 0 or height <= 0:
        raise ValueError(f"width and height must be positive, got ({width}, {height})")

    safe_radius = min(float(corner_radius), width / 2.0, height / 2.0)
    box = RoundedRectangle(
        width=width,
        height=height,
        corner_radius=safe_radius,
        stroke_color=color,
        stroke_width=stroke_width,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
    )

    title_mob = Text(title, font_size=title_font_size, color=title_color)
    if subtitle:
        sub_mob = Text(subtitle, font_size=subtitle_font_size, color=subtitle_color)
        content = VGroup(title_mob, sub_mob).arrange(DOWN, buff=text_buff)
    else:
        content = VGroup(title_mob)

    inner_pad_x = 0.42 if accent_bar else 0.28
    inner_pad_y = 0.18
    fit_to_frame(
        content,
        max_width=max(0.1, width - inner_pad_x),
        max_height=max(0.1, height - inner_pad_y),
    )

    if accent_bar:
        bar_h = max(0.1, height - 0.26)
        bar = RoundedRectangle(
            width=min(0.08, width * 0.08),
            height=bar_h,
            corner_radius=min(0.04, bar_h / 2.0),
            stroke_width=0.0,
            fill_color=color,
            fill_opacity=0.95,
        )
        bar.move_to(box.get_left() + RIGHT * min(0.14, width * 0.12))
        content.move_to(box.get_center() + RIGHT * min(0.05, width * 0.03))
        return VGroup(box, bar, content)

    content.move_to(box.get_center())
    return VGroup(box, content)


def make_bar_chart(
    values: Sequence[float] | np.ndarray,
    labels: Sequence[str] | None = None,
    colors: str | Sequence[str] | None = None,
    bar_width: float = 0.65,
    bar_gap: float = 0.3,
    max_height: float = 3.0,
    show_values: bool = True,
    value_fmt: str = ".2f",
    value_font_size: int = 18,
    label_font_size: int = 18,
    label_color: str = TEXT_MUTED,
    value_color: str = WHITE,
    baseline_color: str = GREY_D,
    baseline_stroke_width: float = 1.6,
    negative_color: str = ACCENT_RED,
    fill_opacity: float = 0.88,
    stroke_width: float = 1.0,
    y_max: float | None = None,
) -> VGroup:
    """Build a crisp 3b1b bar chart supporting positive, negative, and zero values."""
    vals = np.asarray(values, dtype=float).reshape(-1)
    n = int(vals.size)
    if n == 0:
        raise ValueError("values must contain at least one element")
    if not np.all(np.isfinite(vals)):
        raise ValueError("values must contain only finite numbers")
    if labels is not None and len(labels) != n:
        raise ValueError(f"Expected {n} labels to match values, got {len(labels)}")
    if bar_width <= 0 or max_height <= 0:
        raise ValueError("bar_width and max_height must be positive")
    if bar_gap < 0:
        raise ValueError("bar_gap must be non-negative")
    if y_max is not None and y_max <= 0:
        raise ValueError("y_max must be positive when provided")

    if colors is None:
        palette: Sequence[str] = _DEFAULT_BAR_COLORS
    elif isinstance(colors, str):
        palette = (colors,)
    else:
        if len(colors) == 0:
            raise ValueError("colors must not be empty when provided")
        palette = colors

    max_pos = float(max(0.0, np.max(vals)))
    max_neg = float(max(0.0, -np.min(vals)))
    has_negative = max_neg > 0.0

    if y_max is not None:
        scale_unit = max_height / float(y_max)
    else:
        total_span = max_pos + max_neg
        scale_unit = max_height / total_span if total_span > 0.0 else 0.0

    step = bar_width + bar_gap
    total_w = n * bar_width + (n - 1) * bar_gap
    x_start = -total_w / 2.0 + bar_width / 2.0
    pad_x = 0.2
    baseline = Line(
        np.array([-total_w / 2.0 - pad_x, 0.0, 0.0], dtype=float),
        np.array([total_w / 2.0 + pad_x, 0.0, 0.0], dtype=float),
        color=baseline_color,
        stroke_width=baseline_stroke_width,
    )

    bars = VGroup()
    value_labels = VGroup()
    text_max_w = bar_width + bar_gap * 0.65
    min_bar_h = 0.025
    min_neg_y = 0.0
    max_neg_val_h = 0.0

    for i, raw_val in enumerate(vals):
        v = float(raw_val)
        x = x_start + i * step
        bar_color = negative_color if v < 0 else palette[i % len(palette)]
        if v == 0.0 or scale_unit == 0.0:
            bar_h = min_bar_h
            y_center = bar_h / 2.0
            bar_opacity = 0.45
        else:
            raw_h = abs(v) * scale_unit
            if y_max is not None:
                raw_h = min(raw_h, max_height)
            bar_h = max(min_bar_h, raw_h)
            y_center = bar_h / 2.0 if v > 0 else -bar_h / 2.0
            bar_opacity = fill_opacity
            if v < 0:
                min_neg_y = min(min_neg_y, -bar_h)

        bar = Rectangle(
            width=bar_width,
            height=bar_h,
            stroke_color=bar_color,
            stroke_width=stroke_width,
            fill_color=bar_color,
            fill_opacity=bar_opacity,
        )
        bar.move_to(np.array([x, y_center, 0.0], dtype=float))
        bars.add(bar)

        if show_values:
            display_val = 0.0 if v == 0.0 else v
            val_mob = Text(
                format(display_val, value_fmt),
                font_size=value_font_size,
                color=value_color,
            )
            fit_to_frame(val_mob, max_width=text_max_w, max_height=0.5)
            if v >= 0:
                val_mob.next_to(bar, UP, buff=0.1)
            else:
                val_mob.next_to(bar, DOWN, buff=0.1)
                max_neg_val_h = max(max_neg_val_h, float(val_mob.height))
            value_labels.add(val_mob)

    chart = VGroup(baseline, bars)
    if show_values:
        chart.add(value_labels)

    if labels is not None:
        category_labels = VGroup()
        anchor_y = min_neg_y
        if has_negative and show_values:
            anchor_y -= max_neg_val_h + 0.14
        for i, lbl_text in enumerate(labels):
            x = x_start + i * step
            lbl = Text(str(lbl_text), font_size=label_font_size, color=label_color)
            fit_to_frame(lbl, max_width=text_max_w, max_height=0.5)
            lbl.next_to(np.array([x, anchor_y, 0.0], dtype=float), DOWN, buff=0.16)
            category_labels.add(lbl)
        chart.add(category_labels)

    chart.move_to(ORIGIN)
    return chart
