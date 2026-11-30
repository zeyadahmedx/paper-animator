"""Minimal 3Blue1Brown-style demo scene using paper-animator's shared engine."""

from __future__ import annotations

import numpy as np
from manim import (
    BLUE_C,
    DOWN,
    GOLD_C,
    GREEN_C,
    GREY_B,
    LEFT,
    RIGHT,
    UP,
    Create,
    FadeIn,
    MathTex,
    Text,
    Write,
)

from engine import PaperScene, make_arrow, make_chip, make_matrix_grid


class MainScene(PaperScene):
    """Short two-beat demonstration of matrix rank geometry."""

    def construct(self) -> None:
        with self.speak("01_intro", post_hold=0.35):
            title = Text("Low-Rank Matrix Geometry", font_size=38, color=BLUE_C).to_edge(UP, buff=0.55)
            subtitle = Text(
                "paper-animator template demo", font_size=22, color=GREY_B
            ).next_to(title, DOWN, buff=0.2)

            rng = np.random.default_rng(7)
            u = rng.uniform(0.3, 1.0, size=(4, 1))
            v = rng.uniform(0.3, 1.0, size=(1, 4))
            rank1 = u @ v + 0.18 * rng.uniform(0.0, 1.0, size=(4, 4))
            grid = make_matrix_grid(4, 4, rank1, color=BLUE_C, cell_w=0.48, cell_h=0.48)
            grid.move_to(DOWN * 0.45)

            self.play(Write(title), FadeIn(subtitle), run_time=1.0)
            self.play(FadeIn(grid, lag_ratio=0.05), run_time=1.4)

        with self.speak("02_rank_drop", post_hold=0.4):
            self.play(grid.animate.shift(LEFT * 2.8), run_time=0.8)
            formula = MathTex(
                r"W \approx \sigma_1 u_1 v_1^\top",
                font_size=40,
                color=GOLD_C,
            ).move_to(RIGHT * 2.1 + DOWN * 0.45)
            chip = make_chip("Top singular mode", color=GREEN_C, font_size=20).next_to(
                formula, DOWN, buff=0.5
            )
            arrow = make_arrow(
                grid.get_right() + RIGHT * 0.1,
                formula.get_left() + LEFT * 0.1,
                color=GREY_B,
            )
            self.play(Create(arrow), Write(formula), run_time=1.2)
            self.play(FadeIn(chip), run_time=0.7)

        self.clear_all()
