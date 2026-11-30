"""Shared animation and narration engine for paper-animator."""

from engine.primitives import (
    BG_COLOR,
    SURFACE_BG,
    TEXT_MUTED,
    make_arrow,
    make_bypass_arrow,
    make_chip,
    make_matrix_grid,
)
from engine.scene import PaperScene

__all__ = [
    "BG_COLOR",
    "PaperScene",
    "SURFACE_BG",
    "TEXT_MUTED",
    "make_arrow",
    "make_bypass_arrow",
    "make_chip",
    "make_matrix_grid",
]
