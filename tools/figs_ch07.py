#!/usr/bin/env python3
"""Generate the chapter-7 figures.  Run: python3 tools/figs_ch07.py -> cdc/07-async-fifo/figures/ch07_*.svg

Asynchronous FIFO in the style of Cummings' SNUG 2002 FIFO paper (style #1): RAM, binary and Gray
pointer registers, one synchronizer per pointer bit, flags computed in Gray.
Colours follow chapters 2-6: orange = write (source) domain, blue = read (destination) domain.
Timings are those of tb_cdc_async_fifo.sv: 400 MHz DMA writer, 100 MHz CPU reader.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(7)
from figs_ch05 import SRC, DST, SRC_TINT, DST_TINT, LABEL_X, window, badge, region, net, sync2  # noqa: E402

W_CLR, R_CLR = SRC, DST


def block(x, y, w, h, label, color, sub=None):
    o = rect(x, y, w, h, "#fff", color, rx=4) + text(x + w / 2, y + h / 2 + (0 if sub else 4), label, 12, "middle", color, "bold")
    if sub:
        o += text(x + w / 2, y + h / 2 + 15, sub, 10, "middle", MUTED)
    return o


# ---------------------------------------------------------------- 0: ring buffer
def fig_ring():
    b = [text(20, 22, "A FIFO is a RAM used as a ring: write at wptr, read at rptr, both wrap to slot 0", 14, "start", INK, "bold")]
    x0, cw, y, h = 60, 86, 70, 46
    words = {2: "W0", 3: "W1", 4: "W2", 5: "W3", 6: "W4"}
    for i in range(8):
        fill = FILL_NEW if i in words else "#fff"
        b.append(rect(x0 + i * cw, y, cw, h, fill, MUTED))
        b.append(text(x0 + i * cw + cw / 2, y + 28, words.get(i, ""), 13, "middle", INK, "bold"))
        b.append(text(x0 + i * cw + cw / 2, y - 8, f"slot {i}", 11, "middle", MUTED))
    cx = lambda i: x0 + i * cw + cw / 2
    b.append(arrow(cx(2), y + h + 40, cx(2), y + h + 4, R_CLR, 2) + text(cx(2), y + h + 56, "rptr = 2", 12, "middle", R_CLR, "bold"))
    b.append(text(cx(2), y + h + 72, "oldest word, read next", 11, "middle", MUTED))
    b.append(arrow(cx(7), y + h + 40, cx(7), y + h + 4, W_CLR, 2) + text(cx(7), y + h + 56, "wptr = 7", 12, "middle", W_CLR, "bold"))
    b.append(text(cx(7), y + h + 72, "next free slot", 11, "middle", MUTED))
    # wrap arrow from slot 7 back to slot 0, over the top
    xr, xl = x0 + 8 * cw, x0
    b.append(poly([(xr, y + h / 2), (xr + 20, y + h / 2), (xr + 20, y - 26), (xl - 20, y - 26), (xl - 20, y + h / 2)], MUTED, 1.6, dash="5 4"))
    b.append(arrow(xl - 20, y + h / 2, xl - 2, y + h / 2, MUTED, 1.6))
    b.append(text((xr + xl) / 2, y - 32, "after slot 7 each pointer wraps to slot 0", 11, "middle", MUTED))
    b.append(text(x0, y + h + 108, "5 words stored = wptr − rptr. Empty when the pointers meet after a read; "
                  "full when they meet after a write.", 12, "start", INK))
    return svg(820, y + h + 124, "".join(b))


# ---------------------------------------------------------------- 1: architecture
def fig_block():
    b = [text(20, 22, "Asynchronous FIFO: the data stays in the RAM; only the Gray pointers cross, one synchronizer per bit",
              14, "start", INK, "bold")]
    b.append(region(14, 36, 500, 560, SRC_TINT, W_CLR, "write domain, clk_w"))
    b.append(region(520, 36, 986, 560, DST_TINT, R_CLR, "read domain, clk_r"))
    b.append(boundary(517, 36, 560, marks=[95, 160, 290, 520]))

    # RAM
    b.append(block(360, 52, 120, 96, "RAM 16 × 32", W_CLR, "written on clk_w"))
    b.append(bus_wire([(24, 70), (360, 70)], W_CLR, "32") + net(28, 62, "wr_data", W_CLR))
    b.append(bus_wire([(480, 95), (960, 95)], R_CLR, "32", at=0) + net(830, 87, "rd_data", R_CLR))
    b.append(text(700, 115, "no synchronizer: read only after the pointer says it was written", 11, "middle", MUTED))

    # write pointer: +1, wbin, B->G, wgray
    b.append(block(40, 190, 44, 40, "+1", W_CLR) + text(62, 244, "if wr_ok", 10, "middle", MUTED))
    b.append(wire([(84, 210), (110, 210)], W_CLR) + dot(96, 210, W_CLR))
    b.append(flop(110, 190, "wbin", "clk_w", W_CLR))
    b.append(wire([(166, 210), (330, 210), (330, 130), (360, 130)], W_CLR) + dot(186, 210, W_CLR))
    b.append(net(300, 124, "waddr", W_CLR))
    b.append(wire([(186, 210), (186, 172), (28, 172), (28, 210), (40, 210)], W_CLR))
    b.append(wire([(96, 210), (96, 290), (110, 290)], W_CLR) + net(60, 304, "wbin_nx", W_CLR))
    b.append(block(110, 275, 50, 30, "B→G", W_CLR))
    b.append(wire([(160, 290), (190, 290)], W_CLR) + dot(174, 290, W_CLR))
    b.append(flop(190, 270, "wgray", "clk_w", W_CLR))
    b.append(wire([(246, 290), (540, 290)], W_CLR) + net(260, 284, "wgray", W_CLR))

    # wgray -> read domain sync -> empty compare
    b.append(sync2(540, 270, "clk_r", R_CLR))
    b.append(wire([(686, 290), (750, 290)], R_CLR) + net(692, 284, "wgray_r", R_CLR))
    b.append(block(750, 278, 50, 44, "=", R_CLR))
    b.append(wire([(800, 300), (826, 300)], R_CLR) + flop(826, 280, "empty_r", "clk_r", R_CLR))
    b.append(wire([(882, 300), (905, 300)], R_CLR) + net(910, 304, "empty_r", R_CLR))

    # read pointer: +1, rbin, B->G, rgray
    b.append(block(560, 370, 44, 40, "+1", R_CLR) + text(582, 424, "if rd_ok", 10, "middle", MUTED))
    b.append(wire([(604, 390), (630, 390)], R_CLR) + dot(616, 390, R_CLR))
    b.append(flop(630, 370, "rbin", "clk_r", R_CLR))
    b.append(wire([(686, 390), (700, 390), (700, 440), (548, 440), (548, 390), (560, 390)], R_CLR) + dot(700, 390, R_CLR))
    b.append(wire([(700, 390), (972, 390), (972, 160), (460, 160), (460, 148)], R_CLR) + net(860, 154, "raddr = rbin", R_CLR))
    b.append(wire([(616, 390), (616, 480), (630, 480)], R_CLR) + net(560, 494, "rbin_nx", R_CLR))
    b.append(block(630, 465, 50, 30, "B→G", R_CLR))
    b.append(wire([(680, 480), (760, 480)], R_CLR) + dot(712, 480, R_CLR))
    b.append(wire([(712, 480), (712, 310), (750, 310)], R_CLR) + net(716, 340, "rgray_nx", R_CLR))
    b.append(flop(760, 460, "rgray", "clk_r", R_CLR))
    b.append(wire([(816, 480), (840, 480), (840, 520), (130, 520), (130, 410), (150, 410)], R_CLR))
    b.append(net(700, 514, "rgray", R_CLR))

    # rgray -> write domain sync -> full compare
    b.append(sync2(150, 390, "clk_w", W_CLR))
    b.append(wire([(296, 410), (356, 410)], W_CLR) + net(300, 404, "rgray_w", W_CLR))
    b.append(wire([(174, 290), (174, 366), (342, 366), (342, 430), (356, 430)], W_CLR) + net(262, 360, "wgray_nx", W_CLR))
    b.append(block(356, 398, 60, 44, "full?", W_CLR))
    b.append(wire([(416, 420), (432, 420)], W_CLR) + flop(432, 400, "full_w", "clk_w", W_CLR))
    b.append(text(386, 462, "top 2 bits differ,", 10, "middle", MUTED) + text(386, 474, "rest equal", 10, "middle", MUTED))
    b.append(text(500, 586, "Each synchronizer sits in, and is clocked by, the domain that reads it. "
                  "Each flag compares a local pointer with a late copy of the other.", 12, "middle", INK))
    return svg(1000, 600, "".join(b))


# ---------------------------------------------------------------- 2: pointer codes
def fig_pointers():
    b = [text(20, 22, "Depth 4, 3-bit pointers: the extra bit separates full from empty", 14, "start", INK, "bold")]
    gray = ["000", "001", "011", "010", "110", "111", "101", "100"]
    x0, cw, y = 150, 80, 50
    rows = [("pointer", lambda i: str(i)), ("binary", lambda i: format(i, "03b")), ("Gray", lambda i: gray[i]),
            ("RAM address", lambda i: str(i % 4))]
    for r, (lab, f) in enumerate(rows):
        yy = y + r * 34
        b.append(text(x0 - 12, yy + 22, lab, 12, "end", INK, "bold"))
        for i in range(8):
            fill = "#fff" if i < 4 else "#f3f4f6"
            b.append(rect(x0 + i * cw, yy, cw, 34, fill, GRID))
            b.append(text(x0 + i * cw + cw / 2, yy + 22, f(i), 13, "middle", INK, "bold" if lab == "Gray" else "normal"))
    b.append(text(x0 + 2 * cw, y - 6, "first lap", 11, "middle", MUTED) + text(x0 + 6 * cw, y - 6, "second lap (wrap bit = 1)", 11, "middle", MUTED))
    yb = y + 4 * 34
    # full example r=2, w=6
    def mark(i, s, color, dy):
        cx = x0 + i * cw + cw / 2
        return arrow(cx, yb + dy + 22, cx, yb + 4, color, 2) + text(cx, yb + dy + 36, s, 12, "middle", color, "bold")
    b.append(mark(2, "rptr = 2", R_CLR, 10) + mark(6, "wptr = 6", W_CLR, 10))
    b.append(darrow(x0 + 2 * cw + cw / 2, yb + 70, x0 + 6 * cw + cw / 2, INK))
    b.append(text(x0 + 4 * cw + cw / 2, yb + 64, "4 apart: full", 12, "middle", INK, "bold"))
    ty = yb + 104
    lines = [
        ("Empty:", "the pointers are equal, in binary and in Gray (wptr = rptr = 5: 111 = 111).", INK),
        ("Full:", "binary 110 vs 010, the top bit differs and the rest match. Gray 101 vs 011, the top two bits", INK),
        ("", "differ and the rest match, because the second lap of a Gray code mirrors the first.", INK),
        ("Trap:", "wptr = 5 (Gray 111) vs rptr = 2 (Gray 011) also has only the top bit different, but holds 3 words.", BAD),
        ("", "An \"MSB differs, rest equal\" test copied from binary flags this as full.", BAD),
    ]
    for k, (h, s, c) in enumerate(lines):
        b.append(text(40, ty + k * 20, h, 12, "start", c, "bold") + text(90, ty + k * 20, s, 12, "start", c))
    return svg(830, ty + 5 * 20 + 6, "".join(b))


# ---------------------------------------------------------------- 3: late flags
def fig_flags():
    b = [text(20, 22, "Flags are late but never wrong: the first read comes 3 to 4 read cycles after the first write", 14, "start", INK, "bold")]
    ax = TimeAxis(150, 800, 0, 50)
    y = 46
    r_edges = [5, 15, 25, 35, 45]
    tw = 3.2
    b.append(window(ax, 5, y + 50, y + 290, 0.8))
    for e in r_edges:
        b.append(edge_mark(ax, e, y + 50, y + 290, color=R_CLR))
    b.append(edge_mark(ax, tw, y, y + 120, color=W_CLR))
    c, _ = clock(ax, 2.5, 0.7, y, color=W_CLR, w=1.4)
    b.append(row_label(LABEL_X, y, "clk_w", "400 MHz", W_CLR) + c)
    b.append(row_label(LABEL_X, y + 44, "wgray", "write side", W_CLR))
    b.append(bus(ax, [(0, tw, "0", FILL_OLD), (tw, 50, "1", FILL_NEW)], y + 44))
    c, _ = clock(ax, 10, 5, y + 88, color=R_CLR)
    b.append(row_label(LABEL_X, y + 88, "clk_r", "100 MHz", R_CLR) + c)
    b.append(row_label(LABEL_X, y + 132, "FF1", None, R_CLR) + bit(ax, [(5.1, 1)], y + 132, 22, R_CLR))
    b.append(row_label(LABEL_X, y + 176, "wgray_r", "FF2", R_CLR) + bit(ax, [(15.1, 1)], y + 176, 22, R_CLR))
    b.append(row_label(LABEL_X, y + 220, "empty_r", None, R_CLR) + bit(ax, [(25.1, 0)], y + 220, 22, R_CLR, start=1))
    b.append(row_label(LABEL_X, y + 264, "read", "rd_en &amp; !empty_r", R_CLR))
    b.append(text(ax.x(35), y + 280, "▲ first read", 12, "middle", OK, "bold"))
    b.append(rect(ax.x(tw), y + 214, ax.x(25.1) - ax.x(tw), 34, OK, op=0.13))
    b.append(text((ax.x(tw) + ax.x(25.1)) / 2, y + 236, "1 word stored, empty_r still 1: safe", 11, "middle", OK, "bold"))
    b.append(text(ax.x(25), y + 318,
                  "Write at 3.2 ns, empty_r clears at 25 ns, first read at 35 ns. A late empty only delays a read; "
                  "a late full only delays a write.", 12, "middle", INK))
    return svg(820, y + 332, "".join(b))


# ---------------------------------------------------------------- 4: depth
def occupancy(t, burst=64, tw=2.5, tr=10.0, lat=33.0):
    """Words stored t ns after the first write of a burst (fluid model)."""
    writes = min(burst, t / tw)
    reads = max(0.0, (t - lat) / tr)
    return max(0.0, writes - reads)


def fig_depth():
    b = [text(20, 22, "Sizing the depth: 64 words in 160 ns at 400 MHz, drained at 100 MHz after a 33 ns start", 14, "start", INK, "bold")]
    X0, X1, Y0, Y1 = 90, 780, 330, 50          # plot box (Y0 = bottom)
    tmax, omax = 700.0, 70.0
    px = lambda t: X0 + t / tmax * (X1 - X0)
    py = lambda o: Y0 - o / omax * (Y0 - Y1)
    for o in range(0, 71, 10):
        b.append(line(X0, py(o), X1, py(o), GRID, 1) + text(X0 - 8, py(o) + 4, str(o), 11, "end", MUTED))
    for t in range(0, 701, 100):
        b.append(text(px(t), Y0 + 18, str(t), 11, "middle", MUTED))
    b.append(line(X0, Y0, X1, Y0, MUTED, 1.2))
    b.append(text((X0 + X1) / 2, Y0 + 38, "time after the first write of the burst [ns]", 12, "middle", INK))
    b.append(f'<text x="30" y="{(Y0 + Y1) / 2:.0f}" font-size="12" text-anchor="middle" fill="{INK}" '
             f'transform="rotate(-90 30 {(Y0 + Y1) / 2:.0f})">words stored</text>')
    # depth limits
    b.append(line(X0, py(64), X1, py(64), OK, 1.6, "6 4") + text(X1 - 4, py(64) - 6, "depth 64: 0 dropped", 11, "end", OK, "bold"))
    b.append(line(X0, py(32), X1, py(32), BAD, 1.6, "6 4") + text(X1 - 4, py(32) - 6, "depth 32: 798 of 2560 dropped", 11, "end", BAD, "bold"))
    # curve
    pts = [(px(t), py(occupancy(t))) for t in [i * 1.0 for i in range(0, 701)]]
    b.append(poly(pts, INK, 2))
    tp = 160.0
    op = occupancy(tp)
    b.append(f'<circle cx="{px(tp):.1f}" cy="{py(op):.1f}" r="4.5" fill="{INK}" stroke="#fff" stroke-width="2"/>')
    b.append(text(px(tp) + 10, py(op) - 8, f"peak {op:.1f} (testbench: 51)", 12, "start", INK, "bold"))
    b.append(line(px(33), Y0, px(33), py(occupancy(33)), MUTED, 1, "3 3"))
    b.append(text(px(33) + 6, Y0 - 8, "first read at 33 ns", 11, "start", MUTED))
    b.append(text(px(520), py(24), "drains at 1 word / 10 ns", 11, "start", MUTED))
    return svg(820, 390, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch07_ring.svg": fig_ring(),
        "ch07_block.svg": fig_block(),
        "ch07_pointers.svg": fig_pointers(),
        "ch07_flags.svg": fig_flags(),
        "ch07_depth.svg": fig_depth(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
