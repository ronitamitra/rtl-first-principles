#!/usr/bin/env python3
"""Generate the chapter-1 figures.  Run: python3 tools/figs_ch01.py -> cdc/01-clock-sources/figures/ch01_*.svg"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(1)


# ---------------------------------------------------------------- figure 1: launch -> capture
def window(ax, t_edge, su, ho, y0, y1):
    """Setup (left) and hold (right) halves of the sampling window around a capture edge."""
    o = rect(ax.x(t_edge - su), y0, ax.x(t_edge) - ax.x(t_edge - su), y1 - y0, WINDOW, op=0.55)
    o += rect(ax.x(t_edge), y0, ax.x(t_edge + ho) - ax.x(t_edge), y1 - y0, "#fdba74", op=0.55)
    o += text(ax.x(t_edge) - 3, y0 - 6, "setup", 11, "end", "#92400e", "bold")
    o += text(ax.x(t_edge) + 3, y0 - 6, "hold", 11, "start", "#9a3412", "bold")
    return o


def fig_launch_capture():
    ax = TimeAxis(130, 740, 0, 24)
    b = [window(ax, 12, 1.2, 0.8, 34, 176),
         edge_mark(ax, 2, 34, 182, "launch edge"), edge_mark(ax, 12, 34, 182, "capture edge")]
    c, _ = clock(ax, 10, 2, 40)
    b.append(row_label(118, 40, "clk", "100 MHz")); b.append(c)
    b.append(row_label(118, 95, "FF1.Q", "leaves FF1"))
    b.append(bus(ax, [(0, 2.6, "old", FILL_OLD), (2.6, 24, "new value", FILL_NEW)], 95))
    b.append(row_label(118, 150, "FF2.D", "after the logic"))
    b.append(bus(ax, [(0, 8.6, "old", FILL_OLD), (8.6, 24, "new value", FILL_NEW)], 150))
    b.append(arrow(ax.x(8.6), 214, ax.x(8.6), 178, OK, 1.4))
    b.append(text(ax.x(8.6), 228, "settles before the setup window ✔", 12, "middle", OK, "bold"))
    b.append(darrow(ax.x(2), 252, ax.x(12), INK))
    b.append(text(ax.x(7), 270, "known budget: one period = 10 ns", 12, "middle"))
    return svg(760, 282, "".join(b))


# ---------------------------------------------------------------- figure 2: setup/hold, three cases
def fig_setup_hold():
    ax = TimeAxis(190, 745, 0, 20)
    top, case_h = 52, 112
    bottom = top + 40 + 3 * case_h
    b = [window(ax, 7, 0.9, 0.7, top - 6, bottom),
         edge_mark(ax, 7, top - 6, bottom, None), edge_mark(ax, 17, top - 6, bottom, None)]
    b.append(text(ax.x(7), bottom + 16, "capture edge", 12, "middle", CLK_A, "bold"))
    b.append(text(ax.x(17), bottom + 16, "next edge", 12, "middle", CLK_A, "bold"))
    c, _ = clock(ax, 10, 7, top)
    b.append(row_label(178, top, "clk")); b.append(c)
    cases = [("1 · D changes early", 3.0, "ok"), ("2 · D changes inside", 6.8, "meta"), ("3 · D changes after", 9.0, "late")]
    y = top + 44
    for title, tchg, kind in cases:
        b.append(text(14, y + 22, title, 12, "start", INK, "bold"))
        b.append(row_label(178, y + 6, "D")); b.append(bit(ax, [(tchg, 1)], y + 6, 18, INK))
        b.append(row_label(178, y + 38, "Q"))
        if kind == "ok":
            b.append(bit(ax, [(7.4, 1)], y + 38, 18, OK))
            msg, col = "Q takes the new value ✔", OK
        elif kind == "meta":
            b.append(meta(ax, 7.4, 11.5, y + 38, 18))
            msg, col = "Q hangs between 0 and 1 (metastable), then falls to 0 or 1, unknown which ✗", BAD
        else:
            b.append(bit(ax, [(17.4, 1)], y + 38, 18, OK))
            msg, col = "Q keeps the old value; the new one is taken at the next edge ✔", OK
        b.append(text(ax.x(0), y + 78, msg, 12, "start", col, "bold"))
        y += case_h
    return svg(760, bottom + 26, "".join(b))


# ---------------------------------------------------------------- figure 3: SoC clock map
def box(x, y, w, h, title, fill, stroke):
    o = rect(x, y, w, h, fill, stroke, rx=8)
    o += text(x + 10, y + 18, title, 12.5, "start", stroke, "bold")
    return o


def node(x, y, w, h, l1, l2=None, fill="#ffffff"):
    o = rect(x, y, w, h, fill, INK, rx=4)
    if l2:
        o += text(x + w / 2, y + h / 2 - 2, l1, 12, "middle", INK, "bold")
        o += text(x + w / 2, y + h / 2 + 13, l2, 11, "middle", MUTED)
    else:
        o += text(x + w / 2, y + h / 2 + 4, l1, 12, "middle", INK, "bold")
    return o


def pill(x, y, w, h, l1, l2=None):
    o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="#f9fafb" stroke="{MUTED}" stroke-width="1.5"/>'
    o += text(x + w / 2, y + (h / 2 - 2 if l2 else h / 2 + 4), l1, 12, "middle", INK, "bold")
    if l2:
        o += text(x + w / 2, y + h / 2 + 13, l2, 11, "middle", MUTED)
    return o


def cdc_link(pts):
    o = poly(pts, BAD, 2.2, dash="7 4")
    (x1, y1), (x2, y2) = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    o += f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="9" fill="#ffffff" stroke="{BAD}" stroke-width="2"/>'
    o += text(mx, my + 4.5, "✕", 12, "middle", BAD, "bold")
    return o


def fig_soc_map():
    REF = "#9ca3af"
    b = []
    # reference clock distribution (behind everything)
    b.append(poly([(170, 62), (196, 62)], REF, 1.6))
    b.append(poly([(196, 12), (196, 271)], REF, 1.6))
    for yy in (66, 162, 271):
        b.append(arrow(196, yy, 232, yy, REF, 1.4))
    b.append(poly([(196, 12), (644, 12), (644, 48)], REF, 1.6) + arrow(644, 40, 644, 50, REF, 1.4))
    b.append(pill(20, 40, 150, 44, "reference crystal", "38.4 MHz"))
    # DVFS clusters and NPU
    b.append(box(222, 20, 280, 80, "CPU cluster · DVFS", "#dbeafe", CLK_A))
    b.append(node(232, 51, 70, 30, "PLL_cpu") + arrow(302, 66, 330, 66) + node(330, 46, 160, 40, "CPU cores", "0.3–2 GHz"))
    b.append(box(222, 116, 280, 80, "GPU · DVFS", "#ede9fe", "#7c3aed"))
    b.append(node(232, 147, 70, 30, "PLL_gpu") + arrow(302, 162, 330, 162) + node(330, 142, 160, 40, "GPU", "0.2–1 GHz"))
    b.append(box(222, 212, 280, 100, "NPU · one PLL, per-tile clock trees", "#fef9c3", "#a16207"))
    b.append(node(232, 256, 70, 30, "PLL_npu"))
    b.append(arrow(302, 271, 322, 271) + node(322, 252, 64, 38, "tile 1"))
    b.append(poly([(312, 271), (312, 302), (446, 302), (446, 290)], INK, 1.4))
    b.append(node(414, 252, 64, 38, "tile 2"))
    b.append(cdc_link([(386, 271), (414, 271)]))
    # interface clocks
    b.append(pill(20, 360, 150, 44, "camera sensor,", "PCIe link partner"))
    b.append(box(222, 328, 280, 96, "Interface clocks · set off-chip", "#ffedd5", CLK_B))
    b.append(node(232, 358, 118, 48, "camera capture", "pix_clk"))
    b.append(node(360, 358, 132, 48, "PCIe controller", "recovered clock"))
    b.append(arrow(170, 382, 232, 382, CLK_B, 1.6))
    # always-on
    b.append(pill(20, 458, 150, 44, "32.768 kHz", "crystal"))
    b.append(box(222, 440, 280, 76, "Always-on · never off", "#dcfce7", OK))
    b.append(node(232, 462, 260, 44, "RTC · wake-up · power control", "clk_aon"))
    b.append(arrow(170, 480, 232, 484, REF, 1.6))
    # system domain
    b.append(box(586, 26, 258, 490, "System PLL · fixed frequency", "#f3f4f6", "#4b5563"))
    b.append(node(612, 50, 64, 30, "PLL_sys") + arrow(676, 65, 690, 65))
    b.append(node(690, 50, 140, 350, "interconnect", "800 MHz"))
    b.append(poly([(760, 400), (760, 436)], INK, 3) + arrow(760, 428, 760, 440, INK, 3))
    b.append(text(768, 424, "÷4 · derived", 11, "start", INK, "bold"))
    b.append(node(690, 440, 140, 56, "peripheral bus", "200 MHz"))
    # crossings: straight lines into the system domain
    b.append(cdc_link([(490, 66), (556, 66), (556, 100), (690, 100)]))
    b.append(cdc_link([(490, 162), (690, 162)]))
    b.append(cdc_link([(478, 271), (690, 271)]))
    b.append(cdc_link([(492, 382), (690, 382)]))
    b.append(cdc_link([(492, 484), (690, 484)]))
    # legend
    ly = 548
    b.append(line(24, ly, 64, ly, REF, 1.8) + text(72, ly + 4, "reference clock into a PLL (does not make outputs synchronous)", 11.5))
    b.append(line(470, ly, 510, ly, INK, 3) + text(518, ly + 4, "derived clock: STA closes it", 11.5))
    b.append(cdc_link([(24, ly + 26), (64, ly + 26)]) + text(72, ly + 30, "crossing (CDC): needs synchronizing hardware", 11.5, "start", BAD, "bold"))
    return svg(860, 590, "".join(b))


# ---------------------------------------------------------------- figure 4: clocks inside one IP
def fig_ip_clocks():
    b = []
    b.append(rect(150, 40, 480, 320, "#ffffff", INK, rx=10))
    b.append(text(164, 62, "Ethernet MAC IP: four clocks inside one block", 13.5, "start", INK, "bold"))
    # domains
    b.append(box(170, 76, 190, 104, "Host interface · clk_axi", "#dbeafe", CLK_A))
    b.append(node(182, 110, 166, 50, "DMA, AXI master", "400 MHz"))
    b.append(box(170, 236, 190, 104, "Registers · clk_apb", "#f3f4f6", "#4b5563"))
    b.append(node(182, 270, 166, 50, "control and status", "100 MHz = clk_axi ÷ 4"))
    b.append(box(420, 76, 190, 104, "Transmit · tx_clk", "#ffedd5", CLK_B))
    b.append(node(432, 110, 166, 50, "MAC transmit", "125 MHz, own PLL"))
    b.append(box(420, 236, 190, 104, "Receive · rx_clk", "#ede9fe", "#7c3aed"))
    b.append(node(432, 270, 166, 50, "MAC receive", "125 MHz, from the PHY"))
    # derived pair
    b.append(line(265, 180, 265, 236, INK, 3))
    b.append(text(273, 212, "÷4 · STA", 11, "start", INK, "bold"))
    # crossings
    b.append(cdc_link([(348, 125), (432, 125)]))
    b.append(text(390, 108, "TX data", 10, "middle", BAD, "bold"))
    b.append(cdc_link([(432, 284), (390, 284), (390, 150), (348, 150)]))
    b.append(text(402, 200, "RX data", 10.5, "start", BAD, "bold"))
    b.append(cdc_link([(432, 308), (348, 308)]))
    b.append(text(390, 332, "RX status", 10, "middle", BAD, "bold"))
    # sources
    b.append(pill(10, 106, 120, 44, "system PLL", "400 MHz"))
    b.append(arrow(130, 128, 182, 128, MUTED, 1.6))
    b.append(pill(640, 106, 112, 44, "dedicated PLL", "125 MHz"))
    b.append(arrow(640, 128, 595, 128, MUTED, 1.6))
    b.append(pill(640, 266, 112, 44, "Ethernet PHY", "recovered clock"))
    b.append(arrow(640, 288, 595, 288, MUTED, 1.6))
    # legend
    ly = 392
    b.append(line(24, ly, 64, ly, INK, 3) + text(72, ly + 4, "derived clock: STA closes it", 11.5))
    b.append(cdc_link([(290, ly), (330, ly)]) + text(338, ly + 4, "crossing: needs a synchronizer or an asynchronous FIFO", 11.5, "start", BAD, "bold"))
    return svg(760, 412, "".join(b))


# ---------------------------------------------------------------- figure 5: clock mux constraints
def fig_clock_mux():
    b = []
    # sources
    b.append(pill(10, 30, 130, 44, "PLL", "clk_pll · 800 MHz"))
    b.append(pill(10, 130, 130, 44, "crystal", "clk_ref · 38.4 MHz"))
    # mux
    mx = 250
    b.append(f'<polygon points="{mx},40 {mx+40},60 {mx+40},150 {mx},170" fill="#ffffff" stroke="{INK}" stroke-width="1.8"/>')
    b.append(text(mx + 20, 110, "mux", 11, "middle", INK, "bold"))
    b.append(poly([(140, 52), (mx, 52)], CLK_A, 2) + arrow(mx - 10, 52, mx, 52, CLK_A, 2))
    b.append(poly([(140, 152), (mx, 152)], CLK_B, 2) + arrow(mx - 10, 152, mx, 152, CLK_B, 2))
    # select
    b.append(node(170, 196, 130, 40, "sel", "from control logic"))
    b.append(poly([(mx + 20, 196), (mx + 20, 162)], BAD, 2, "6 4"))
    b.append(text(mx + 28, 186, "synchronize into both clocks", 10.5, "start", BAD, "bold"))
    # mux output and core logic
    b.append(arrow(mx + 40, 105, 430, 105, INK, 2))
    b.append(node(430, 80, 150, 50, "core logic", "clk_mux_pll | clk_mux_ref"))
    b.append(text(360, 92, "exclusive here", 10.5, "middle", OK, "bold"))
    # boot logic on clk_ref directly
    b.append(poly([(158, 152), (158, 270), (430, 270)], CLK_B, 2) + f'<circle cx="158" cy="152" r="3.5" fill="{CLK_B}"/>' + arrow(420, 270, 430, 270, CLK_B, 2))
    b.append(node(430, 248, 150, 44, "boot logic", "clk_ref"))
    b.append(cdc_link([(505, 248), (505, 130)]))
    b.append(text(520, 194, "real crossing:", 10.5, "start", BAD, "bold"))
    b.append(text(520, 208, "stays timed", 10.5, "start", BAD, "bold"))
    # notes
    b.append(text(600, 100, "Define one generated", 11, "start", INK))
    b.append(text(600, 115, "clock per input at the", 11, "start", INK))
    b.append(text(600, 130, "mux output; declare", 11, "start", INK))
    b.append(text(600, 145, "only those exclusive.", 11, "start", INK))
    return svg(760, 310, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch01_launch_capture.svg": fig_launch_capture(),
        "ch01_setup_hold.svg": fig_setup_hold(),
        "ch01_soc_map.svg": fig_soc_map(),
        "ch01_ip_clocks.svg": fig_ip_clocks(),
        "ch01_clock_mux.svg": fig_clock_mux(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
