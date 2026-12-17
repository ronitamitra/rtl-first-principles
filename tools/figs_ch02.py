#!/usr/bin/env python3
"""Generate the chapter-2 figures.  Run: python3 tools/figs_ch02.py -> cdc/02-metastability/figures/ch02_*.svg"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403
OUT = chapter_out(2)


def inverter(x, y, size=34, direction=1, color=INK):
    """Triangle + bubble. direction=1 points right, -1 points left. (x, y) = input point."""
    tip = x + direction * size
    o = f'<polygon points="{x},{y-size/2} {x},{y+size/2} {tip},{y}" fill="#fff" stroke="{color}" stroke-width="1.8"/>'
    o += f'<circle cx="{tip + direction*4.5}" cy="{y}" r="4.5" fill="#fff" stroke="{color}" stroke-width="1.6"/>'
    return o, tip + direction * 9



# ---------------------------------------------------------------- figure 0: inside the flop, step by step
MID = "#7c3aed"   # purple: a level between 0 and 1


def _switch(x1, y1, x2, y2, closed, color=INK):
    """Transmission gate drawn as a switch. Horizontal or vertical."""
    o = f'<circle cx="{x1}" cy="{y1}" r="2.6" fill="{color}"/><circle cx="{x2}" cy="{y2}" r="2.6" fill="{color}"/>'
    if closed:
        o += line(x1, y1, x2, y2, color, 2.4)
    elif y1 == y2:   # horizontal, lever lifted
        o += line(x1, y1, x2 - 3, y1 - 11, color, 2)
    else:            # vertical, lever swung right
        o += line(x1, y1, x1 + 11, y2 - 3, color, 2)
    return o


def _val(x, y, s, color, anchor="middle"):
    return text(x, y, s, 12.5, anchor, color, "bold")


def _flop(ox, oy, clk_high, vals, cols):
    """Master-slave flop. vals/cols: dicts for D, n1, n2, n3, Q."""
    b = []
    ym, yf = oy + 58, oy + 118
    xD, s1a, s1b, n1 = ox + 22, ox + 40, ox + 70, ox + 86
    i1, n2 = ox + 100, ox + 158
    s3a, s3b, n3 = ox + 172, ox + 202, ox + 218
    i3, n4 = ox + 232, ox + 290
    # main path
    b.append(text(ox + 4, ym + 4, "D", 13, "start", INK, "bold"))
    b.append(line(xD, ym, s1a, ym))
    b.append(_switch(s1a, ym, s1b, ym, not clk_high))
    b.append(line(s1b, ym, i1, ym))
    g, e = inverter(i1, ym, 30, 1); b.append(g); b.append(line(e, ym, s3a, ym))
    b.append(_switch(s3a, ym, s3b, ym, clk_high))
    b.append(line(s3b, ym, i3, ym))
    g, e = inverter(i3, ym, 30, 1); b.append(g); b.append(line(e, ym, n4 + 30, ym))
    b.append(text(n4 + 34, ym + 4, "Q", 13, "start", INK, "bold"))
    # feedback loops: master closes when clk high, slave when clk low
    for (na, nb, closed) in ((n1, n2, clk_high), (n3, n4, not clk_high)):
        b.append(line(nb, ym, nb, yf))
        g, e = inverter(nb, yf, 30, -1); b.append(g)
        b.append(line(e, yf, na, yf))
        b.append(line(na, yf, na, ym + 36))
        b.append(_switch(na, ym + 36, na, ym + 12, closed))
        b.append(line(na, ym + 12, na, ym))
        for xx in (na, nb):
            b.append(f'<circle cx="{xx}" cy="{ym}" r="3" fill="{INK}"/>')
    # latch outlines and labels
    b.append(rect(ox + 32, oy + 30, 131, 104, "none", GRID, 1, 6))
    b.append(rect(ox + 166, oy + 30, 136, 104, "none", GRID, 1, 6))
    b.append(text(ox + 102, oy + 148, "master latch", 10.5, "middle", MUTED))
    b.append(text(ox + 236, oy + 148, "slave latch", 10.5, "middle", MUTED))
    # node names and values
    for name, x in (("n1", n1), ("n2", n2), ("n3", n3)):
        b.append(text(x, ym - 24, name, 10.5, "middle", MUTED, italic=True))
        b.append(_val(x, ym - 9, vals[name], cols[name]))
    b.append(_val(xD + 4, ym - 8, vals["D"], cols["D"], "start"))
    b.append(_val(n4 + 36, ym - 12, vals["Q"], cols["Q"], "start"))
    return "".join(b)


def fig_flop_steps():
    O, N = CLK_A, BAD
    panels = [
        ("1 · Clock low: the master follows D", False,
         dict(D="1", n1="1", n2="0", n3="1", Q="0"), dict(D=N, n1=N, n2=N, n3=O, Q=O),
         ["New data (red) arrived early and has settled", "in the master. The slave still holds the old Q (blue)."]),
        ("2 · Clock rises: master holds, slave passes", True,
         dict(D="1", n1="1", n2="0", n3="0", Q="1"), dict(D=N, n1=N, n2=N, n3=N, Q=N),
         ["The master's loop closes on a clean 1.", "The slave copies it: Q = 1 within the clock-to-Q delay."]),
        ("3 · Late data: D changes just before the edge", False,
         dict(D="1", n1="≈½", n2="≈½", n3="1", Q="0"), dict(D=N, n1=MID, n2=MID, n3=O, Q=O),
         ["n1 is still charging toward 1 when the edge", "comes: it sits about halfway (½ V_DD)."]),
        ("4 · Clock rises with n1 halfway: metastable", True,
         dict(D="1", n1="≈½", n2="≈½", n3="≈½", Q="?"), dict(D=N, n1=MID, n2=MID, n3=MID, Q=MID),
         ["The loop closes on a level that is neither 0 nor 1.", "It settles to 0 or 1, but nothing bounds how long."]),
    ]
    b = []
    W, H = 380, 210
    for k, (title, clk_high, vals, cols, cap) in enumerate(panels):
        ox, oy = 10 + (k % 2) * W, 40 + (k // 2) * H
        b.append(rect(ox, oy - 6, W - 14, H - 12, "#f9fafb", GRID, 1, 8))
        b.append(text(ox + 12, oy + 14, title, 13, "start", INK, "bold"))
        b.append(text(ox + W - 28, oy + 14, "CLK = 1" if clk_high else "CLK = 0", 11.5, "end",
                      CLK_A if clk_high else MUTED, "bold"))
        b.append(_flop(ox + 14, oy + 6, clk_high, vals, cols))
        b.append(text(ox + 12, oy + 172, cap[0], 11.5) + text(ox + 12, oy + 187, cap[1], 11.5))
    b.append(text(10, 22, "Inside a flop: two latches, each a switch and a loop of two inverters", 14, "start", INK, "bold"))
    lg = 40 + 2 * H
    b.append(text(10, lg, "Blue = old value · red = new value · purple = between 0 and 1. A closed switch conducts; an open one is drawn lifted.", 11.5, "start", MUTED))
    return svg(760, lg + 12, "".join(b))


# ---------------------------------------------------------------- figure 1: ball on a hill
def fig_ball():
    W, top, base = 250, 100, 220
    X = lambda ox, u: ox + 118 + u * 76
    Y = lambda u: base - (u * u - 1) ** 2 * (base - top)

    def ball(ox, u, col, op=1.0):
        slope = 4 * u * (u * u - 1) * (base - top) / 76      # offset along the normal, so it rests on the curve
        n = math.hypot(slope, 1)
        return (f'<circle cx="{X(ox, u) - 11 * slope / n:.1f}" cy="{Y(u) - 11 / n:.1f}" r="10" '
                f'fill="{col}" fill-opacity="{op}" stroke="{INK}" stroke-width="1.2"/>')

    b = [text(10, 24, "A stored bit is a ball in one of two valleys", 14, "start", INK, "bold")]
    panels = [
        ("1 · Data on time", "Full push: the ball crosses the hill", "and rests at 1.", OK),
        ("2 · Data changes in the window", "Push cut short: the ball stops", "near the top. Metastable.", BAD),
        ("3 · It settles", "The ball rolls down to 0 or 1.", "Side and time are unpredictable.", INK),
    ]
    for k, (title, c1, c2, col) in enumerate(panels):
        ox = 10 + k * W
        b.append(rect(ox, 38, W - 10, 254, "#f9fafb", GRID, 1, 8))
        b.append(text(ox + 12, 60, title, 13, "start", col, "bold"))
        pts = [(X(ox, -1.35 + 2.7 * i / 80), Y(-1.35 + 2.7 * i / 80)) for i in range(81)]
        b.append(poly(pts, INK, 2.4))
        b.append(text(X(ox, -1), base + 20, "0", 14, "middle", CLK_A, "bold"))
        b.append(text(X(ox, 1), base + 20, "1", 14, "middle", CLK_A, "bold"))
        b.append(text(ox + 12, 262, c1, 11.5) + text(ox + 12, 279, c2, 11.5))
        if k == 0:
            b.append(ball(ox, -1, "#ffffff", 0.9) + ball(ox, 1, OK))
            b.append(poly([(X(ox, -0.8 + 1.5 * i / 20), 190 - 118 * math.sin(math.pi * (0.12 + 0.76 * i / 20))) for i in range(21)], OK, 2, "5 4"))
            b.append(arrow(X(ox, 0.7), 146, X(ox, 0.85), 176, OK, 2))
        elif k == 1:
            b.append(ball(ox, -1, "#ffffff", 0.9) + ball(ox, 0, BAD))
            b.append(arrow(X(ox, -0.78), 178, X(ox, -0.27), 100, BAD, 2))
        else:
            b.append(ball(ox, 0, BAD, 0.3) + ball(ox, -1, WINDOW) + ball(ox, 1, WINDOW))
            b.append(arrow(X(ox, -0.27), 100, X(ox, -0.78), 178, MUTED, 2))
            b.append(arrow(X(ox, 0.27), 100, X(ox, 0.78), 178, MUTED, 2))
            b.append(text(X(ox, 0), 190, "either side", 11.5, "middle", MUTED))
    return svg(760, 302, "".join(b))


# ---------------------------------------------------------------- figure: no synchronizer, two readers disagree
def fig_no_sync():
    def ff(x, y, lab):
        return (rect(x, y, 50, 50, "#fff", INK, rx=3) + text(x + 6, y + 18, "D", 11) + text(x + 44, y + 18, "Q", 11, "end")
                + poly([(x, y + 34), (x + 8, y + 39), (x, y + 44)], INK, 1.3) + text(x + 25, y + 64, lab, 11, "middle", INK, "bold"))

    b = [text(20, 24, "No synchronizer: FF1 feeds two flops directly", 14, "start", INK, "bold")]
    b.append(rect(20, 40, 150, 160, "#ffedd5", CLK_B, rx=6) + text(30, 58, "DMA clock domain", 12, "start", CLK_B, "bold"))
    b.append(rect(230, 40, 480, 160, "#dbeafe", CLK_A, rx=6) + text(240, 58, "CPU clock domain (clk)", 12, "start", CLK_A, "bold"))
    b.append(arrow(170, 110, 270, 110, CLK_B, 1.8) + text(200, 102, "done", 12, "middle", CLK_B, "bold"))
    b.append(ff(270, 92, "FF1"))
    b.append(line(320, 110, 400, 110, BAD, 2) + text(360, 102, "0 or 1?", 11, "middle", BAD, "bold"))
    b.append(line(400, 76, 400, 148, BAD, 2) + arrow(400, 76, 450, 76, BAD, 2) + arrow(400, 148, 450, 148, BAD, 2))
    b.append(ff(450, 58, "") + ff(450, 130, ""))
    b.append(text(512, 80, "FF_A: start interrupt", 12, "start", INK, "bold") + text(512, 96, "reads 1", 12, "start", BAD, "bold"))
    b.append(text(512, 152, "FF_B: interrupt pending", 12, "start", INK, "bold") + text(512, 168, "reads 0", 12, "start", BAD, "bold"))
    ax = TimeAxis(150, 745, 0, 27)
    y = 246
    for e in (2, 12, 22):
        b.append(rect(ax.x(e - 0.9), y - 8, ax.x(e + 0.4) - ax.x(e - 0.9), 246, WINDOW, op=0.55))
    for e, lab in ((2, "edge 1"), (12, "edge 2"), (22, "edge 3")):
        b.append(edge_mark(ax, e, y - 8, y + 238, lab))
    b.append(text(ax.x(2.6), y - 13, "shaded = setup/hold window", 11, "start", "#92400e", "bold"))
    c, _ = clock(ax, 10, 2, y)
    b.append(row_label(138, y, "clk") + c)
    b.append(row_label(138, y + 50, "done", "changes in the window") + bit(ax, [(1.7, 1)], y + 50, 22, CLK_B))
    yy, h, t0, t1 = y + 100, 22, 2.6, 14.5
    mid = yy + h / 2
    wob = [(ax.x(t0 + i / 80 * (t1 - t0)), mid + (h / 2 - 2) * 0.35 * (1 - i / 80) ** 0.5 * math.sin(i / 80 * 11 * math.pi)) for i in range(81)]
    b.append(poly([(ax.x(0), yy + h), (ax.x(t0), yy + h), (ax.x(t0), mid)], INK, 2) + poly(wob, BAD, 2.2))
    b.append(poly([(ax.x(t1), mid), (ax.x(t1 + 0.4), yy), (ax.x(27), yy)], OK, 2))
    b.append(row_label(138, yy, "FF1.Q", "still unsettled at edge 2"))
    b.append(row_label(138, y + 150, "FF_A.Q", "start interrupt") + bit(ax, [(12.6, 1)], y + 150, 22, INK))
    b.append(row_label(138, y + 200, "FF_B.Q", "pending") + bit(ax, [(22.6, 1)], y + 200, 22, INK))
    b.append(text(ax.x(17.3), y + 190, "same signal, different answers", 12, "middle", BAD, "bold"))
    return svg(760, y + 264, "".join(b))


# ---------------------------------------------------------------- figure 2: 2FF synchronizer budget
def fig_sync_budget():
    b = []
    # schematic
    b.append(text(20, 24, "2-flop synchronizer", 14, "start", INK, "bold"))
    b.append(rect(20, 40, 150, 92, "#ffedd5", CLK_B, rx=6) + text(30, 58, "clk_a domain", 12, "start", CLK_B, "bold"))
    b.append(text(30, 92, "data from", 12) + text(30, 108, "unrelated clock", 12))
    b.append(rect(230, 40, 360, 92, "#dbeafe", CLK_A, rx=6) + text(240, 58, "clk_b domain", 12, "start", CLK_A, "bold"))
    from_x = 170
    b.append(arrow(from_x, 90, 260, 90, CLK_B, 1.8) + text(200, 84, "d_async", 11, "middle", CLK_B, "bold"))
    for fx, lab in ((260, "FF1"), (380, "FF2")):
        b.append(rect(fx, 68, 50, 52, "#fff", INK, rx=3) + text(fx + 6, 84, "D", 11) + text(fx + 44, 84, "Q", 11, "end"))
        b.append(poly([(fx, 108), (fx + 8, 113), (fx, 118)], INK, 1.3))
        b.append(text(fx + 25, 136, lab, 11, "middle", MUTED))
    b.append(arrow(310, 80, 380, 80, BAD, 2) + text(345, 74, "metastable?", 10.5, "middle", BAD, "bold"))
    b.append(arrow(430, 80, 560, 80, OK, 2) + text(495, 74, "d_sync (clean)", 11, "middle", OK, "bold"))
    b.append(poly([(240, 150), (240, 113), (260, 113)], CLK_A, 2) + poly([(240, 150), (360, 150), (360, 113), (380, 113)], CLK_A, 2))
    b.append(text(240, 164, "clk_b", 11, "middle", CLK_A, "bold"))
    # waveform
    ax = TimeAxis(150, 745, 0, 24)
    y = 200
    win0 = 12 - 0.9
    b.append(rect(ax.x(win0), y - 8, ax.x(12) - ax.x(win0), 190, WINDOW, op=0.55))
    b.append(text(ax.x(win0) - 3, y - 12, "FF2 setup", 11, "end", "#92400e", "bold"))
    b.append(edge_mark(ax, 2, y - 8, y + 182, "edge 1: FF1 samples"))
    b.append(edge_mark(ax, 12, y - 8, y + 182, "edge 2: FF2 samples"))
    c, _ = clock(ax, 10, 2, y)
    b.append(row_label(138, y, "clk_b")); b.append(c)
    b.append(row_label(138, y + 50, "d_async", "changes in FF1's window"))
    b.append(bit(ax, [(1.9, 1)], y + 50, 22, CLK_B))
    # FF1.Q: wobble then resolve high at ~7.5
    yy, h = y + 100, 22
    tcq = 2.6
    pts = [(ax.x(0), yy + h), (ax.x(tcq), yy + h), (ax.x(tcq), yy + h / 2)]
    for i in range(61):
        f = i / 60
        t = tcq + f * (7.5 - tcq)
        pts.append((ax.x(t), yy + h / 2 + (h / 2 - 2) * 0.35 * (1 - f) ** 0.5 * math.sin(f * 7 * math.pi)))
    pts += [(ax.x(7.5), yy + h / 2), (ax.x(7.8), yy), (ax.x(24), yy)]
    b.append(poly(pts[:3], INK, 2) + poly(pts[2:-2], BAD, 2.2) + poly(pts[-3:], OK, 2))
    b.append(row_label(138, yy, "FF1.Q", "metastable, then resolves"))
    b.append(row_label(138, y + 150, "FF2.Q", "d_sync"))
    b.append(bit(ax, [(12.6, 1)], y + 150, 22, OK))
    # budget arrow
    by = y + 132
    b.append(darrow(ax.x(tcq), by, ax.x(win0), BAD))
    b.append(text((ax.x(tcq) + ax.x(win0)) / 2, by + 16, "settling time t_r: almost one clk_b period", 12, "middle", BAD, "bold"))
    b.append(text(ax.x(17.5), yy + 16, "resolved before FF2's window ✔", 11.5, "middle", OK, "bold"))
    return svg(760, y + 214, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch02_flop_steps.svg": fig_flop_steps(),
        "ch02_ball.svg": fig_ball(),
        "ch02_no_sync.svg": fig_no_sync(),
        "ch02_sync_budget.svg": fig_sync_budget(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
