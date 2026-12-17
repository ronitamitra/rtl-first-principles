#!/usr/bin/env python3
"""Generate the chapter-4 figures.  Run: python3 tools/figs_ch04.py -> cdc/04-synchronizers/figures/ch04_*.svg

Colours follow chapters 2 and 3: orange = source domain, blue = destination domain.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(4)

SRC, DST = CLK_B, CLK_A
LABEL_X = 138


def box(x, y, w, h, s, color, fill="#fff", size=12, sub=None):
    o = rect(x, y, w, h, fill, color, rx=4)
    o += text(x + w / 2, y + h / 2 + (0 if sub else 4.5), s, size, "middle", color, "bold")
    if sub:
        o += text(x + w / 2, y + h / 2 + 15, sub, 10.5, "middle", MUTED)
    return o


def dff(x, y, w, h, name, color, rst=None):
    """Proper D-flip-flop symbol with D/Q labels, clock triangle, and optional reset tag."""
    o = (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4" '
         f'fill="#ffffff" stroke="{color}" stroke-width="1.6"/>')
    o += text(x + 6, y + 17, "D", 10.5, "start", MUTED)
    o += text(x + w - 6, y + 17, "Q", 10.5, "end", MUTED)
    o += text(x + w / 2, y + h / 2 + 4.5, name, 12, "middle", color, "bold")
    # clock triangle on lower-left edge (centered at y + h - 11)
    cy = y + h - 11
    o += poly([(x, cy - 5), (x + 8, cy), (x, cy + 5)], color, 1.4)
    if rst:
        o += text(x + w / 2, y + h + 13, rst, 10, "middle", MUTED)
    return o


def buf_sym(x, y, color=BAD):
    """Small right-pointing buffer triangle centered vertically at y."""
    pts = f"{x:.1f},{y-9:.1f} {x+16:.1f},{y:.1f} {x:.1f},{y+9:.1f}"
    return f'<polygon points="{pts}" fill="#ffffff" stroke="{color}" stroke-width="1.6"/>'


def badge_num(x, y, n, color=BAD):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="{color}"/>'
            + text(x, y + 4.5, str(n), 12, "middle", "#ffffff", "bold"))


# ---------------------------------------------------------------- 1: measured vs formula
# Numbers from `make -C sim ch04-meta` (1,000,000 cycles at 1 GHz, tau 200 ps, T_W 40 ps).
MEASURED = [
    ("FF1 goes metastable", "data edge inside T_W", 43764, 43806.8, INK),
    ("FF2 samples FF1 unresolved", "2FF failure", 453, 439.9, DST),
    ("FF3 samples FF2 unresolved", "3FF failure", 4, 4.6, OK),
    ("Flop after 0.4 ns of logic", "logic between stages", 3287, 3250.5, BAD),
]


def fig_measured():
    b = []
    x0, x1 = 300, 700
    lo, hi = 0, 5                       # log10 range 1 .. 100,000
    X = lambda v: x0 + (math.log10(max(v, 1)) - lo) / (hi - lo) * (x1 - x0)
    b.append(text(20, 24, "Metastable events in 1,000,000 destination cycles: simulation vs formula", 14, "start", INK, "bold"))
    top = 52
    for k in range(lo, hi + 1):
        b.append(line(X(10 ** k), top - 6, X(10 ** k), top + 4 * 58 - 10, GRID, 1))
        b.append(text(X(10 ** k), top + 4 * 58 + 6, f"{10 ** k:,}", 11, "middle", MUTED))
    for i, (lab, sub, meas, form, col) in enumerate(MEASURED):
        y = top + i * 58
        b.append(text(x0 - 12, y + 14, lab, 12.5, "end", col, "bold"))
        b.append(text(x0 - 12, y + 30, sub, 11, "end", MUTED))
        b.append(rect(x0, y + 2, X(meas) - x0, 26, col, op=0.85, rx=2))
        b.append(line(X(form), y - 3, X(form), y + 33, INK, 2.2, "4 2"))
        b.append(text(max(X(meas), X(form)) + 8, y + 20, f"{meas:,}", 12, "start", INK, "bold"))
    yl = top + 4 * 58 + 26
    b.append(rect(x0, yl - 9, 18, 10, INK, op=0.85) + text(x0 + 24, yl, "measured", 11.5, "start", INK))
    b.append(line(x0 + 110, yl - 12, x0 + 110, yl + 2, INK, 2.2, "4 2")
             + text(x0 + 118, yl, "formula: previous stage × e^(−t_r/τ)", 11.5, "start", INK))
    return svg(760, yl + 16, "".join(b))


# ---------------------------------------------------------------- 2: the rules on one schematic
def fig_rules():
    b = []
    b.append(text(20, 24, "A level synchronizer and the five rules that protect its MTBF", 14, "start", INK, "bold"))

    # Domain panels
    b.append(rect(20, 42, 178, 214, "#fff7ed", SRC, rx=8))
    b.append(text(32, 62, "source domain (clk_src)", 12, "start", SRC, "bold"))
    b.append(rect(228, 42, 512, 214, "#eff6ff", DST, rx=8))
    b.append(text(240, 62, "destination domain (clk_dst)", 12, "start", DST, "bold"))

    # CDC boundary wall
    b.append(line(213, 42, 213, 256, BAD, 1.8, "5 4"))
    b.append(rect(196, 48, 34, 18, "#ffffff", BAD, rx=9))
    b.append(text(213, 61, "CDC", 10, "middle", BAD, "bold"))

    # Shared vertical alignment for all flops: y = 110, h = 58 -> D/Q wire at y = 127, clock pin at y = 157
    fy, fh = 110, 58
    yw = fy + 17     # 127 (horizontal data path)
    yck = fy + fh - 11  # 157 (clock triangle center)

    # Source flop
    b.append(arrow(36, yw, 80, yw, SRC, 1.8))
    b.append(dff(80, fy, 68, fh, "FF_src", SRC, rst="reset = R"))

    # u_cdc_* single dashed container (no double solid border)
    b.append(f'<rect x="262" y="80" width="234" height="122" rx="6" fill="#ffffff" stroke="{DST}" stroke-width="1.5" stroke-dasharray="5 3"/>')
    b.append(text(379, 96, "u_cdc_*  (sync cell or cdc_sync)", 11, "middle", DST, "bold"))

    # FF1 & FF2
    b.append(dff(284, fy, 68, fh, "FF1", DST, rst="reset = R"))
    b.append(dff(406, fy, 68, fh, "FF2", DST, rst="reset = R"))

    # Perfectly horizontal data wires
    b.append(arrow(148, yw, 284, yw, SRC, 2.2))
    b.append(text(176, yw - 10, "wire only", 10.5, "middle", SRC, "bold"))
    b.append(arrow(352, yw, 406, yw, OK, 2.2))

    # Clock trees cleanly routed along bottom of each domain
    b.append(poly([(48, 224), (62, 224), (62, yck), (80, yck)], SRC, 1.6))
    b.append(text(36, 244, "clk_src", 10.5, "start", SRC, "bold"))

    b.append(poly([(256, 224), (270, 224), (270, yck), (284, yck)], DST, 1.6))
    b.append(poly([(270, 224), (392, 224), (392, yck), (406, yck)], DST, 1.6))
    b.append(text(242, 244, "clk_dst", 10.5, "start", DST, "bold"))

    # Fan-out strictly after last stage (FF2)
    b.append(line(474, yw, 554, yw, DST, 2.2))
    b.append(text(522, yw - 8, "q_sync", 10.5, "middle", DST, "bold"))
    b.append(poly([(554, 90), (554, 186)], DST, 2))
    for yy, s in ((90, "FSM A"), (138, "FSM B"), (186, "edge detect")):
        b.append(arrow(554, yy, 608, yy, DST, 1.8))
        b.append(box(608, yy - 17, 110, 34, s, DST))

    # Numbered badges with clean clearance
    b.append(badge_num(114, 92, 1))
    b.append(badge_num(213, 148, 2))
    b.append(badge_num(379, 152, 3))
    b.append(badge_num(554, 214, 4))
    b.append(badge_num(379, 190, 5))

    rules = [
        "1  Leave the source from a flop: removes glitches so f_data equals the real transition rate.",
        "2  Nothing between FF_src and FF1 except wire: no logic, no second source clock.",
        "3  FF1 drives only FF2 through the shortest wire: logic, load or distance eats t_r.",
        "4  Fan out only after the last stage: one synchronizer per signal, never one per consumer.",
        "5  FF1/FF2 reset value matches FF_src (R), or reset release creates a false edge.",
    ]
    for i, r in enumerate(rules):
        b.append(text(26, 282 + i * 20, r, 12, "start", INK))
    return svg(760, 282 + len(rules) * 20 + 6, "".join(b))


# ---------------------------------------------------------------- 3: constraints right vs wrong
def fig_constraints():
    b = []
    b.append(text(20, 24, "Synchronizer timing constraints: bounded and abutted vs a wildcard false path", 14, "start", INK, "bold"))

    # --- Top panel: Correct ---
    b.append(rect(20, 40, 720, 178, "#f0fdf4", OK, rx=8))
    b.append(text(34, 60, "Correct: bound the crossing, and tighten every stage-to-stage path (k → k+1)", 12.5, "start", OK, "bold"))

    fy, fh = 96, 54
    yw = fy + 16
    b.append(dff(44, fy, 64, fh, "FF_src", SRC))

    # Abutted sync cell container
    b.append(f'<rect x="262" y="74" width="336" height="90" rx="6" fill="#ffffff" stroke="{DST}" stroke-width="1.5" stroke-dasharray="5 3"/>')
    b.append(text(430, 89, "u_cdc_*  (abutted, dont_touch, no scan, low-V_T)", 11, "middle", DST, "bold"))
    b.append(dff(280, fy, 62, fh, "FF1", DST))
    b.append(dff(398, fy, 62, fh, "FF2", DST))
    b.append(dff(516, fy, 62, fh, "FF3", DST))
    b.append(box(642, fy + 8, 80, 38, "dst logic", DST))

    # Path A: async crossing (bounded)
    b.append(line(108, yw, 280, yw, SRC, 2.2, "6 4"))
    b.append(arrow(264, yw, 280, yw, SRC, 2.2))
    b.append(text(194, yw - 10, "async crossing", 11, "middle", SRC, "bold"))
    b.append(rect(40, 176, 262, 24, "#fff7ed", SRC, rx=4))
    b.append(text(171, 192, "set_max_delay 0.5 -ignore_clock_latency", 10.5, "middle", SRC, "bold"))

    # Path B: stage-to-stage (tightly timed)
    b.append(arrow(342, yw, 398, yw, OK, 2.4))
    b.append(arrow(460, yw, 516, yw, OK, 2.4))
    b.append(arrow(578, yw, 642, yw, DST, 2))
    b.append(rect(318, 176, 280, 24, "#dcfce7", OK, rx=4))
    b.append(text(458, 192, "set_max_delay 0.4 on every k → k+1, still timed", 10.5, "middle", OK, "bold"))

    # --- Bottom panel: Broken wildcard false path ---
    b.append(rect(20, 232, 720, 148, "#fef2f2", BAD, rx=8))
    b.append(text(34, 252, "Broken: wildcard  set_false_path -to [get_cells *sync*]  wipes out FF1 → FF2", 12.5, "start", BAD, "bold"))

    by, bh = 276, 52
    byw = by + 16
    b.append(dff(44, by, 64, bh, "FF_src", SRC))
    b.append(arrow(108, byw, 166, byw, SRC, 2))
    b.append(dff(166, by, 62, bh, "FF1", DST))

    # Long routed net with buffers inserted between FF1 and FF2
    b.append(line(228, byw, 316, byw, BAD, 2.2, "4 3"))
    b.append(buf_sym(316, byw, BAD))
    b.append(line(332, byw, 428, byw, BAD, 2.2, "4 3"))
    b.append(buf_sym(428, byw, BAD))
    b.append(arrow(444, byw, 526, byw, BAD, 2.2))
    b.append(text(377, byw - 14, "P&amp;R spreads FF1 and FF2 apart and inserts buffers ✕", 11, "middle", BAD, "bold"))

    b.append(dff(526, by, 62, bh, "FF2", DST))
    b.append(arrow(588, byw, 642, byw, DST, 2))
    b.append(box(642, by + 7, 80, 38, "dst logic", DST))

    b.append(text(380, 360, "Every 100 ps of wire/buffer delay between stages at τ = 20 ps cuts MTBF by e⁵ ≈ 150×.", 11.5, "middle", BAD, "bold"))

    return svg(760, 392, "".join(b))


# ---------------------------------------------------------------- 4: reset value mismatch
def fig_reset():
    b = []
    ax = TimeAxis(150, 745, 0, 12)
    y = 60
    b.append(text(20, 24, "Source holds ready = 1 through reset; synchronizer stages reset to 0", 14, "start", INK, "bold"))
    rises = [0.5 + k for k in range(12)]
    for r in rises:
        b.append(edge_mark(ax, r, y + 44, y + 300, color=DST))
    c, _ = clock(ax, 1, 0.5, y + 50, color=DST)
    b.append(row_label(LABEL_X, y, "rst_n_dst", None, DST) + bit(ax, [(3.2, 1)], y, 22, DST))
    b.append(row_label(LABEL_X, y + 50, "clk_dst", None, DST) + c)
    b.append(row_label(LABEL_X, y + 100, "ready", "src flop, reset = 1", SRC) + bit(ax, [], y + 100, 22, SRC, start=1))
    b.append(row_label(LABEL_X, y + 150, "ready_sync", "RESET_VAL = 0", BAD))
    b.append(bit(ax, [(4.55, 1)], y + 150, 22, BAD))
    b.append(row_label(LABEL_X, y + 200, "ready_rise", "edge detect", BAD))
    b.append(bit(ax, [(4.55, 1), (5.55, 0)], y + 200, 22, BAD))
    b.append(row_label(LABEL_X, y + 250, "ready_sync", "RESET_VAL = 1", OK))
    b.append(bit(ax, [], y + 250, 22, OK, start=1))
    b.append(text(ax.x(5.7), y + 213, "false event: no source edge happened ✕", 12, "start", BAD, "bold"))
    b.append(text(ax.x(5.7), y + 263, "no event ✔", 12, "start", OK, "bold"))
    b.append(text(ax.x(3.2), y - 8, "reset released", 11, "middle", DST))
    return svg(760, y + 318, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch04_measured.svg": fig_measured(),
        "ch04_rules.svg": fig_rules(),
        "ch04_constraints.svg": fig_constraints(),
        "ch04_reset.svg": fig_reset(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
