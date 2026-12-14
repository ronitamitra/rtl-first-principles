#!/usr/bin/env python3
"""Generate the chapter-4 figures.  Run: python3 tools/figs_ch04.py -> cdc/figures/ch04_*.svg

Colours follow chapters 2 and 3: orange = source domain, blue = destination domain.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403

SRC, DST = CLK_B, CLK_A
LABEL_X = 138


def box(x, y, w, h, s, color, fill="#fff", size=12, sub=None):
    o = rect(x, y, w, h, fill, color, rx=4)
    o += text(x + w / 2, y + h / 2 + (0 if sub else 4.5), s, size, "middle", color, "bold")
    if sub:
        o += text(x + w / 2, y + h / 2 + 15, sub, 10.5, "middle", MUTED)
    return o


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
        b.append(text(X(meas) + 8, y + 20, f"{meas:,}", 12, "start", INK, "bold"))
    yl = top + 4 * 58 + 26
    b.append(rect(x0, yl - 9, 18, 10, INK, op=0.85) + text(x0 + 24, yl, "measured", 11.5, "start", INK))
    b.append(line(x0 + 110, yl - 12, x0 + 110, yl + 2, INK, 2.2, "4 2")
             + text(x0 + 118, yl, "formula: previous stage × e^(−t_r/τ)", 11.5, "start", INK))
    return svg(760, yl + 16, "".join(b))


# ---------------------------------------------------------------- 2: the rules on one schematic
def fig_rules():
    b = []
    b.append(text(20, 24, "A level synchronizer and the rules that keep its MTBF", 14, "start", INK, "bold"))
    # domains
    b.append(rect(20, 44, 190, 196, "#fff7ed", SRC, rx=8) + text(32, 64, "source domain", 12, "start", SRC, "bold"))
    b.append(rect(230, 44, 510, 196, "#eff6ff", DST, rx=8) + text(242, 64, "destination domain", 12, "start", DST, "bold"))
    # source flop
    b.append(box(60, 110, 80, 50, "FF_src", SRC, sub="reset = R"))
    # sync cell
    b.append(rect(268, 92, 236, 86, "#ffffff", DST, rx=6))
    b.append('<rect x="268" y="92" width="236" height="86" rx="6" fill="none" stroke="%s" stroke-width="1.5" stroke-dasharray="5 3"/>' % DST)
    b.append(text(386, 108, "u_cdc_* (sync cell or cdc_sync)", 11, "middle", DST, "bold"))
    b.append(box(286, 118, 80, 46, "FF1", DST, sub="reset = R"))
    b.append(box(406, 118, 80, 46, "FF2", DST, sub="reset = R"))
    b.append(arrow(140, 135, 286, 141, SRC, 2))
    b.append(arrow(366, 141, 406, 141, DST, 2))
    # fan-out after last stage
    for yy, s in ((92, "FSM A"), (141, "FSM B"), (190, "edge detect")):
        b.append(box(612, yy - 18, 104, 36, s, DST))
    b.append(line(486, 141, 560, 141, DST, 2))
    b.append(poly([(560, 92), (560, 190)], DST, 2))
    for yy in (92, 141, 190):
        b.append(arrow(560, yy, 612, yy, DST, 2))
    # numbered rules
    b.append(badge_num(100, 92, 1))
    b.append(badge_num(212, 122, 2))
    b.append(badge_num(386, 122, 3))
    b.append(badge_num(560, 220, 4))
    b.append(badge_num(326, 196, 5))
    rules = [
        "1  Leave the source from a flop: no glitches, f_data = real transition rate.",
        "2  Nothing between FF_src and FF1 except wire (no logic, no second source clock).",
        "3  FF1 drives only FF2, through a short wire: logic, extra load or distance eats t_r.",
        "4  Fan out only after the last stage: one synchronizer per signal, never one per consumer.",
        "5  FF1/FF2 reset value = the source flop's reset value R, or a false edge leaves reset.",
    ]
    for i, r in enumerate(rules):
        b.append(text(30, 270 + i * 20, r, 12, "start", INK))
    return svg(760, 270 + len(rules) * 20 + 6, "".join(b))


# ---------------------------------------------------------------- 3: reset value mismatch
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
        "ch04_reset.svg": fig_reset(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
