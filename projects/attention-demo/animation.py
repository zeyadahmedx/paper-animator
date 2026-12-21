"""3Blue1Brown-style animation of Scaled Dot-Product Attention."""

from __future__ import annotations

import numpy as np
from manim import (
    DOWN,
    GREY_B,
    LEFT,
    RIGHT,
    UP,
    Create,
    FadeIn,
    FadeOut,
    MathTex,
    VGroup,
    Write,
)

from engine import (
    ACCENT_BLUE,
    ACCENT_GOLD,
    ACCENT_GREEN,
    ACCENT_PURPLE,
    ACCENT_TEAL,
    PaperScene,
    fit_to_frame,
    make_arrow,
    make_bypass_arrow,
    make_chip,
    make_equation_box,
    make_matrix_grid,
    make_title_header,
)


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
    cell_w: float = 0.44,
    cell_h: float = 0.44,
) -> VGroup:
    """Pair a shaded matrix grid with a top chip label and bottom dimension tag.

    Submobject index 1 is always the matrix grid itself so callers can align
    dots and arrows to the exact vertical midline of the grid.
    """
    grid = make_matrix_grid(rows, cols, values, color=color, cell_w=cell_w, cell_h=cell_h)
    chip = make_chip(label, color=color, font_size=18).next_to(grid, UP, buff=0.26)
    dim = MathTex(shape_tex, font_size=24, color=GREY_B).next_to(grid, DOWN, buff=0.22)
    return VGroup(chip, grid, dim)


def _align_to_grid_y(block: VGroup, target_x: float, grid_y: float) -> VGroup:
    """Position `block` so its center x is `target_x` and its grid midline is `grid_y`."""
    shift_x = target_x - float(block[1].get_center()[0])
    shift_y = grid_y - float(block[1].get_center()[1])
    block.shift(RIGHT * shift_x + UP * shift_y)
    return block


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

        header = make_title_header(
            "Scaled Dot-Product Attention",
            subtitle="Queries, keys, scaling, softmax, and value blending",
            title_color=ACCENT_BLUE,
            subtitle_color=GREY_B,
            title_font_size=36,
            subtitle_font_size=19,
            underline=True,
        ).to_edge(UP, buff=0.38)
        title_only = header[0]
        header_rule = header[-1]
        subtitle = header[1]

        grid_y = 0.25

        # Beat 1: Project tokens into Q, K, and V matrices
        with self.speak("01_qkv_projection", post_hold=0.35):
            q_block = _labeled_grid(3, 3, q_vals, "Query Q", ACCENT_BLUE, r"n \times d_k")
            k_block = _labeled_grid(3, 3, k_vals, "Key K", ACCENT_GOLD, r"n \times d_k")
            v_block = _labeled_grid(3, 3, v_vals, "Value V", ACCENT_GREEN, r"n \times d_v")

            qkv_row = VGroup(q_block, k_block, v_block).arrange(RIGHT, buff=1.35)
            _align_to_grid_y(q_block, float(q_block[1].get_center()[0]), -0.25)
            _align_to_grid_y(k_block, float(k_block[1].get_center()[0]), -0.25)
            _align_to_grid_y(v_block, float(v_block[1].get_center()[0]), -0.25)
            qkv_row.set_x(0.0)

            self.play(Write(title_only), FadeIn(subtitle), Create(header_rule), run_time=0.9)
            self.play(FadeIn(q_block, shift=UP * 0.14), run_time=0.75)
            self.play(FadeIn(k_block, shift=UP * 0.14), run_time=0.75)
            self.play(FadeIn(v_block, shift=UP * 0.14), run_time=0.75)

        # Beat 2: Compute dot-product scores Q K^T and scale by 1 / sqrt(d_k)
        with self.speak("02_score_scale", post_hold=0.4):
            self.play(FadeOut(v_block), FadeOut(subtitle), run_time=0.45)

            k_t_block = _labeled_grid(
                3, 3, k_vals.T, "Key Kᵀ", ACCENT_GOLD, r"d_k \times n"
            )
            score_block = _labeled_grid(
                3,
                3,
                np.clip(scaled_scores / float(np.max(scaled_scores)), 0.14, 1.0),
                "Scores S",
                ACCENT_PURPLE,
                r"n \times n",
            )

            q_target_x = -3.35
            k_target_x = -0.55
            s_target_x = 3.05

            _align_to_grid_y(k_t_block, k_target_x, grid_y)
            _align_to_grid_y(score_block, s_target_x, grid_y)

            q_move_shift = np.array(
                [q_target_x - float(q_block[1].get_center()[0]), grid_y - float(q_block[1].get_center()[1]), 0.0]
            )

            mul_sym = MathTex(r"\cdot", font_size=46, color=GREY_B).move_to(
                np.array([0.5 * (q_target_x + k_target_x), grid_y, 0.0])
            )
            arrow_to_scores = make_arrow(
                np.array([float(k_t_block[1].get_right()[0]), grid_y, 0.0]),
                np.array([float(score_block[1].get_left()[0]), grid_y, 0.0]),
                color=GREY_B,
                buff=0.35,
                stroke_width=2.2,
                tip_length=0.18,
                tip_width=0.11,
            )

            scale_box = make_equation_box(
                r"S = \frac{QK^\top}{\sqrt{d_k}}",
                label="Scaled dot product",
                color=ACCENT_GOLD,
                font_size=34,
                pad_x=0.65,
                pad_y=0.36,
            ).move_to(DOWN * 2.15)
            scale_chip = make_chip(
                "Keeps gradients stable", color=ACCENT_GOLD, font_size=17
            ).next_to(scale_box, RIGHT, buff=0.55)
            scale_row = VGroup(scale_box, scale_chip)
            fit_to_frame(scale_row, max_width=11.6)
            scale_row.set_x(0.0)

            self.play(
                q_block.animate.shift(q_move_shift),
                FadeOut(k_block),
                FadeIn(k_t_block),
                Write(mul_sym),
                run_time=0.8,
            )
            self.play(
                Create(arrow_to_scores),
                FadeIn(score_block, lag_ratio=0.05),
                run_time=0.95,
            )
            self.play(FadeIn(scale_box, shift=UP * 0.12), FadeIn(scale_chip), run_time=0.85)

        # Beat 3: Softmax normalizes each row into attention weights
        with self.speak("03_softmax_weights", post_hold=0.35):
            norm_weights = np.clip(attn_weights / float(np.max(attn_weights)), 0.16, 1.0)
            weights_block = _labeled_grid(
                3, 3, norm_weights, "Weights A", ACCENT_TEAL, r"n \times n"
            )
            _align_to_grid_y(weights_block, s_target_x, grid_y)

            softmax_box = make_equation_box(
                r"A = \mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)",
                label="Row-wise normalize",
                color=ACCENT_TEAL,
                font_size=30,
                pad_x=0.6,
                pad_y=0.34,
            ).move_to(DOWN * 2.15)
            row_chip = make_chip(
                "Each row sums to 1", color=ACCENT_TEAL, font_size=17
            ).next_to(softmax_box, RIGHT, buff=0.55)
            softmax_row = VGroup(softmax_box, row_chip)
            fit_to_frame(softmax_row, max_width=11.6)
            softmax_row.set_x(0.0)

            self.play(
                FadeOut(score_block),
                FadeIn(weights_block, lag_ratio=0.06),
                FadeOut(scale_box),
                FadeOut(scale_chip),
                run_time=0.75,
            )
            self.play(FadeIn(softmax_box, shift=UP * 0.12), FadeIn(row_chip), run_time=0.85)

        # Beat 4: Multiply weights A by V to produce contextual outputs
        with self.speak("04_weighted_sum", post_hold=0.55):
            self.play(
                FadeOut(q_block),
                FadeOut(k_t_block),
                FadeOut(mul_sym),
                FadeOut(arrow_to_scores),
                FadeOut(softmax_box),
                FadeOut(row_chip),
                run_time=0.5,
            )

            row_y = 0.65
            a_target_x = -3.35
            v_target_x = -0.55
            z_target_x = 3.05

            v_final = _labeled_grid(3, 3, v_vals, "Value V", ACCENT_GREEN, r"n \times d_v")
            out_norm = np.clip(output_vals / float(np.max(output_vals)), 0.16, 1.0)
            out_block = _labeled_grid(
                3, 3, out_norm, "Output Z", ACCENT_BLUE, r"n \times d_v"
            )
            _align_to_grid_y(v_final, v_target_x, row_y)
            _align_to_grid_y(out_block, z_target_x, row_y)

            a_move_shift = np.array(
                [a_target_x - float(weights_block[1].get_center()[0]), row_y - float(weights_block[1].get_center()[1]), 0.0]
            )

            self.play(
                weights_block.animate.shift(a_move_shift),
                FadeIn(v_final),
                run_time=0.75,
            )

            mul_av = MathTex(r"\cdot", font_size=46, color=GREY_B).move_to(
                np.array([0.5 * (a_target_x + v_target_x), row_y, 0.0])
            )
            arrow_to_out = make_arrow(
                np.array([float(v_final[1].get_right()[0]), row_y, 0.0]),
                np.array([float(out_block[1].get_left()[0]), row_y, 0.0]),
                color=GREY_B,
                buff=0.35,
                stroke_width=2.2,
                tip_length=0.18,
                tip_width=0.11,
            )

            y_bus = -1.35
            bypass = make_bypass_arrow(
                x0=v_target_x,
                y0=float(v_final[2].get_bottom()[1]) - 0.14,
                y_bus=y_bus,
                x1=z_target_x,
                y1=float(out_block[2].get_bottom()[1]) - 0.14,
                color=ACCENT_GREEN,
                stroke_width=2.0,
                radius=0.22,
                tip_length=0.16,
                tip_width=0.10,
            )
            # Place label cleanly BELOW the horizontal bus so the arrow stays unobstructed.
            bypass_chip = make_chip(
                "Weighted blend of V", color=ACCENT_GREEN, font_size=16
            ).move_to(np.array([0.5 * (v_target_x + z_target_x), y_bus - 0.42, 0.0]))

            full_eq = make_equation_box(
                r"\mathrm{Attention}(Q,K,V) = "
                r"\mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V",
                label="Scaled Dot-Product Attention",
                color=ACCENT_GOLD,
                font_size=26,
                pad_x=0.6,
                pad_y=0.30,
            ).move_to(DOWN * 2.90)
            fit_to_frame(full_eq, max_width=11.4)

            self.play(
                Write(mul_av),
                Create(arrow_to_out),
                FadeIn(out_block, lag_ratio=0.05),
                run_time=0.9,
            )
            self.play(Create(bypass), run_time=0.75)
            self.play(FadeIn(bypass_chip, shift=DOWN * 0.08), FadeIn(full_eq, shift=UP * 0.10), run_time=0.8)

        self.clear_all()
