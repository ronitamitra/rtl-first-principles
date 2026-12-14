#!/usr/bin/env python3
"""Generate the chapter-2 figures.  Run: python3 tools/figs_ch02.py -> cdc/figures/ch02_*.svg"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgfig import *  # noqa: F401,F403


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


# ---------------------------------------------------------------- figure 1: latch loop and resolution
def fig_resolution():
    b = []
    # (a) cross-coupled inverters
    b.append(text(20, 26, "a · The storage loop of a flop", 14, "start", INK, "bold"))
    s1, e1 = inverter(90, 90, 40, 1)
    s2, e2 = inverter(190, 160, 40, -1)
    b += [s1, s2]
    b.append(poly([(e1, 90), (230, 90), (230, 160), (190, 160)], INK, 1.8))
    b.append(poly([(e2, 160), (50, 160), (50, 90), (90, 90)], INK, 1.8))
    b.append(f'<circle cx="230" cy="90" r="4" fill="{INK}"/><circle cx="50" cy="160" r="4" fill="{INK}"/>')
    b.append(text(238, 86, "Q", 13, "start", INK, "bold") + text(28, 175, "Q̄", 13, "start", INK, "bold"))
    b.append(text(20, 214, "Two inverters in a loop have two stable states", 12))
    b.append(text(20, 230, "(Q = 0 or Q = 1) and one unstable balance", 12))
    b.append(text(20, 246, "point, where both nodes sit at V_DD / 2.", 12))
    b.append(text(20, 268, "A data edge inside the window leaves the", 12))
    b.append(text(20, 284, "loop near that point when the edge closes it.", 12))
    # (b) trajectories
    x0, x1, y0, y1 = 340, 740, 50, 250          # plot box
    T = 22.0                                     # time axis in units of tau
    b.append(text(x0 - 20, 26, "b · Q after the clock edge (time in units of τ)", 14, "start", INK, "bold"))
    b.append(rect(x0, y0, x1 - x0, y1 - y0, "#f9fafb", GRID))
    ymid = (y0 + y1) / 2
    b.append(line(x0, ymid, x1, ymid, MUTED, 1, "4 3"))
    b.append(text(x0 - 6, y0 + 10, "V_DD", 11, "end", MUTED) + text(x0 - 6, ymid + 4, "V_DD/2", 11, "end", MUTED)
             + text(x0 - 6, y1, "0", 11, "end", MUTED))
    for k in range(0, 21, 5):
        xx = x0 + k / T * (x1 - x0)
        b.append(line(xx, y1, xx, y1 + 5, MUTED, 1) + text(xx, y1 + 18, f"{k}τ", 11, "middle", MUTED))
    colors = [OK, "#0d9488", CLK_A, "#7c3aed", BAD]
    starts = [0.3, 0.03, 0.003, 3e-4, 3e-6]
    for i, (d0, col) in enumerate(zip(starts, colors)):
        sign = 1 if i % 2 == 0 else -1
        pts = []
        for n in range(0, 401):
            t = n / 400 * T
            v = 0.5 + sign * 0.5 * math.tanh(d0 * math.exp(t))
            pts.append((x0 + t / T * (x1 - x0), y1 - v * (y1 - y0)))
        b.append(poly(pts, col, 2.4))
        t_res = math.log(math.atanh(0.8) / d0)
        xr = x0 + t_res / T * (x1 - x0)
        yr = y1 - (0.5 + sign * 0.4) * (y1 - y0)
        b.append(f'<circle cx="{xr:.1f}" cy="{yr:.1f}" r="3.5" fill="{col}"/>')
        lab_y = y0 - 6 if sign > 0 else y1 + 34
        b.append(text(xr, lab_y if i < 4 else y1 + 34, f"ΔV₀ = {d0:g}", 10.5, "middle", col, "bold"))
    b.append(text(x0 + 6, ymid - 8, "balance point", 11, "start", MUTED, True))
    b.append(text(x1, y1 + 18, "ΔV₀ = starting offset from V_DD/2, as a fraction of V_DD", 10.5, "end", MUTED))
    b.append(text(540, y1 + 56, "Each 10× smaller starting offset ΔV₀ adds about 2.3 τ of resolution time.", 12, "middle", INK, "bold"))
    b.append(text(540, y1 + 72, "There is no upper limit: ΔV₀ → 0 means resolution time → ∞.", 12, "middle", BAD, "bold"))
    return svg(760, y1 + 84, "".join(b))


# ---------------------------------------------------------------- figure 2: probability still unresolved
def fig_probability():
    b = []
    x0, x1, y0, y1 = 150, 735, 30, 300
    tmax, decades = 60.0, 26
    b.append(rect(x0, y0, x1 - x0, y1 - y0, "#f9fafb", GRID))

    def X(t):
        return x0 + t / tmax * (x1 - x0)

    def Y(log10p):
        return y0 + (-log10p) / decades * (y1 - y0)

    for d in range(0, decades + 1, 5):
        b.append(line(x0, Y(-d), x1, Y(-d), GRID, 1) + text(x0 - 8, Y(-d) + 4, "1" if d == 0 else f"10⁻{str(d).translate(str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹'))}", 11, "end", MUTED))
    for t in range(0, 61, 10):
        b.append(text(X(t), y1 + 18, f"{t}τ", 11, "middle", MUTED))
    b.append(text((x0 + x1) / 2, y1 + 38, "time allowed to resolve, t_r (in units of τ)", 12, "middle", INK))
    b.append(text(20, (y0 + y1) / 2 - 10, "probability", 12, "start", INK) + text(20, (y0 + y1) / 2 + 6, "still", 12, "start", INK)
             + text(20, (y0 + y1) / 2 + 22, "unresolved", 12, "start", INK))
    b.append(poly([(X(0), Y(0)), (X(tmax), Y(-tmax / math.log(10)))], BAD, 2.6))
    marks = [(27.3, "3 GHz, 2FF", BAD), (47.0, "1 GHz, 2FF, low voltage", "#b45309"), (54.7, "3 GHz, 3FF", OK)]
    for t, lab, col in marks:
        yy = Y(-t / math.log(10))
        b.append(line(X(t), yy, X(t), y1, col, 1.4, "4 3"))
        b.append(f'<circle cx="{X(t):.1f}" cy="{yy:.1f}" r="5" fill="{col}"/>')
        if t < 40:
            b.append(text(X(t) + 9, yy - 8, f"{lab}: {t:g}τ", 12, "start", col, "bold"))
        else:
            b.append(text(X(t) - 9, yy + 20, f"{lab}: {t:g}τ", 12, "end", col, "bold"))
    b.append(text(X(4), Y(-17), "P = e^(−t_r / τ)", 15, "start", INK, "bold"))
    b.append(text(X(4), Y(-19.2), "every 2.3 τ of waiting divides it by 10", 12, "start", MUTED))
    return svg(760, y1 + 52, "".join(b))


# ---------------------------------------------------------------- figure 3: 2FF synchronizer budget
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
    b.append(text((ax.x(tcq) + ax.x(win0)) / 2, by + 16, "resolution time t_r = T − t_cq − t_setup", 12, "middle", BAD, "bold"))
    b.append(text(ax.x(17.5), yy + 16, "resolved before FF2's window ✔", 11.5, "middle", OK, "bold"))
    return svg(760, y + 214, "".join(b))


def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch02_flop_steps.svg": fig_flop_steps(),
        "ch02_resolution.svg": fig_resolution(),
        "ch02_probability.svg": fig_probability(),
        "ch02_sync_budget.svg": fig_sync_budget(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
