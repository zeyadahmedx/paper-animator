"""3Blue1Brown-style animation of Scaled Dot-Product Attention."""

from __future__ import annotations

import numpy as np
from manim import (
    BLUE_C,
    DOWN,
    GOLD_C,
    GREEN_C,
    GREY_B,
    LEFT,
    PURPLE_C,
    RIGHT,
    TEAL_C,
    UP,
    Create,
    FadeIn,
    FadeOut,
    MathTex,
    Text,
    VGroup,
    Write,
)

from engine import PaperScene, make_arrow, make_bypass_arrow, make_chip, make_matrix_grid


def _softmax_rows(scores: np.ndarray) -> np.ndarray:
    """Apply row-wise softmax for shaded attention weight visualization."""
    shifted = scores - np.max(scores, axis=1, keepdims=True)
    exp_vals = np.exp(shifted)
    return exp_vals / np.sum(exp_vals, axis=1, keepdims=True)


def _labeled_grid(
    rows: int,
    cols: int,
    values: np.ndarray,
    label: str,
    color: str,
    shape_tex: str,
    cell_w: float = 0.42,
    cell_h: float = 0.42,
) -> VGroup:
    """Pair a shaded matrix grid with a top chip label and bottom dimension tag."""
    grid = make_matrix_grid(rows, cols, values, color=color, cell_w=cell_w, cell_h=cell_h)
    chip = make_chip(label, color=color, font_size=18).next_to(grid, UP, buff=0.28)
    dim = MathTex(shape_tex, font_size=24, color=GREY_B).next_to(grid, DOWN, buff=0.22)
    return VGroup(chip, grid, dim)


class MainScene(PaperScene):
    """Four-beat visual explanation of Scaled Dot-Product Attention."""

    def construct(self) -> None:
        rng = np.random.default_rng(42)

        q_vals = rng.uniform(0.20, 0.95, size=(3, 3))
        k_vals = rng.uniform(0.15, 0.92, size=(3, 3))
        v_vals = rng.uniform(0.22, 0.96, size=(3, 3))

        raw_scores = q_vals @ k_vals.T
        scale_factor = float(np.sqrt(3.0))
        scaled_scores = raw_scores / scale_factor
        attn_weights = _softmax_rows(scaled_scores)
        output_vals = attn_weights @ v_vals

        title = Text("Scaled Dot-Product Attention", font_size=36, color=BLUE_C).to_edge(
            UP, buff=0.45
        )
        subtitle = Text(
            "Queries, keys, scaling, softmax, and value blending",
            font_size=20,
            color=GREY_B,
        ).next_to(title, DOWN, buff=0.16)

        # Beat 1: Project tokens into Q, K, and V matrices
        with self.speak("01_qkv_projection", post_hold=0.35):
            q_block = _labeled_grid(3, 3, q_vals, "Query Q", BLUE_C, r"n \times d_k")
            k_block = _labeled_grid(3, 3, k_vals, "Key K", GOLD_C, r"n \times d_k")
            v_block = _labeled_grid(3, 3, v_vals, "Value V", GREEN_C, r"n \times d_v")

            qkv_row = VGroup(q_block, k_block, v_block).arrange(RIGHT, buff=1.15)
            qkv_row.move_to(DOWN * 0.45)

            self.play(Write(title), FadeIn(subtitle), run_time=0.9)
            self.play(FadeIn(q_block, shift=UP * 0.15), run_time=0.8)
            self.play(FadeIn(k_block, shift=UP * 0.15), run_time=0.8)
            self.play(FadeIn(v_block, shift=UP * 0.15), run_time=0.8)

        # Beat 2: Compute dot-product scores Q K^T and scale by 1 / sqrt(d_k)
        with self.speak("02_score_scale", post_hold=0.4):
            self.play(FadeOut(v_block), FadeOut(subtitle), run_time=0.45)

            k_t_block = _labeled_grid(
                3, 3, k_vals.T, "Key K^T", GOLD_C, r"d_k \times n"
            )
            score_block = _labeled_grid(
                3,
                3,
                np.clip(scaled_scores / float(np.max(scaled_scores)), 0.1, 1.0),
                "Scores S",
                PURPLE_C,
                r"n \times n",
            )
            q_target = q_block.copy().move_to(LEFT * 4.5 + DOWN * 0.25)
            k_t_block.move_to(LEFT * 2.1 + DOWN * 0.25)
            score_block.move_to(RIGHT * 0.7 + DOWN * 0.25)

            mul_sym = MathTex(r"\cdot", font_size=42, color=GREY_B).move_to(
                LEFT * 3.3 + DOWN * 0.25
            )
            arrow_to_scores = make_arrow(
                k_t_block.get_right() + RIGHT * 0.08,
                score_block.get_left() + LEFT * 0.08,
                color=GREY_B,
            )
            scale_tex = MathTex(
                r"S = \frac{QK^\top}{\sqrt{d_k}}",
                font_size=34,
                color=GOLD_C,
            ).move_to(RIGHT * 3.9 + DOWN * 0.05)
            scale_chip = make_chip(
                "Keeps gradients stable", color=GOLD_C, font_size=17
            ).next_to(scale_tex, DOWN, buff=0.38)

            self.play(
                q_block.animate.move_to(q_target.get_center()),
                FadeOut(k_block),
                FadeIn(k_t_block),
                Write(mul_sym),
                run_time=0.8,
            )
            self.play(
                Create(arrow_to_scores),
                FadeIn(score_block, lag_ratio=0.05),
                run_time=1.0,
            )
            self.play(Write(scale_tex), FadeIn(scale_chip), run_time=0.9)

        # Beat 3: Softmax normalizes each row into attention weights
        with self.speak("03_softmax_weights", post_hold=0.35):
            norm_weights = np.clip(attn_weights / float(np.max(attn_weights)), 0.14, 1.0)
            weights_block = _labeled_grid(
                3, 3, norm_weights, "Weights A", TEAL_C, r"n \times n"
            ).move_to(score_block.get_center())

            softmax_tex = MathTex(
                r"A = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)",
                font_size=30,
                color=TEAL_C,
            ).move_to(RIGHT * 3.95 + DOWN * 0.05)
            row_chip = make_chip(
                "Each row sums to 1", color=TEAL_C, font_size=17
            ).next_to(softmax_tex, DOWN, buff=0.38)

            self.play(
                FadeOut(score_block),
                FadeIn(weights_block, lag_ratio=0.06),
                FadeOut(scale_tex),
                FadeOut(scale_chip),
                run_time=0.8,
            )
            self.play(Write(softmax_tex), FadeIn(row_chip), run_time=0.9)

        # Beat 4: Multiply weights A by V to produce contextual outputs
        with self.speak("04_weighted_sum", post_hold=0.45):
            self.play(
                FadeOut(q_block),
                FadeOut(k_t_block),
                FadeOut(mul_sym),
                FadeOut(arrow_to_scores),
                FadeOut(softmax_tex),
                FadeOut(row_chip),
                run_time=0.55,
            )

            v_final = _labeled_grid(3, 3, v_vals, "Value V", GREEN_C, r"n \times d_v")
            out_norm = np.clip(output_vals / float(np.max(output_vals)), 0.14, 1.0)
            out_block = _labeled_grid(
                3, 3, out_norm, "Output Z", BLUE_C, r"n \times d_v"
            )

            v_final.move_to(LEFT * 0.3 + DOWN * 0.15)
            out_block.move_to(RIGHT * 3.6 + DOWN * 0.15)

            self.play(
                weights_block.animate.move_to(LEFT * 3.8 + DOWN * 0.15),
                FadeIn(v_final),
                run_time=0.75,
            )

            mul_av = MathTex(r"\cdot", font_size=42, color=GREY_B).move_to(
                LEFT * 2.05 + DOWN * 0.15
            )
            arrow_to_out = make_arrow(
                v_final.get_right() + RIGHT * 0.1,
                out_block.get_left() + LEFT * 0.1,
                color=GREY_B,
            )
            bypass = make_bypass_arrow(
                x0=float(v_final.get_center()[0]),
                y0=float(v_final.get_bottom()[1]) - 0.12,
                y_bus=-2.15,
                x1=float(out_block.get_center()[0]),
                y1=float(out_block.get_bottom()[1]) - 0.12,
                color=GREEN_C,
            )
            bypass_chip = make_chip(
                "Weighted blend of V", color=GREEN_C, font_size=16
            ).move_to(RIGHT * 1.65 + DOWN * 2.15)
            full_eq = MathTex(
                r"\mathrm{Attention}(Q,K,V) = "
                r"\mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V",
                font_size=28,
                color=GOLD_C,
            ).move_to(DOWN * 3.05)

            self.play(
                Write(mul_av),
                Create(arrow_to_out),
                FadeIn(out_block, lag_ratio=0.05),
                run_time=0.95,
            )
            self.play(Create(bypass), FadeIn(bypass_chip), Write(full_eq), run_time=1.1)

        self.clear_all()
