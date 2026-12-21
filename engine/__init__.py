"""Shared animation and narration engine for paper-animator."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from engine.primitives import (
        ACCENT_BLUE,
        ACCENT_GOLD,
        ACCENT_GREEN,
        ACCENT_PURPLE,
        ACCENT_RED,
        ACCENT_TEAL,
        BG_COLOR,
        FRAME_HEIGHT,
        FRAME_WIDTH,
        PALETTE,
        SAFE_HEIGHT,
        SAFE_MARGIN_X,
        SAFE_MARGIN_Y,
        SAFE_WIDTH,
        SURFACE_BG,
        TEXT_MUTED,
        fit_to_frame,
        make_arrow,
        make_bar_chart,
        make_bypass_arrow,
        make_chip,
        make_equation_box,
        make_layer_block,
        make_matrix_grid,
        make_title_header,
    )
    from engine.scene import PaperScene

_PRIMITIVE_EXPORTS = frozenset(
    {
        "ACCENT_BLUE",
        "ACCENT_GOLD",
        "ACCENT_GREEN",
        "ACCENT_PURPLE",
        "ACCENT_RED",
        "ACCENT_TEAL",
        "BG_COLOR",
        "FRAME_HEIGHT",
        "FRAME_WIDTH",
        "PALETTE",
        "SAFE_HEIGHT",
        "SAFE_MARGIN_X",
        "SAFE_MARGIN_Y",
        "SAFE_WIDTH",
        "SURFACE_BG",
        "TEXT_MUTED",
        "fit_to_frame",
        "make_arrow",
        "make_bar_chart",
        "make_bypass_arrow",
        "make_chip",
        "make_equation_box",
        "make_layer_block",
        "make_matrix_grid",
        "make_title_header",
    }
)

__all__ = sorted([*_PRIMITIVE_EXPORTS, "PaperScene"])


def __getattr__(name: str) -> Any:
    """Lazily re-export primitives and PaperScene so pure-Python submodules load without Manim."""
    if name in _PRIMITIVE_EXPORTS:
        value = getattr(import_module("engine.primitives"), name)
        globals()[name] = value
        return value
    if name == "PaperScene":
        value = getattr(import_module("engine.scene"), name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))
