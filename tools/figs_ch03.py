#!/usr/bin/env python3
"""Generate the chapter-3 figures.  Run: python3 tools/figs_ch03.py -> cdc/03-functional-cdc-bugs/figures/ch03_*.svg

Colours follow chapter 2: orange = source domain, blue = destination domain.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(3)

SRC, DST = CLK_B, CLK_A
LABEL_X = 138


def window(ax, t_edge, y0, y1, width=0.35):
    """Amber setup/hold window ending slightly after a destination edge."""
    return rect(ax.x(t_edge - width * 0.7), y0, ax.x(t_edge + width * 0.3) - ax.x(t_edge - width * 0.7), y1 - y0, WINDOW, op=0.6)


def badge(x, y, s, color, anchor="middle"):
    return text(x, y, s, 12, anchor, color, "bold")


# ---------------------------------------------------------------- 1: pulse loss, fast -> slow
def fig_pulse_loss():
    b = []
    ax = TimeAxis(150, 745, 0, 40)
    y = 40
    b.append(text(20, 24, "1-cycle pulse from a 400 MHz domain, sampled by a 100 MHz domain", 14, "start", INK, "bold"))
    dst_edges = [3, 13, 23, 33]
    for e in dst_edges:
        b.append(window(ax, e, y - 6, y + 206, 0.9))
        b.append(edge_mark(ax, e, y - 6, y + 206, color=DST))
    c, _ = clock(ax, 2.5, 0.5, y, color=SRC, w=1.6)
    b.append(row_label(LABEL_X, y, "clk_src", "400 MHz", SRC) + c)
    b.append(row_label(LABEL_X, y + 50, "pulse", "src domain", SRC))
    b.append(bit(ax, [(5.75, 1), (8.25, 0), (20.75, 1), (23.25, 0)], y + 50, 22, SRC))
    c, _ = clock(ax, 10, 3, y + 116, color=DST)
    b.append(row_label(LABEL_X, y + 116, "clk_dst", "100 MHz", DST) + c)
    b.append(row_label(LABEL_X, y + 166, "FF1.Q", "dst domain", DST))
    b.append(bit(ax, [(23.4, 1), (33.4, 0)], y + 166, 22, DST))
    # annotations
    b.append(rect(ax.x(5.75), y + 44, ax.x(8.25) - ax.x(5.75), 34, BAD, op=0.12))
    b.append(badge(ax.x(8), y + 96, "✕ lost: no dst edge inside the pulse", BAD))
    b.append(badge(ax.x(28.5), y + 96, "✔ captured: an edge lands inside", OK))
    b.append(text(ax.x(20), y + 232, "A pulse of 2.5 ns is captured only when a 10 ns-period edge falls inside it: about 1 time in 4.", 12, "middle", INK))
    return svg(760, y + 246, "".join(b))


# ---------------------------------------------------------------- 2: duplication, slow -> fast
def fig_duplication():
    b = []
    ax = TimeAxis(150, 745, 0, 20)
    y = 40
    b.append(text(20, 24, "1-cycle pulse from a 100 MHz domain, used as an event in a 400 MHz domain", 14, "start", INK, "bold"))
    c, _ = clock(ax, 10, 1, y, color=SRC)
    b.append(row_label(LABEL_X, y, "clk_src", "100 MHz", SRC) + c)
    b.append(row_label(LABEL_X, y + 50, "start", "src domain", SRC))
    b.append(bit(ax, [(1.4, 1), (11.4, 0)], y + 50, 22, SRC))
    rises = [1.9 + 2.5 * k for k in range(8)]
    for r in rises:
        b.append(edge_mark(ax, r, y + 92, y + 290, color=DST))
    c, _ = clock(ax, 2.5, 1.9, y + 100, color=DST)
    b.append(row_label(LABEL_X, y + 100, "clk_dst", "400 MHz", DST) + c)
    b.append(row_label(LABEL_X, y + 150, "start_sync", "after 2FF", DST))
    b.append(bit(ax, [(4.6, 1), (14.6, 0)], y + 150, 22, DST))
    b.append(row_label(LABEL_X, y + 200, "count", "level = event", BAD))
    segs, v = [], 0
    counted = [r for r in rises if 4.6 < r <= 14.6]
    t0 = 0.0
    for r in counted:
        segs.append((t0, r + 0.2, str(v), FILL_OLD if v == 0 else "#fecaca"))
        t0, v = r + 0.2, v + 1
    segs.append((t0, 20, str(v), "#fecaca"))
    b.append(bus(ax, segs, y + 200))
    b.append(row_label(LABEL_X, y + 250, "start_edge", "edge detect", OK))
    b.append(bit(ax, [(counted[0] + 0.2, 1), (counted[1] + 0.2, 0)], y + 250, 22, OK))
    b.append(badge(ax.x(19.8), y + 192, "1 request counted 4 times ✕", BAD, "end"))
    b.append(badge(ax.x(19.8), y + 288, "counted once ✔", OK, "end"))
    return svg(760, y + 304, "".join(b))


# ---------------------------------------------------------------- 3: multi-bit skew
def fig_bus_skew():
    b = []
    ax = TimeAxis(150, 745, 0, 8)
    y = 40
    b.append(text(20, 24, "Counter steps 7 → 8 (0111 → 1000); each bit reaches the destination at a different time", 14, "start", INK, "bold"))
    edge = 4.0
    b.append(rect(ax.x(3.2), y - 6, ax.x(4.9) - ax.x(3.2), 300, BAD, op=0.08))
    b.append(window(ax, edge, y - 6, y + 294, 0.35))
    b.append(edge_mark(ax, edge, y - 6, y + 294, color=DST))
    for e in (0.5, 7.5):
        b.append(edge_mark(ax, e, y - 6, y + 294, color=DST))
    c, _ = clock(ax, 3.5, 0.5, y, color=DST)
    b.append(row_label(LABEL_X, y, "clk_dst") + c)
    bits = [("bit 3", 3.5, 0, 1), ("bit 2", 4.9, 1, 0), ("bit 1", 4.5, 1, 0), ("bit 0", 3.2, 1, 0)]
    for i, (name, t, old, new) in enumerate(bits):
        yy = y + 50 + 44 * i
        b.append(row_label(LABEL_X, yy, name, f"arrives {t - 3.0:.1f} ns late"))
        b.append(bit(ax, [(t, new)], yy, 22, SRC, start=old))
        got = new if t < edge else old
        b.append(text(ax.x(edge) + 10, yy + 15, str(got), 13, "start", BAD if got != new else OK, "bold"))
    yb = y + 50 + 44 * 4 + 6
    b.append(row_label(LABEL_X, yb, "bus at dst", "as seen at the pins"))
    b.append(bus(ax, [(0, 3.2, "7 (0111)", FILL_OLD), (3.2, 4.9, "changing", "#fecaca"), (4.9, 8, "8 (1000)", FILL_NEW)], yb))
    b.append(text(ax.x(edge) - 8, y + 264 + 30, "edge samples", 12, "end", DST, "bold"))
    b.append(badge(ax.x(4.0), y + 310, "FF1 captures 1110 = 14, a value the source never held ✕", BAD))
    return svg(760, y + 324, "".join(b))


# ---------------------------------------------------------------- 4: divergence
def fig_divergence():
    b = []
    b.append(text(20, 24, "One signal, two synchronizers: the copies can disagree for a cycle", 14, "start", INK, "bold"))
    # schematic
    b.append(rect(20, 50, 120, 110, "#ffedd5", SRC, rx=6) + text(30, 68, "src domain", 12, "start", SRC, "bold"))
    b.append(rect(40, 88, 60, 44, "#fff", INK, rx=3) + text(70, 115, "go", 12, "middle", INK, "bold"))
    b.append(line(100, 110, 175, 110, SRC, 2))
    b.append(poly([(175, 70), (175, 150)], SRC, 2))
    for yy, blk in ((70, "block A"), (150, "block B")):
        b.append(rect(215, yy - 32, 420, 64, "#dbeafe", DST, rx=6))
        b.append(text(225, yy - 16, blk, 12, "start", DST, "bold"))
        b.append(arrow(175, yy, 280, yy, SRC, 2))
        b.append(rect(280, yy - 18, 110, 36, "#fff", INK, rx=3) + text(335, yy + 5, "2FF sync", 12, "middle"))
        b.append(arrow(390, yy, 490, yy, DST, 2))
        b.append(rect(490, yy - 18, 110, 36, "#fff", INK, rx=3) + text(545, yy + 5, f"FSM {blk[-1]}", 12, "middle"))
    b.append(text(440, 64, "go_a", 12, "middle", DST, "bold") + text(440, 144, "go_b", 12, "middle", DST, "bold"))
    b.append(line(600, 70, 665, 70, MUTED, 1.4, "4 3"))
    b.append(line(665, 70, 665, 150, MUTED, 1.4, "4 3") + line(600, 150, 665, 150, MUTED, 1.4, "4 3"))
    b.append(text(672, 106, "joint", 11, "start", MUTED) + text(672, 120, "protocol", 11, "start", MUTED))
    # waveform
    ax = TimeAxis(150, 745, 0, 20)
    y = 210
    b.append(window(ax, 6.5, y - 6, y + 150, 0.6))
    for e in (4, 6.5, 9, 11.5, 14, 16.5):
        b.append(edge_mark(ax, e, y - 6, y + 176, color=DST))
    c, _ = clock(ax, 2.5, 1.5, y, color=DST)
    b.append(row_label(LABEL_X, y, "clk_dst") + c)
    b.append(row_label(LABEL_X, y + 50, "go", "arrives near an edge", SRC))
    b.append(bit(ax, [(6.3, 1)], y + 50, 22, SRC))
    b.append(row_label(LABEL_X, y + 100, "go_a", "resolved to new", DST))
    b.append(bit(ax, [(9.2, 1)], y + 100, 22, DST))
    b.append(row_label(LABEL_X, y + 150, "go_b", "resolved to old", DST))
    b.append(bit(ax, [(11.7, 1)], y + 150, 22, DST))
    b.append(rect(ax.x(9.2), y + 94, ax.x(11.7) - ax.x(9.2), 84, BAD, op=0.15))
    b.append(badge(ax.x(10.45), y + 196, "1 cycle: FSM A has started, FSM B has not ✕", BAD))
    return svg(760, y + 208, "".join(b))


# ---------------------------------------------------------------- 5: glitch before the crossing
def fig_glitch():
    b = []
    ax = TimeAxis(150, 745, 0, 8)
    y = 40
    b.append(text(20, 24, "busy = a | b crosses without a flop: a falls before b rises", 14, "start", INK, "bold"))
    b.append(edge_mark(ax, 1.0, y - 6, y + 248, color=SRC))
    b.append(window(ax, 3.4, y + 144, y + 248, 0.45))
    b.append(edge_mark(ax, 3.4, y + 144, y + 248, color=DST))
    c, _ = clock(ax, 6, 1.0, y, color=SRC)
    b.append(row_label(LABEL_X, y, "clk_src", None, SRC) + c)
    b.append(row_label(LABEL_X, y + 50, "a", "short route", SRC))
    b.append(bit(ax, [(2.2, 0)], y + 50, 22, SRC, start=1))
    b.append(row_label(LABEL_X, y + 100, "b", "long route", SRC))
    b.append(bit(ax, [(4.4, 1)], y + 100, 22, SRC))
    b.append(row_label(LABEL_X, y + 150, "busy = a | b", "at the sync input", BAD))
    b.append(bit(ax, [(2.2, 0), (4.4, 1)], y + 150, 22, BAD, start=1))
    c, _ = clock(ax, 6, 3.4 - 6, y + 200, color=DST)
    b.append(row_label(LABEL_X, y + 200, "clk_dst") + c)
    b.append(darrow(ax.x(2.2), y + 186, ax.x(4.4), BAD))
    b.append(text(ax.x(3.3), y + 142, "glitch", 12, "middle", BAD, "bold"))
    b.append(badge(ax.x(3.4), y + 266, "dst edge samples busy = 0: \"idle\" ✕", BAD))
    return svg(760, y + 280, "".join(b))


# ---------------------------------------------------------------- 6: multi-clock fan-in
def fig_multiclock_fanin():
    SRC2 = "#7c3aed"  # second source domain
    b = []
    b.append(text(20, 24, "idle = cpu_idle &amp; dma_idle: two source clocks merge before one synchronizer", 14, "start", INK, "bold"))

    def box(x, y, w, s, color):
        return rect(x, y - 16, w, 32, "#fff", color, rx=3) + text(x + w / 2, y + 4.5, s, 12, "middle", color, "bold")

    # broken: the AND gate is fed by two domains
    b.append(badge(20, 52, "Broken ✕", BAD, "start"))
    b.append(box(40, 76, 90, "cpu_idle", SRC) + box(40, 120, 90, "dma_idle", SRC2))
    b.append(poly([(130, 76), (230, 76), (230, 90)], SRC) + poly([(130, 120), (230, 120), (230, 106)], SRC2))
    b.append(arrow(230, 90, 270, 90, SRC, 2) + arrow(230, 106, 270, 106, SRC2, 2))
    b.append(box(270, 98, 60, "AND", BAD))
    b.append(arrow(330, 98, 560, 98, BAD, 2) + text(445, 90, "idle (no owner clock)", 12, "middle", BAD, "bold"))
    b.append(box(560, 98, 110, "2FF clk_pmu", DST))
    # fixed: everything is in clk_dma before the crossing
    b.append(badge(20, 162, "Fixed ✔", OK, "start"))
    b.append(box(40, 186, 90, "cpu_idle", SRC) + arrow(130, 186, 160, 186, SRC, 2))
    b.append(box(160, 186, 110, "2FF clk_dma", SRC2) + box(160, 230, 110, "dma_idle", SRC2))
    b.append(poly([(270, 186), (300, 186), (300, 200)], SRC2) + poly([(270, 230), (300, 230), (300, 216)], SRC2))
    b.append(arrow(300, 200, 330, 200, SRC2, 2) + arrow(300, 216, 330, 216, SRC2, 2))
    b.append(box(330, 208, 60, "AND", SRC2) + arrow(390, 208, 415, 208, SRC2, 2))
    b.append(box(415, 208, 105, "flop clk_dma", SRC2) + arrow(520, 208, 560, 208, SRC2, 2))
    b.append(box(560, 208, 110, "2FF clk_pmu", DST))
    # waveform of the broken structure
    ax = TimeAxis(150, 745, 0, 12)
    y = 276
    t_cpu, t_dma, e = 5.2, 6.6, 6.0
    b.append(window(ax, e, y + 194, y + 298, 0.4))
    b.append(edge_mark(ax, e, y + 194, y + 298, color=DST))
    c, _ = clock(ax, 3, 2.0, y, color=SRC)
    b.append(row_label(LABEL_X, y, "clk_cpu", None, SRC) + c)
    b.append(row_label(LABEL_X, y + 50, "cpu_idle", None, SRC) + bit(ax, [(t_cpu, 1)], y + 50, 22, SRC))
    c, _ = clock(ax, 4.2, 2.2, y + 100, color=SRC2)
    b.append(row_label(LABEL_X, y + 100, "clk_dma", None, SRC2) + c)
    b.append(row_label(LABEL_X, y + 150, "dma_idle", None, SRC2) + bit(ax, [(t_dma, 0)], y + 150, 22, SRC2, start=1))
    b.append(row_label(LABEL_X, y + 200, "idle", "at the sync input", BAD))
    b.append(bit(ax, [(t_cpu, 1), (t_dma, 0)], y + 200, 22, BAD))
    b.append(text(ax.x(t_dma) + 10, y + 212, "runt pulse: any width, set by edge offset", 12, "start", BAD, "bold"))
    c, _ = clock(ax, 8, e, y + 250, color=DST)
    b.append(row_label(LABEL_X, y + 250, "clk_pmu", None, DST) + c)
    b.append(badge(ax.x(e), y + 316, "PMU edge samples idle = 1 while the DMA is starting ✕", BAD))
    return svg(760, y + 330, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch03_pulse_loss.svg": fig_pulse_loss(),
        "ch03_duplication.svg": fig_duplication(),
        "ch03_bus_skew.svg": fig_bus_skew(),
        "ch03_divergence.svg": fig_divergence(),
        "ch03_glitch.svg": fig_glitch(),
        "ch03_multiclock_fanin.svg": fig_multiclock_fanin(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
