#!/usr/bin/env python3
"""Generate the chapter-6 figures.  Run: python3 tools/figs_ch06.py -> cdc/06-multi-bit/figures/ch06_*.svg

Gate-level schematic over the waveform, in the style of Cummings, SNUG 2008, section 5:
Fig 12-15 (consolidation), Fig 18-22 (MCP formulation with toggle enable and acknowledge),
Fig 23 (binary vs Gray sampled mid-change). Multi-bit nets are thick, with a width slash.
Colours follow chapters 2-5: orange = source domain, blue = destination domain.
Timings are those of tb_cdc_multi_bit.sv: 400 MHz DMA, 100 MHz CPU.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(6)
from figs_ch05 import SRC, DST, SRC_TINT, DST_TINT, LABEL_X, window, badge, region, net, sync2  # noqa: E402

DATA_FILL = "#dbeafe"


def dbit(ax, changes, y, h, color, start=0, t_end=None):
    """Dashed single-bit trace: the alternative (best-case) timing."""
    t_end = ax.t1 if t_end is None else t_end
    yy = lambda l: y if l else y + h
    cur, pts = start, [(ax.x(ax.t0), yy(start))]
    for t, lvl in changes:
        pts += [(ax.x(t), yy(cur)), (ax.x(t), yy(lvl))]
        cur = lvl
    pts.append((ax.x(t_end), yy(cur)))
    return poly(pts, color, 1.6, dash="5 4")


def edge_detect(x, y, color, out_name, out_color):
    """FF2.Q enters at (x, y+20): dot, delay flop below, AND with inverted lower input.
    Output at (x+150, y+30)."""
    o = wire([(x, y + 20), (x + 110, y + 20)], color) + dot(x + 14, y + 20, color)
    o += wire([(x + 14, y + 20), (x + 14, y + 70), (x + 24, y + 70)], color)
    o += flop(x + 24, y + 50, "", "", color)
    o += wire([(x + 80, y + 70), (x + 96, y + 70), (x + 96, y + 40), (x + 102, y + 40)], color)
    o += and_gate(x + 110, y + 10, color, inv_lower=True)
    o += wire([(x + 150, y + 30), (x + 170, y + 30)], out_color) + net(x + 154, y + 24, out_name, out_color)
    return o


# ---------------------------------------------------------------- 1: consolidation
def fig_consolidate():
    b = [text(20, 22, "Two controls the destination needs together: cross one signal, not two", 14, "start", INK, "bold")]
    # problem
    b.append(text(20, 52, "Problem: ld and en crossed separately, each with its own edge detector (chapter 5)", 12, "start", BAD, "bold"))
    b.append(region(20, 62, 150, 370, SRC_TINT, SRC, "clk_cpu"))
    b.append(region(170, 62, 800, 370, DST_TINT, DST, "clk_dma, 400 MHz"))
    b.append(boundary(160, 62, 370, marks=[100, 245]))
    rows = [(80, "ld", "ld_p"), (225, "en", "en_p")]
    for y0, name, pn in rows:
        b.append(wire([(30, y0 + 20), (60, y0 + 20)], SRC) + flop(60, y0, name, "clk_cpu", SRC))
        b.append(wire([(116, y0 + 20), (190, y0 + 20)], SRC) + sync2(190, y0, "clk_dma", DST))
        b.append(edge_detect(336, y0, DST, pn, DST))
    b.append(wire([(506, 110), (560, 110), (560, 170), (600, 170)], DST))
    b.append(wire([(506, 255), (560, 255), (560, 190), (600, 190)], DST))
    b.append(and_gate(600, 160, DST) + wire([(640, 180), (690, 180)], BAD) + net(696, 184, "load ✕", BAD))
    b.append(text(700, 214, "ld_p AND en_p", 11, "middle", MUTED))
    # fix
    b.append(text(20, 402, "Fix: AND the two controls in the source and cross the result once", 12, "start", OK, "bold"))
    b.append(region(20, 412, 190, 560, SRC_TINT, SRC, "clk_cpu"))
    b.append(region(210, 412, 800, 560, DST_TINT, DST, "clk_dma, 400 MHz"))
    b.append(boundary(200, 412, 560, marks=[450]))
    b.append(net(26, 434, "ld", SRC) + net(26, 476, "en", SRC))
    b.append(wire([(26, 440), (56, 440)], SRC) + wire([(26, 460), (56, 460)], SRC))
    b.append(and_gate(56, 430, SRC) + wire([(96, 450), (110, 450)], SRC) + flop(110, 430, "ld_en", "clk_cpu", SRC))
    b.append(wire([(166, 450), (230, 450)], SRC) + sync2(230, 430, "clk_dma", DST))
    b.append(edge_detect(376, 430, DST, "", OK))
    b.append(wire([(526, 460), (560, 460)], OK) + net(530, 452, "load", OK) + dot(560, 460, OK))
    b.append(wire([(560, 460), (600, 460)], OK) + flop(600, 440, "load2", "clk_dma", OK))
    b.append(wire([(656, 460), (680, 460)], OK))
    b.append(text(686, 456, "second enable,", 11, "start", MUTED) + text(686, 470, "regenerated", 11, "start", MUTED))

    ax = TimeAxis(150, 790, 0, 13)
    y = 600
    edges = [1.9 + 2.5 * k for k in range(5)]
    b.append(window(ax, 1.9, y + 36, y + 300, 0.5))
    for e in edges:
        b.append(edge_mark(ax, e, y + 36, y + 300, color=DST))
    c, _ = clock(ax, 10, 1.75 - 10, y, color=SRC, w=1.4)
    b.append(row_label(LABEL_X, y, "clk_cpu", "100 MHz", SRC) + c)
    c, _ = clock(ax, 2.5, 1.9, y + 44, color=DST)
    b.append(row_label(LABEL_X, y + 44, "clk_dma", "400 MHz", DST) + c)
    b.append(row_label(LABEL_X, y + 88, "ld, en", "change together", SRC) + bit(ax, [(1.85, 1), (11.85, 0)], y + 88, 22, SRC))
    b.append(row_label(LABEL_X, y + 132, "ld_p", None, DST) + bit(ax, [(4.4, 1), (6.9, 0)], y + 132, 22, DST))
    b.append(row_label(LABEL_X, y + 176, "en_p", "FF1 missed 1.9 ns", DST) + bit(ax, [(6.9, 1), (9.4, 0)], y + 176, 22, DST))
    b.append(row_label(LABEL_X, y + 220, "load", "problem", BAD) + bit(ax, [], y + 220, 22, BAD))
    b.append(row_label(LABEL_X, y + 264, "load", "fix", OK) + bit(ax, [(4.4, 1), (6.9, 0)], y + 264, 22, OK))
    b.append(dbit(ax, [(6.9, 1), (9.4, 0)], y + 264, 22, OK))
    b.append(badge(ax.x(10.5), y + 214, "pulses never overlap: no load ✕", BAD))
    b.append(badge(ax.x(10.5), y + 258, "one load, at 4.4 or 6.9 ns ✔", OK))
    b.append(text(ax.x(1.9), y + 322, "ld and en change inside the window of the 1.9 ns edge: ld is caught, en waits one cycle",
                  12, "start", INK))
    return svg(820, y + 336, "".join(b))


# ---------------------------------------------------------------- 1b: encoded command
def fig_encoded():
    b = [text(20, 22, "Encoded command crossed bit by bit: read (01) to write (10) can decode as flush (11) for one cycle", 14, "start", INK, "bold")]
    b.append(region(14, 32, 160, 262, SRC_TINT, SRC, "clk_cpu"))
    b.append(region(180, 32, 780, 262, DST_TINT, DST, "clk_dma, 400 MHz"))
    b.append(boundary(170, 32, 262, marks=[80, 180]))
    for y0, name in ((60, "cmd[1]"), (160, "cmd[0]")):
        b.append(wire([(24, y0 + 20), (60, y0 + 20)], SRC) + flop(60, y0, name, "clk_cpu", SRC))
        b.append(wire([(116, y0 + 20), (200, y0 + 20)], SRC) + sync2(200, y0, "clk_dma", DST))
    b.append(wire([(346, 80), (420, 80), (420, 120), (480, 120)], DST) + net(352, 74, "cmd_d[1]", DST))
    b.append(wire([(346, 180), (420, 180), (420, 140), (480, 140)], DST) + net(352, 174, "cmd_d[0]", DST))
    b.append(and_gate(480, 110, DST) + wire([(520, 130), (560, 130)], BAD) + net(566, 134, "flush = cmd_d[1] AND cmd_d[0]", BAD))
    b.append(text(600, 160, "00 idle · 01 read · 10 write · 11 flush", 11, "middle", MUTED))

    ax = TimeAxis(150, 770, 0, 13)
    y = 300
    for e in [1.9 + 2.5 * k for k in range(5)]:
        b.append(edge_mark(ax, e, y + 36, y + 210, color=DST))
    b.append(window(ax, 1.9, y + 36, y + 210, 0.5))
    c, _ = clock(ax, 2.5, 1.9, y, color=DST)
    b.append(row_label(LABEL_X, y, "clk_dma", "400 MHz", DST) + c)
    b.append(row_label(LABEL_X, y + 44, "cmd", "CPU flops", SRC))
    b.append(bus(ax, [(0, 1.85, "01 read", FILL_OLD), (1.85, 13, "10 write", FILL_NEW)], y + 44))
    b.append(row_label(LABEL_X, y + 88, "cmd_d[1]", "caught at 1.9 ns", DST) + bit(ax, [(4.4, 1)], y + 88, 22, DST))
    b.append(row_label(LABEL_X, y + 132, "cmd_d[0]", "falls one cycle later", DST) + bit(ax, [(6.9, 0)], y + 132, 22, DST, start=1))
    b.append(row_label(LABEL_X, y + 176, "flush", "decoded", BAD) + bit(ax, [(4.4, 1), (6.9, 0)], y + 176, 22, BAD))
    b.append(badge(ax.x(10), y + 192, "a command the CPU never sent ✕", BAD))
    return svg(790, y + 224, "".join(b))


# ---------------------------------------------------------------- 2: held bus, synchronized enable
def fig_held_bus():
    b = [text(20, 22, "Held bus with a synchronized enable: only the toggle crosses, the word waits at a recirculating mux", 14, "start", INK, "bold")]
    b.append(region(14, 32, 300, 300, SRC_TINT, SRC, "clk_dma, 400 MHz"))
    b.append(region(320, 32, 856, 300, DST_TINT, DST, "clk_cpu, 100 MHz"))
    b.append(boundary(310, 32, 300, marks=[82, 180]))
    # source: data register and toggle
    b.append(bus_wire([(24, 82), (80, 82)], SRC, "32") + net(24, 74, "word", SRC))
    b.append(flop(80, 62, "data_q", "clk_dma", SRC))
    b.append(net(22, 164, "send", SRC) + wire([(22, 170), (84, 170)], SRC))
    b.append(xor_gate(80, 160, SRC) + wire([(120, 180), (150, 180)], SRC) + flop(150, 160, "tog_s", "clk_dma", SRC))
    b.append(wire([(206, 180), (340, 180)], SRC) + dot(230, 180, SRC))
    b.append(wire([(230, 180), (230, 266), (60, 266), (60, 190), (84, 190)], SRC))
    # destination
    b.append(bus_wire([(136, 82), (660, 82), (660, 94), (700, 94)], SRC, "32", at=0))
    b.append(sync2(340, 160, "clk_cpu", DST))
    b.append(wire([(486, 180), (624, 180)], DST) + net(492, 174, "tog_d", DST) + dot(510, 180, DST))
    b.append(wire([(510, 180), (510, 230), (530, 230)], DST) + flop(530, 210, "", "clk_cpu", DST))
    b.append(wire([(586, 230), (604, 230), (604, 200), (624, 200)], DST))
    b.append(xor_gate(620, 170, DST) + wire([(660, 190), (714, 190), (714, 107)], DST) + net(670, 206, "load", DST))
    b.append(mux(700, 52, DST))
    b.append(bus_wire([(728, 82), (750, 82)], DST) + flop(750, 62, "data_d", "clk_cpu", DST))
    b.append(bus_wire([(806, 82), (846, 82)], DST) + dot(822, 82, DST))
    b.append(bus_wire([(822, 82), (822, 44), (688, 44), (688, 70), (700, 70)], DST))
    b.append(text(560, 130, "load = 0: data_d recirculates", 11, "middle", MUTED))

    ax = TimeAxis(150, 846, 0, 60)
    y = 336
    for e in (3, 13, 23, 33, 43, 53):
        b.append(edge_mark(ax, e, y + 36, y + 250, color=DST))
    b.append(window(ax, 3, y + 36, y + 250, 1.2))
    c, _ = clock(ax, 10, 3, y, color=DST)
    b.append(row_label(LABEL_X, y, "clk_cpu", "T = 10 ns", DST) + c)
    b.append(row_label(LABEL_X, y + 44, "data_q", "source", SRC))
    b.append(rect(ax.x(23), y + 40, ax.x(33) - ax.x(23), 30, OK, op=0.18))
    b.append(bus(ax, [(0, 0.5, "", FILL_OLD), (0.5, 50.5, "W0", FILL_NEW), (50.5, 60, "W1", FILL_OLD)], y + 44))
    b.append(row_label(LABEL_X, y + 88, "tog_s", "1 cycle after data_q", SRC) + bit(ax, [(2.98, 1)], y + 88, 22, SRC))
    b.append(row_label(LABEL_X, y + 132, "tog_d", "FF2.Q", DST) + bit(ax, [(23, 1)], y + 132, 22, DST))
    b.append(dbit(ax, [(13, 1)], y + 132, 22, DST))
    b.append(row_label(LABEL_X, y + 176, "load", "XOR output", DST) + bit(ax, [(23, 1), (33, 0)], y + 176, 22, DST))
    b.append(dbit(ax, [(13, 1), (23, 0)], y + 176, 22, DST))
    b.append(row_label(LABEL_X, y + 220, "data_d", None, DST))
    b.append(bus(ax, [(0, 33, "old", FILL_OLD), (33, 60, "W0", FILL_NEW)], y + 220))
    b.append(badge(ax.x(23), y + 82, "earliest load", OK) + badge(ax.x(33), y + 82, "latest load", OK))
    b.append(text(ax.x(30), y + 276, "Dashed: FF1 catches tog_s at 3 ns, load at 23 ns (N·T after tog_s). "
                  "Solid: 3 ns is inside the window, load at 33 ns ((N+1)·T).", 12, "middle", INK))
    b.append(text(ax.x(30), y + 294, "data_q must arrive before the earliest load and stay put past the latest. "
                  "At 50 MHz the latest load is at 63 ns, after W1 replaced W0.", 12, "middle", INK))
    return svg(870, y + 308, "".join(b))


# ---------------------------------------------------------------- 3: MCP with acknowledge
def fig_mcp():
    b = [text(20, 22, "MCP with acknowledge: a 2-phase req/ack (chapter 5) guards a held 32-bit word", 14, "start", INK, "bold")]
    b.append(region(14, 32, 386, 372, SRC_TINT, SRC, "clk_dma, 400 MHz (source)"))
    b.append(region(406, 32, 870, 372, DST_TINT, DST, "clk_cpu, 100 MHz (destination)"))
    b.append(boundary(396, 32, 372, marks=[82, 140, 346]))
    # source data path
    b.append(bus_wire([(24, 94), (90, 94)], SRC, "32") + net(24, 86, "data_s", SRC))
    b.append(mux(90, 52, SRC) + bus_wire([(118, 82), (140, 82)], SRC) + flop(140, 62, "data_hold", "clk_dma", SRC))
    b.append(bus_wire([(196, 82), (660, 82), (660, 94), (700, 94)], SRC, "32", at=0) + dot(214, 82, SRC))
    b.append(bus_wire([(214, 82), (214, 44), (78, 44), (78, 70), (90, 70)], SRC))
    # source control: load_s = send_s & ready_s; req_s toggles on load_s
    b.append(net(20, 148, "send_s", SRC) + net(20, 190, "ready_s", SRC))
    b.append(wire([(20, 154), (60, 154)], SRC) + wire([(20, 174), (60, 174)], SRC))
    b.append(and_gate(60, 144, SRC) + wire([(100, 164), (104, 164), (104, 107)], SRC) + dot(104, 164, SRC))
    b.append(wire([(104, 164), (104, 170), (154, 170)], SRC))
    b.append(xor_gate(150, 160, SRC) + wire([(190, 180), (210, 180)], SRC))
    b.append(flop(210, 160, "req_s", "clk_dma", SRC))
    b.append(wire([(266, 180), (296, 180), (296, 140), (420, 140)], SRC) + dot(296, 180, SRC))
    b.append(wire([(296, 180), (296, 250), (140, 250), (140, 190), (154, 190)], SRC) + dot(296, 250, SRC))
    b.append(wire([(296, 250), (296, 266), (326, 266)], SRC))
    # source: ack synchronizer and ready
    b.append(sync2(100, 266, "clk_dma", SRC, names=("ack1", "ack2")))
    b.append(wire([(246, 286), (300, 286), (300, 286), (326, 286)], SRC) + net(250, 280, "ack_s", SRC))
    b.append(xor_gate(322, 256, SRC) + bubble(370, 276, SRC) + net(328, 312, "ready_s", SRC))
    # destination
    b.append(sync2(420, 120, "clk_cpu", DST, names=("req1", "req2")))
    b.append(wire([(566, 140), (710, 140), (710, 190), (724, 190)], DST) + net(572, 134, "req_d", DST) + dot(590, 140, DST))
    b.append(wire([(590, 140), (590, 230), (610, 230)], DST) + flop(610, 210, "ack_d", "clk_cpu", DST))
    b.append(wire([(666, 230), (690, 230), (690, 210), (724, 210)], DST) + dot(690, 230, DST))
    b.append(xor_gate(720, 180, DST) + wire([(760, 200), (790, 200), (790, 124), (714, 124), (714, 107)], DST))
    b.append(net(768, 220, "pulse_d", DST))
    b.append(wire([(690, 230), (690, 346), (60, 346), (60, 286), (100, 286)], DST) + net(600, 340, "ack_d", DST))
    b.append(mux(700, 52, DST) + bus_wire([(728, 82), (750, 82)], DST) + flop(750, 62, "data_d", "clk_cpu", DST))
    b.append(bus_wire([(806, 82), (860, 82)], DST) + dot(826, 82, DST))
    b.append(bus_wire([(826, 82), (826, 44), (688, 44), (688, 70), (700, 70)], DST))

    ax = TimeAxis(150, 860, 0, 64)
    y = 412
    c, _ = clock(ax, 2.5, 0, y, h=18, color=SRC, w=1.2)
    b.append(row_label(LABEL_X, y - 3, "clk_dma", "400 MHz", SRC) + c)
    c, _ = clock(ax, 10, 3, y + 34, h=18, color=DST)
    b.append(row_label(LABEL_X, y + 31, "clk_cpu", "100 MHz", DST) + c)
    rows_y = y + 76
    for e in (3, 13, 23, 33, 43, 53, 63):
        b.append(edge_mark(ax, e, rows_y - 6, rows_y + 36 * 8 + 16, color=DST))
    rows = [
        ("send_s", lambda yy: bit(ax, [(0.01, 1), (2.5, 0), (27.5, 1), (30.0, 0)], yy, 18, SRC)),
        ("data_hold", lambda yy: bus(ax, [(0, 2.5, "", FILL_OLD), (2.5, 30.0, "W0", FILL_NEW), (30.0, 64, "W1", DATA_FILL)], yy, 20)),
        ("req_s", lambda yy: bit(ax, [(2.5, 1), (30.0, 0)], yy, 18, SRC)),
        ("req_d", lambda yy: bit(ax, [(13, 1), (43, 0)], yy, 18, DST)),
        ("ack_d", lambda yy: bit(ax, [(23, 1), (53, 0)], yy, 18, DST)),
        ("pulse_d", lambda yy: bit(ax, [(13, 1), (23, 0), (43, 1), (53, 0)], yy, 18, DST)),
        ("data_d", lambda yy: bus(ax, [(0, 23, "old", FILL_OLD), (23, 53, "W0", FILL_NEW), (53, 64, "W1", DATA_FILL)], yy, 20)),
        ("ack_s", lambda yy: bit(ax, [(27.5, 1), (57.5, 0)], yy, 18, SRC)),
        ("ready_s", lambda yy: bit(ax, [(2.5, 0), (27.5, 1), (30.0, 0), (57.5, 1)], yy, 18, SRC, start=1)),
    ]
    for i, (name, fn) in enumerate(rows):
        yy = rows_y + 36 * i
        col = DST if name in ("req_d", "ack_d", "pulse_d", "data_d") else SRC
        b.append(row_label(LABEL_X, yy - 3, name, None, col) + fn(yy))
    b.append(badge(ax.x(23), rows_y - 12, "load W0", OK) + badge(ax.x(53), rows_y - 12, "load W1", OK))
    yb = rows_y + 36 * 9 + 8
    b.append(text(ax.x(32), yb, "data_hold changes only after ack_s returns, and ack_d rose on the load edge: "
                  "no load can see a changing word.", 12, "middle", INK))
    b.append(text(ax.x(32), yb + 18, "One word per round trip: about 3 CPU cycles (30 ns) here, for any clock ratio.",
                  12, "middle", OK, "bold"))
    return svg(880, yb + 30, "".join(b))


# ---------------------------------------------------------------- 4: Gray code
def fig_gray():
    b = [text(20, 22, "Gray code: one bit changes per step, so a sample taken mid-change is the old or the new count", 14, "start", INK, "bold")]
    b.append(region(14, 32, 400, 176, SRC_TINT, SRC, "clk_dma, 400 MHz"))
    b.append(region(420, 32, 800, 176, DST_TINT, DST, "clk_cpu, 100 MHz"))
    b.append(boundary(410, 32, 176, marks=[80]))
    b.append(f'<circle cx="45" cy="80" r="11" fill="#fff" stroke="{SRC}" stroke-width="1.6"/>' + text(45, 84, "+1", 11, "middle", SRC, "bold"))
    b.append(bus_wire([(56, 80), (70, 80)], SRC) + flop(70, 60, "cnt", "clk_dma", SRC))
    b.append(bus_wire([(126, 80), (165, 80)], SRC, "8") + dot(150, 80, SRC))
    b.append(bus_wire([(150, 80), (150, 150), (24, 150), (24, 80), (34, 80)], SRC))
    b.append(bus_wire([(165, 80), (165, 70), (184, 70)], SRC) + bus_wire([(165, 80), (165, 90), (184, 90)], SRC))
    b.append(text(186, 112, "b ^ (b>>1)", 10, "start", MUTED))
    b.append(xor_gate(180, 60, SRC) + bus_wire([(220, 80), (250, 80)], SRC) + flop(250, 60, "gray_s", "clk_dma", SRC))
    b.append(bus_wire([(306, 80), (440, 80)], SRC, "8"))
    b.append(sync2(440, 60, "clk_cpu", DST, names=("FF1 ×8", "FF2 ×8")))
    b.append(bus_wire([(586, 80), (620, 80), (620, 70), (644, 70)], DST) + bus_wire([(620, 80), (620, 90), (644, 90)], DST))
    b.append(xor_gate(640, 60, DST) + text(646, 112, "^(g >> i)", 10, "start", MUTED))
    b.append(bus_wire([(680, 80), (730, 80)], DST, "8") + net(736, 84, "bin_d", DST))

    ax = TimeAxis(150, 520, 0, 20)
    y0 = 262

    def block(y, title, src_name, segs, bits, note, sub1, sub2, col):
        o = [text(20, y - 10, title, 13, "start", col, "bold")]
        o.append(window(ax, 10, y + 30, y + 44 + 34 * len(bits) - 8, 1.0))
        o.append(edge_mark(ax, 10, y + 30, y + 44 + 34 * len(bits) - 8, color=DST))
        o.append(row_label(LABEL_X, y, src_name, "source", SRC) + bus(ax, segs, y, 20))
        for i, (name, old, new) in enumerate(bits):
            yy = y + 44 + 34 * i
            o.append(row_label(LABEL_X, yy - 3, name, None, DST))
            if old == new:
                o.append(bit(ax, [], yy, 18, INK, start=old))
            else:
                o.append(meta(ax, 10, 12.5, yy, 18, start_level=old))
        o.append(text(540, y + 66, note, 12, "start", col, "bold")
                 + text(540, y + 84, sub1, 12, "start", MUTED)
                 + text(540, y + 100, sub2, 12, "start", MUTED))
        return "".join(o)

    b.append(block(y0, "Binary 7 → 8: four bits change", "cnt",
                   [(0, 9.95, "0111 = 7", FILL_OLD), (9.95, 20, "1000 = 8", FILL_NEW)],
                   [("FF1 b3", 0, 1), ("FF1 b2", 1, 0), ("FF1 b1", 1, 0), ("FF1 b0", 1, 0)],
                   "✕ each bit resolves on its own", "FF1 can hold any of 16 values,", "for example 1111 = 15", BAD))
    y1 = y0 + 44 + 34 * 4 + 40
    b.append(block(y1, "Gray 7 → 8: one bit changes", "gray_s",
                   [(0, 9.95, "0100 = 7", FILL_OLD), (9.95, 20, "1100 = 8", FILL_NEW)],
                   [("FF1 g3", 0, 1), ("FF1 g2", 1, 1), ("FF1 g1", 0, 0), ("FF1 g0", 0, 0)],
                   "✔ only g3 is in doubt", "FF1 holds 0100 (7) or 1100 (8):", "both are real counts", OK))
    c, _ = clock(ax, 10, 0, y0 - 62, h=18, color=DST)
    b.append(row_label(LABEL_X, y0 - 65, "clk_cpu", None, DST) + c)
    return svg(820, y1 + 44 + 34 * 4 + 10, "".join(b))


# ---------------------------------------------------------------- 5: quasi-static configuration
def fig_quasi_static():
    b = [text(20, 22, "Quasi-static configuration: software holds the bus still while the block runs", 14, "start", INK, "bold")]
    b.append(region(14, 32, 300, 256, SRC_TINT, SRC, "clk_cpu, 100 MHz"))
    b.append(region(320, 32, 806, 256, DST_TINT, DST, "clk_dma, 400 MHz"))
    b.append(boundary(310, 32, 256, marks=[70, 170]))
    b.append(bus_wire([(24, 70), (100, 70)], SRC) + net(24, 62, "CPU write", SRC))
    b.append(flop(100, 50, "cfg_len", "clk_cpu", SRC) + bus_wire([(156, 70), (620, 70)], SRC, "16"))
    b.append(text(470, 98, "no synchronizer: stable by protocol", 11, "middle", MUTED))
    b.append(wire([(24, 170), (100, 170)], SRC) + net(24, 162, "CPU write", SRC))
    b.append(flop(100, 150, "en", "clk_cpu", SRC) + wire([(156, 170), (360, 170)], SRC))
    b.append(sync2(360, 150, "clk_dma", DST) + wire([(506, 170), (620, 170)], DST) + net(520, 164, "en_d", DST))
    b.append(rect(620, 50, 160, 140, "#fff", DST, rx=6))
    b.append(text(700, 100, "DMA engine", 13, "middle", DST, "bold"))
    b.append(text(700, 118, "uses cfg_len only", 11, "middle", MUTED) + text(700, 132, "while en_d = 1", 11, "middle", MUTED))
    b.append(wire([(700, 190), (700, 226), (530, 226)], DST) + net(536, 220, "idle_d → cdc_sync → CPU", DST))

    ax = TimeAxis(150, 800, 0, 120)
    y = 300
    b.append(row_label(LABEL_X, y, "cfg_len", "CPU domain", SRC))
    b.append(rect(ax.x(0), y - 4, ax.x(30) - ax.x(0), 30, OK, op=0.16))
    b.append(rect(ax.x(30), y - 4, ax.x(96) - ax.x(30), 30, BAD, op=0.12))
    b.append(rect(ax.x(96), y - 4, ax.x(120) - ax.x(96), 30, OK, op=0.16))
    b.append(bus(ax, [(0, 10, "old", FILL_OLD), (10, 104, "64", FILL_NEW), (104, 120, "128", DATA_FILL)], y))
    b.append(row_label(LABEL_X, y + 44, "en", "CPU domain", SRC) + bit(ax, [(30, 1), (80, 0)], y + 44, 22, SRC))
    b.append(row_label(LABEL_X, y + 88, "en_d", "DMA domain", DST) + bit(ax, [(36, 1), (86, 0)], y + 88, 22, DST))
    b.append(row_label(LABEL_X, y + 132, "idle seen", "by the CPU", SRC) + bit(ax, [(44, 0), (96, 1)], y + 132, 22, SRC, start=1))
    b.append(badge(ax.x(15), y - 10, "may change", OK) + badge(ax.x(63), y - 10, "frozen: en set until idle seen", BAD))
    b.append(badge(ax.x(108), y - 10, "may change", OK))
    b.append(text(ax.x(60), y + 184, "Write cfg_len, then set en. To change it: clear en, wait until the DMA reports idle, then write.",
                  12, "middle", INK))
    return svg(820, y + 198, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch06_consolidate.svg": fig_consolidate(),
        "ch06_encoded.svg": fig_encoded(),
        "ch06_held_bus.svg": fig_held_bus(),
        "ch06_mcp.svg": fig_mcp(),
        "ch06_gray.svg": fig_gray(),
        "ch06_quasi_static.svg": fig_quasi_static(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
