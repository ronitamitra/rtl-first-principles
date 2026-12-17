#!/usr/bin/env python3
"""Generate the chapter-5 figures.  Run: python3 tools/figs_ch05.py -> cdc/05-single-bit/figures/ch05_*.svg

Each figure is a gate-level schematic (flops and gates, dashed domain boundary) over its waveform,
in the style of Cummings, SNUG 2008: Fig 8-10 (fast pulse, marginal pulse, stretched pulse),
Fig 11 (acknowledge feedback) and Fig 18-20 (toggle pulse generation).
Colours follow chapters 2-4: orange = source domain, blue = destination domain.
Timings are those of tb_cdc_single_bit.sv: 400 MHz DMA, 100 MHz CPU.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(5)

SRC, DST = CLK_B, CLK_A
SRC_TINT, DST_TINT = "#fff7ed", "#eff6ff"
LABEL_X = 138


def window(ax, t_edge, y0, y1, width=0.8):
    """Amber setup/hold window around a destination edge."""
    return rect(ax.x(t_edge - width * 0.7), y0, ax.x(t_edge + width * 0.3) - ax.x(t_edge - width * 0.7),
                y1 - y0, WINDOW, op=0.6)


def badge(x, y, s, color, anchor="middle", size=12):
    return text(x, y, s, size, anchor, color, "bold")


def region(x0, y0, x1, y1, tint, color, label):
    return rect(x0, y0, x1 - x0, y1 - y0, tint, color, rx=6) + text(x1 - 8, y1 - 8, label, 11, "end", color, "bold")


def net(x, y, s, color, anchor="start"):
    return text(x, y, s, 11, anchor, color, "bold")


def num(x, y, n):
    """Numbered crossing marker."""
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#fff" stroke="{BAD}" stroke-width="1.6"/>'
            + text(x, y + 4, str(n), 11, "middle", BAD, "bold"))


def hump(ax, t, y, h, color=BAD):
    """FF1 starts to move at an edge, then falls back: a sample that did not form."""
    x0, x1 = ax.x(t), ax.x(t + 1.4)
    return (f'<path d="M{x0:.1f},{y+h:.1f} C{x0+4:.1f},{y+h*0.2:.1f} {x1-8:.1f},{y+h*0.3:.1f} {x1:.1f},{y+h:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="2"/>')


def sync2(x, y, clk, color, names=("FF1", "FF2")):
    """Two abutted destination flops, D at (x, y+20), Q of the second at (x+146, y+20)."""
    return (flop(x, y, names[0], clk, color) + wire([(x + 56, y + 20), (x + 90, y + 20)], color)
            + flop(x + 90, y, names[1], clk, color))


# ---------------------------------------------------------------- 1: slow -> fast, edge detect
def fig_edge_detect():
    b = []
    b.append(text(20, 22, "Slow to fast: synchronize the level, then turn its rising edge into one pulse", 14, "start", INK, "bold"))
    b.append(region(20, 32, 165, 240, SRC_TINT, SRC, "clk_cpu, 100 MHz"))
    b.append(region(185, 32, 740, 240, DST_TINT, DST, "clk_dma, 400 MHz"))
    b.append(boundary(175, 32, 240, marks=[76]))
    b.append(wire([(36, 76), (60, 76)], SRC) + flop(60, 56, "start", "clk_cpu", SRC))
    b.append(wire([(116, 76), (210, 76)], SRC))
    b.append(sync2(210, 56, "clk_dma", DST))
    b.append(wire([(356, 76), (560, 76)], DST) + net(370, 70, "start_s", DST) + dot(400, 76, DST))
    b.append(wire([(400, 76), (400, 166), (440, 166)], DST) + flop(440, 146, "start_q", "clk_dma", DST))
    b.append(wire([(496, 166), (530, 166), (530, 96), (552, 96)], DST))
    b.append(and_gate(560, 66, DST, inv_lower=True))
    b.append(wire([(600, 86), (650, 86)], OK) + net(656, 90, "start_p", OK))
    b.append(text(580, 130, "start_s AND NOT start_q", 11, "middle", MUTED))

    ax = TimeAxis(150, 745, 0, 24)
    y = 270
    for r in [1.9 + 2.5 * k for k in range(10)]:
        b.append(edge_mark(ax, r, y + 42, y + 236, color=DST))
    c, _ = clock(ax, 10, 1, y, color=SRC)
    b.append(row_label(LABEL_X, y, "clk_cpu", "100 MHz", SRC) + c)
    b.append(row_label(LABEL_X, y + 44, "start", "src flop", SRC) + bit(ax, [(1.4, 1), (11.4, 0)], y + 44, 22, SRC))
    c, _ = clock(ax, 2.5, 1.9, y + 92, color=DST)
    b.append(row_label(LABEL_X, y + 92, "clk_dma", "400 MHz", DST) + c)
    b.append(row_label(LABEL_X, y + 136, "start_s", "FF2.Q", DST) + bit(ax, [(4.5, 1), (14.5, 0)], y + 136, 22, DST))
    b.append(row_label(LABEL_X, y + 180, "start_q", "1 cycle later", DST) + bit(ax, [(7.0, 1), (17.0, 0)], y + 180, 22, DST))
    b.append(row_label(LABEL_X, y + 224, "start_p", "AND output", OK) + bit(ax, [(4.5, 1), (7.0, 0)], y + 224, 22, OK))
    b.append(badge(ax.x(12), y + 262, "start_s is high for 4 cycles; start_p marks the request once ✔", OK))
    return svg(760, y + 276, "".join(b))


# ---------------------------------------------------------------- 2: stretched pulse width
def fig_width_rule():
    b = []
    b.append(text(20, 22, "Fast to slow, stretched pulse: a DMA pulse sampled by the 100 MHz CPU, worst-case alignment", 14, "start", INK, "bold"))
    b.append(region(20, 32, 175, 166, SRC_TINT, SRC, "clk_dma, 400 MHz"))
    b.append(region(195, 32, 480, 166, DST_TINT, DST, "clk_cpu, 100 MHz"))
    b.append(boundary(185, 32, 166, marks=[76]))
    b.append(wire([(36, 76), (70, 76)], SRC) + flop(70, 56, "done", "clk_dma", SRC))
    b.append(wire([(126, 76), (220, 76)], SRC) + sync2(220, 56, "clk_cpu", DST))
    b.append(wire([(366, 76), (420, 76)], DST) + net(372, 70, "done_s", DST))
    b.append(text(500, 64, "The DMA holds done for K cycles.", 12, "start", INK))
    b.append(text(500, 82, "No acknowledge comes back: the width", 12, "start", INK))
    b.append(text(500, 98, "alone must make FF1 sample it.", 12, "start", INK))

    ax = TimeAxis(150, 560, 0, 28)
    y = 200
    for e in (5, 15, 25):
        b.append(window(ax, e, y - 6, y + 266))
        b.append(edge_mark(ax, e, y - 6, y + 266, color=DST))
    c, _ = clock(ax, 10, 5, y, h=20, color=DST)
    b.append(row_label(LABEL_X, y - 2, "clk_cpu", "T = 10 ns", DST) + c)
    cases = [
        ("0.5 T = 5 ns", [(6.5, 1), (11.5, 0)], [], [], BAD,
         "✕ no edge inside the pulse", "lost"),
        ("1.0 T = 10 ns", [(4.9, 1), (14.9, 0)], [5, 15], [], BAD,
         "✕ setup missed, then hold missed", "FF1 never forms a 1: can be lost"),
        ("1.5 T = 15 ns", [(4.9, 1), (19.9, 0)], [5], [(15.1, 1), (25.1, 0)], OK,
         "✔ the 15 ns edge sees a steady 1", "always captured"),
    ]
    for i, (lab, pulse, humps, ff1, col, note, sub) in enumerate(cases):
        yy = y + 40 + 80 * i
        b.append(row_label(LABEL_X, yy - 3, "done", lab, SRC) + bit(ax, pulse, yy, 18, SRC))
        b.append(row_label(LABEL_X, yy + 33, "FF1.Q", None, DST) + bit(ax, ff1, yy + 36, 18, DST))
        for t in humps:
            b.append(hump(ax, t, yy + 36, 18))
        b.append(text(575, yy + 14, note, 12, "start", col, "bold") + text(575, yy + 30, sub, 11, "start", MUTED))
    b.append(text(410, y + 290, "The pulse must outlast one CPU period plus the sampling window; "
                  "1.5 T (three CPU edges) adds margin for jitter and skew.", 12, "middle", INK))
    return svg(840, y + 304, "".join(b))


# ---------------------------------------------------------------- 3: toggle synchronizer
def fig_toggle_sync():
    b = []
    b.append(text(20, 22, "Fast to slow, toggle synchronizer: each event flips a level, an XOR restores the pulse", 14, "start", INK, "bold"))
    b.append(region(14, 32, 262, 240, SRC_TINT, SRC, "clk_dma, 400 MHz"))
    b.append(region(282, 32, 746, 240, DST_TINT, DST, "clk_cpu, 100 MHz"))
    b.append(boundary(272, 32, 240, marks=[76]))
    b.append(wire([(24, 66), (84, 66)], SRC) + net(24, 60, "pulse_s", SRC))
    b.append(xor_gate(80, 56, SRC) + wire([(120, 76), (150, 76)], SRC))
    b.append(flop(150, 56, "tog_s", "clk_dma", SRC))
    b.append(wire([(206, 76), (300, 76)], SRC) + dot(230, 76, SRC))
    b.append(wire([(230, 76), (230, 156), (56, 156), (56, 86), (84, 86)], SRC))
    b.append(sync2(300, 56, "clk_cpu", DST))
    b.append(wire([(446, 76), (624, 76)], DST) + net(458, 70, "tog_d", DST) + dot(490, 76, DST))
    b.append(wire([(490, 76), (490, 166), (520, 166)], DST) + flop(520, 146, "tog_d_q", "clk_cpu", DST))
    b.append(wire([(576, 166), (600, 166), (600, 96), (624, 96)], DST))
    b.append(xor_gate(620, 66, DST) + wire([(660, 86), (690, 86)], OK) + net(694, 90, "pulse_d", OK))
    b.append(text(640, 130, "tog_d XOR tog_d_q", 11, "middle", MUTED))

    ax = TimeAxis(150, 745, 0, 60)
    y = 274
    for e in (3, 13, 23, 33, 43, 53):
        b.append(window(ax, e, y + 128, y + 268, 1.6))
        b.append(edge_mark(ax, e, y + 128, y + 268, color=DST))
    c, _ = clock(ax, 2.5, 0, y, color=SRC, w=1.4)
    b.append(row_label(LABEL_X, y, "clk_dma", "400 MHz", SRC) + c)
    b.append(row_label(LABEL_X, y + 44, "pulse_s", "1 cycle per event", SRC))
    b.append(bit(ax, [(5, 1), (7.5, 0), (22.5, 1), (25, 0), (42.5, 1), (45, 0), (47.5, 1), (50, 0)], y + 44, 22, SRC))
    b.append(row_label(LABEL_X, y + 88, "tog_s", "flips per event", SRC))
    b.append(bit(ax, [(7.5, 1), (25, 0), (45, 1), (50, 0)], y + 88, 22, SRC))
    c, _ = clock(ax, 10, 3, y + 136, color=DST)
    b.append(row_label(LABEL_X, y + 136, "clk_cpu", "100 MHz", DST) + c)
    b.append(row_label(LABEL_X, y + 180, "tog_d", "FF2.Q", DST) + bit(ax, [(23, 1), (43, 0)], y + 180, 22, DST))
    b.append(row_label(LABEL_X, y + 224, "pulse_d", "XOR output", OK))
    b.append(bit(ax, [(23, 1), (33, 0), (43, 1), (53, 0)], y + 224, 22, OK))
    b.append(rect(ax.x(45), y + 82, ax.x(50) - ax.x(45), 34, BAD, op=0.15))
    b.append(badge(ax.x(6.25), y + 40, "event A", SRC) + badge(ax.x(23.75), y + 40, "event B", SRC))
    b.append(badge(ax.x(28), y + 262, "A ✔", OK) + badge(ax.x(48), y + 262, "B ✔", OK))
    b.append(badge(ax.x(47.5), y + 40, "2 events 5 ns apart", BAD))
    b.append(badge(ax.x(30), y + 290, "tog_s is 1 for only 5 ns, between two clk_cpu edges: both events vanish ✕", BAD))
    return svg(760, y + 304, "".join(b))


# ---------------------------------------------------------------- 4: req/ack handshake
def fig_handshake():
    b = []
    b.append(text(20, 22, "Fast to slow, 4-phase req/ack handshake: the acknowledge returns through its own synchronizer", 14, "start", INK, "bold"))
    b.append(region(10, 30, 370, 330, SRC_TINT, SRC, "clk_dma, 400 MHz (source)"))
    b.append(region(390, 30, 810, 330, DST_TINT, DST, "clk_cpu, 100 MHz (destination)"))
    b.append(boundary(380, 30, 330, marks=[70, 310]))
    # source: req_s next = ~ack_s & (req_s | send_s)
    b.append(wire([(20, 50), (74, 50)], SRC) + net(20, 44, "send_s", SRC))
    b.append(or_gate(70, 40, SRC) + wire([(110, 60), (130, 60)], SRC))
    b.append(and_gate(130, 50, SRC, inv_lower=True) + wire([(170, 70), (190, 70)], SRC))
    b.append(flop(190, 50, "req_s", "clk_dma", SRC))
    b.append(wire([(246, 70), (400, 70)], SRC) + dot(270, 70, SRC) + net(300, 64, "req_s", SRC))
    b.append(wire([(270, 70), (270, 170), (294, 170)], SRC) + dot(270, 140, SRC))
    b.append(wire([(270, 140), (60, 140), (60, 70), (74, 70)], SRC))
    b.append(or_gate(290, 160, SRC) + wire([(330, 180), (366, 180)], SRC) + net(330, 216, "busy_s", SRC))
    # source: ack synchronizer
    b.append(sync2(80, 230, "clk_dma", SRC, names=("ack1", "ack2")))
    b.append(wire([(226, 250), (250, 250), (250, 160), (118, 160), (118, 80), (122, 80)], SRC) + net(232, 244, "ack_s", SRC))
    b.append(dot(250, 190, SRC) + wire([(250, 190), (294, 190)], SRC))
    # destination: req synchronizer, ack flop, pulse
    b.append(sync2(400, 50, "clk_cpu", DST, names=("req1", "req2")))
    b.append(wire([(546, 70), (600, 70)], DST) + dot(570, 70, DST) + net(552, 64, "req_d", DST))
    b.append(flop(600, 50, "ack_d", "clk_cpu", DST))
    b.append(wire([(570, 70), (570, 160), (710, 160)], DST))
    b.append(wire([(656, 70), (680, 70), (680, 310), (50, 310), (50, 250), (80, 250)], DST) + dot(680, 180, DST))
    b.append(wire([(680, 180), (702, 180)], DST) + and_gate(710, 150, DST, inv_lower=True))
    b.append(wire([(750, 170), (790, 170)], OK) + net(752, 162, "pulse_d", OK))
    b.append(net(560, 304, "ack_d", DST))
    b.append(text(410, 352, "Source logic:  req_s next = NOT ack_s AND (req_s OR send_s),   busy_s = req_s OR ack_s", 11, "middle", MUTED))

    ax = TimeAxis(150, 745, 0, 64)
    dst_edges = [3 + 10 * k for k in range(7)]

    def group(y, title, rows, marks):
        o = [text(20, y - 8, title, 13, "start", INK, "bold")]
        for e in dst_edges:
            o.append(edge_mark(ax, e, y, y + 40 * len(rows) - 14, color=DST))
        for i, (name, ch, col) in enumerate(rows):
            yy = y + 40 * i
            o.append(row_label(LABEL_X, yy - 3, name, None, col))
            o.append(bit(ax, ch, yy, 18, col))
        for (t, r, n) in marks:
            o.append(num(ax.x(t) + 11, y + 40 * r - 6, n))
        return "".join(o)

    y = 392
    c, _ = clock(ax, 2.5, 0, y, h=18, color=SRC, w=1.3)
    b.append(row_label(LABEL_X, y - 3, "clk_dma", "400 MHz", SRC) + c)
    c, _ = clock(ax, 10, 3, y + 36, h=18, color=DST)
    b.append(row_label(LABEL_X, y + 33, "clk_cpu", "100 MHz", DST) + c)

    y4 = y + 104
    b.append(group(y4, "4-phase: 4 crossings per event", [
        ("req_s", [(1, 1), (30, 0)], SRC),
        ("req_d", [(13, 1), (43, 0)], DST),
        ("ack_d", [(23, 1), (53, 0)], DST),
        ("ack_s", [(27.5, 1), (57.5, 0)], SRC),
        ("busy_s", [(1, 1), (57.5, 0)], SRC),
        ("pulse_d", [(13, 1), (23, 0)], OK),
    ], [(13, 1, 1), (27.5, 3, 2), (43, 1, 3), (57.5, 3, 4)]))
    b.append(badge(ax.x(56.5), y4 + 40 * 4 - 6, "next send at 60 ns", SRC, "end"))

    y2 = y4 + 40 * 6 + 36
    b.append(group(y2, "2-phase: 2 crossings per event (req_s toggles; busy_s and pulse_d become XORs)", [
        ("req_s", [(1, 1), (30, 0)], SRC),
        ("req_d", [(13, 1), (43, 0)], DST),
        ("ack_d", [(23, 1), (53, 0)], DST),
        ("ack_s", [(27.5, 1), (57.5, 0)], SRC),
        ("busy_s", [(1, 1), (27.5, 0), (30, 1), (57.5, 0)], SRC),
        ("pulse_d", [(13, 1), (23, 0), (43, 1), (53, 0)], OK),
    ], [(13, 1, 1), (27.5, 3, 2), (43, 1, 1), (57.5, 3, 2)]))
    b.append(badge(ax.x(32), y2 + 40 * 6 + 4, "Same wires, but every change is an event: two events in the time 4-phase sends one", OK))
    return svg(820, y2 + 40 * 6 + 18, "".join(b))


# ---------------------------------------------------------------- 5: decision flow
def fig_decision():
    b = []
    b.append(text(20, 22, "Picking a single-bit structure: each one meets the 1.5-period rule in a different way", 14, "start", INK, "bold"))

    def q(x, y, w, lines):
        o = rect(x, y, w, 22 + 16 * (len(lines) - 1) + 14, "#f9fafb", INK, rx=8)
        for i, s in enumerate(lines):
            o += text(x + w / 2, y + 22 + 16 * i, s, 12, "middle", INK, "bold")
        return o

    def leaf(x, y, w, title, how):
        o = rect(x, y, w, 50, "#f0fdf4", OK, rx=8)
        o += text(x + w / 2, y + 21, title, 12, "middle", OK, "bold")
        o += text(x + w / 2, y + 39, how, 11, "middle", MUTED)
        return o

    def lab(x, y, s):
        return text(x, y, s, 11, "start", MUTED, "bold")

    QW, LX, LW = 250, 400, 340
    rows = [
        (40, ["Level or event?"], "level", "cdc_sync (chapter 4)", "the level is held: the rule is met by itself"),
        (120, ["Destination at least 1.5×", "faster at every corner?"], "yes", "cdc_sync + edge detector (§5.2)",
         "the slow source holds each value long enough"),
        (216, ["Slowest destination clock known,", "and events far apart?"], "yes", "stretched pulse (§5.3) or toggle (§5.4)",
         "you meet the rule with width or spacing"),
        (312, ["Events can come", "back to back?"], "no", "req/ack handshake (§5.5)",
         "request held until the acknowledge returns"),
    ]
    for i, (y, lines, ylab, title, how) in enumerate(rows):
        h = 22 + 16 * (len(lines) - 1) + 14
        b.append(q(20, y, QW, lines))
        b.append(arrow(20 + QW, y + h / 2, LX, y + h / 2, INK) + lab(20 + QW + 10, y + h / 2 - 6, ylab))
        b.append(leaf(LX, y + h / 2 - 25, LW, title, how))
        if i < len(rows) - 1:
            ny = rows[i + 1][0]
            b.append(arrow(20 + QW / 2, y + h, 20 + QW / 2, ny, INK))
            b.append(lab(20 + QW / 2 + 8, (y + h + ny) / 2 + 4, "event" if i == 0 else "no"))
    y, h = 312, 52
    b.append(arrow(20 + QW / 2, y + h, 20 + QW / 2, y + h + 40, INK) + lab(20 + QW / 2 + 8, y + h + 24, "yes"))
    b.append(leaf(20, y + h + 40, QW, "Gray count or FIFO (ch 6, 7)", "events are stored, not sampled"))
    return svg(760, y + h + 104, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch05_edge_detect.svg": fig_edge_detect(),
        "ch05_width_rule.svg": fig_width_rule(),
        "ch05_toggle_sync.svg": fig_toggle_sync(),
        "ch05_handshake.svg": fig_handshake(),
        "ch05_decision.svg": fig_decision(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
