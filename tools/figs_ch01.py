#!/usr/bin/env python3
"""Generate the chapter-1 figures as SVG (no dependencies).

Run:  python3 tools/figs_ch01.py      -> writes cdc/figures/ch01_*.svg
Every figure has a white background so it reads the same in GitHub light and dark themes.
"""
import math
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "cdc", "figures")

# palette
INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
CLK_A, CLK_B = "#2563eb", "#ea580c"          # blue, orange
OK, BAD = "#15803d", "#dc2626"               # green, red
WINDOW = "#fcd34d"                           # amber shade for the setup/hold window
FILL_OLD, FILL_NEW = "#e5e7eb", "#bbf7d0"


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="Helvetica, Arial, sans-serif" font-size="13" fill="{INK}">'
            f'<rect width="100%" height="100%" fill="#ffffff"/>{body}</svg>\n')


def text(x, y, s, size=13, anchor="start", color=INK, weight="normal", italic=False):
    st = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
            f'fill="{color}" font-weight="{weight}"{st}>{s}</text>')


def line(x1, y1, x2, y2, color=INK, w=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{w}"{d}/>'


def poly(pts, color=INK, w=2, dash=None, fill="none"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polyline points="{p}" fill="{fill}" stroke="{color}" stroke-width="{w}" stroke-linejoin="round"{d}/>'


def rect(x, y, w, h, fill, stroke="none", op=1.0, rx=0):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}" fill-opacity="{op}" stroke="{stroke}"/>')


def arrow(x1, y1, x2, y2, color=INK, w=1.5):
    ang = math.atan2(y2 - y1, x2 - x1)
    a1, a2 = ang + 2.7, ang - 2.7
    head = [(x2, y2), (x2 + 7 * math.cos(a1), y2 + 7 * math.sin(a1)), (x2 + 7 * math.cos(a2), y2 + 7 * math.sin(a2))]
    hp = " ".join(f"{x:.1f},{y:.1f}" for x, y in head)
    return line(x1, y1, x2, y2, color, w) + f'<polygon points="{hp}" fill="{color}"/>'


def darrow(x1, y, x2, color=INK):
    return arrow((x1 + x2) / 2, y, x1, y, color) + arrow((x1 + x2) / 2, y, x2, y, color)


class TimeAxis:
    def __init__(self, x0, x1, t0, t1):
        self.x0, self.x1, self.t0, self.t1 = x0, x1, t0, t1

    def x(self, t):
        return self.x0 + (t - self.t0) * (self.x1 - self.x0) / (self.t1 - self.t0)


def clock(ax, T, ph, y, h=22, color=CLK_A, w=2):
    """Square clock, rising edges at ph + k*T. Returns (svg, rising_edge_times)."""
    hi = lambda t: ((t - ph) % T) < T / 2
    ev, rises = [], []
    k = math.floor((ax.t0 - ph) / T) - 1
    while ph + k * T <= ax.t1:
        r = ph + k * T
        for e in (r, r + T / 2):
            if ax.t0 < e < ax.t1:
                ev.append(e)
        if ax.t0 <= r <= ax.t1:
            rises.append(r)
        k += 1
    ev.sort()
    yy = lambda l: y if l else y + h
    cur = hi(ax.t0 + 1e-9)
    pts = [(ax.x(ax.t0), yy(cur))]
    for e in ev:
        pts += [(ax.x(e), yy(cur)), (ax.x(e), yy(not cur))]
        cur = not cur
    pts.append((ax.x(ax.t1), yy(cur)))
    heads = "".join(
        f'<polygon points="{ax.x(r)-4.5:.1f},{y+h/2+4:.1f} {ax.x(r)+4.5:.1f},{y+h/2+4:.1f} {ax.x(r):.1f},{y+h/2-5:.1f}" fill="{color}"/>'
        for r in rises if ax.t0 < r < ax.t1)
    return poly(pts, color, w) + heads, rises


def edge_mark(ax, t, y0, y1, label=None, color=CLK_A):
    """Solid, coloured guide line at a clock edge (drawn behind the signals)."""
    o = f'<line x1="{ax.x(t):.1f}" y1="{y0:.1f}" x2="{ax.x(t):.1f}" y2="{y1:.1f}" stroke="{color}" stroke-width="1.6" stroke-opacity="0.55"/>'
    if label:
        o += text(ax.x(t), y1 + 15, label, 12, "middle", color, "bold")
    return o


def bit(ax, changes, y, h=22, color=INK, start=0, t_end=None):
    """Single-bit signal. changes = list of (time, new_level)."""
    t_end = ax.t1 if t_end is None else t_end
    yy = lambda l: y if l else y + h
    cur = start
    pts = [(ax.x(ax.t0), yy(cur))]
    for t, lvl in changes:
        pts += [(ax.x(t), yy(cur)), (ax.x(t), yy(lvl))]
        cur = lvl
    pts.append((ax.x(t_end), yy(cur)))
    return poly(pts, color, 2)


def meta(ax, t_start, t_end, y, h=22, start_level=0):
    """Red metastable wobble from t_start to t_end, then both possible outcomes dashed."""
    x0, x1 = ax.x(t_start), ax.x(t_end)
    mid = y + h / 2
    out = [line(ax.x(ax.t0), y + h if start_level == 0 else y, x0, y + h if start_level == 0 else y, INK, 2)]
    out.append(line(x0, y + h if start_level == 0 else y, x0, mid, BAD, 2))
    pts, n = [], 60
    for i in range(n + 1):
        f = i / n
        amp = (h / 2 - 2) * 0.35 * (1 - f) ** 0.5
        pts.append((x0 + f * (x1 - x0), mid + amp * math.sin(f * 7 * math.pi)))
    out.append(poly(pts, BAD, 2.2))
    out.append(poly([(x1, mid), (x1 + 8, y), (ax.x(ax.t1), y)], BAD, 1.6, dash="4 3"))
    out.append(poly([(x1, mid), (x1 + 8, y + h), (ax.x(ax.t1), y + h)], BAD, 1.6, dash="4 3"))
    return "".join(out)


def bus(ax, segs, y, h=22):
    """Multi-bit value: segs = list of (t_start, t_end, label, fill)."""
    out = []
    s = 5  # half width of the crossing in px
    for t0, t1, lab, fill in segs:
        x0, x1 = ax.x(t0), ax.x(t1)
        l0 = x0 + (s if t0 > ax.t0 else 0)
        r1 = x1 - (s if t1 < ax.t1 else 0)
        pts = [(x0, y + h / 2), (l0, y), (r1, y), (x1, y + h / 2), (r1, y + h), (l0, y + h), (x0, y + h / 2)]
        out.append(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{fill}" stroke="{INK}" stroke-width="1.5"/>')
        if lab:
            out.append(text((x0 + x1) / 2, y + h / 2 + 4.5, lab, 12, "middle"))
    return "".join(out)


def row_label(x, y, s, sub=None, color=INK):
    o = text(x, y + 15, s, 13, "end", color, "bold")
    if sub:
        o += text(x, y + 29, sub, 11, "end", MUTED)
    return o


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


# ---------------------------------------------------------------- figure 3: enable, ICG, divider
def flop(x, y, w=46, h=56, label="FF"):
    o = rect(x, y, w, h, "#ffffff", INK, rx=3)
    o += text(x + 6, y + 16, "D", 11) + text(x + w - 6, y + 16, "Q", 11, "end")
    o += poly([(x, y + h - 14), (x + 8, y + h - 8), (x, y + h - 2)], INK, 1.3)
    o += text(x + w / 2, y + h + 14, label, 11, "middle", MUTED)
    return o


def fig_enable_icg():
    b = []
    # panel titles
    for x, t in ((20, "a · Clock enable"), (275, "b · ICG (clock gating)"), (530, "c · Divider")):
        b.append(text(x, 24, t, 14, "start", INK, "bold"))
    # (a) mux + flop with feedback
    mx, my = 60, 55
    b.append(f'<polygon points="{mx},{my} {mx+26},{my+12} {mx+26},{my+52} {mx},{my+64}" fill="#fff" stroke="{INK}" stroke-width="1.5"/>')
    b.append(text(mx + 5, my + 20, "1", 10) + text(mx + 5, my + 52, "0", 10))
    b.append(arrow(22, my + 16, mx, my + 16) + text(22, my + 11, "d", 12))
    b.append(arrow(mx + 13, my + 95, mx + 13, my + 58, CLK_B) + text(mx + 13, my + 108, "en", 12, "middle", CLK_B, "bold"))
    fx, fy = 125, 60
    b.append(arrow(mx + 26, my + 32, fx, fy + 12))
    b.append(flop(fx, fy))
    b.append(poly([(fx + 46, fy + 12), (fx + 70, fy + 12), (fx + 70, my + 126), (40, my + 126), (40, my + 48), (mx, my + 48)], INK, 1.5))
    b.append(arrow(fx + 70, fy + 12, fx + 100, fy + 12) + text(fx + 104, fy + 16, "q", 12))
    b.append(poly([(fx - 22, fy + 90), (fx - 22, fy + 49), (fx, fy + 49)], CLK_A, 2.2) + text(fx - 22, fy + 104, "clk", 12, "middle", CLK_A, "bold"))
    b.append(text(20, 228, "D = en ? d : q. The clock still reaches", 12))
    b.append(text(20, 244, "the flop on every edge; when en = 0", 12))
    b.append(text(20, 260, "the flop just reloads its own value.", 12))
    # (b) latch + AND
    lx, ly = 300, 60
    b.append(rect(lx, ly, 56, 60, "#ffffff", INK, rx=3) + text(lx + 28, ly + 76, "latch", 11, "middle", MUTED))
    b.append(text(lx + 6, ly + 18, "D", 11) + text(lx + 50, ly + 18, "Q", 11, "end") + text(lx + 6, ly + 50, "G", 11))
    b.append(arrow(lx - 30, ly + 14, lx, ly + 14, CLK_B) + text(lx - 30, ly + 9, "en", 12, "start", CLK_B, "bold"))
    b.append(f'<circle cx="{lx-4}" cy="{ly+46}" r="3.5" fill="#fff" stroke="{INK}" stroke-width="1.3"/>')
    gx, gy = 400, 62
    b.append(f'<path d="M{gx},{gy} h18 a22,22 0 0 1 0,44 h-18 z" fill="#fff" stroke="{INK}" stroke-width="1.5"/>')
    b.append(text(gx + 20, gy + 60, "AND", 11, "middle", MUTED))
    b.append(arrow(lx + 56, ly + 14, gx, gy + 12))
    b.append(poly([(lx - 30, ly + 104), (gx - 18, ly + 104), (gx - 18, gy + 34), (gx, gy + 34)], CLK_A, 2.2))
    b.append(poly([(lx - 18, ly + 104), (lx - 18, ly + 46), (lx - 8, ly + 46)], CLK_A, 2.2))
    b.append(text(lx - 32, ly + 122, "clk", 12, "start", CLK_A, "bold"))
    b.append(arrow(gx + 40, gy + 22, gx + 80, gy + 22, OK) + text(gx + 84, gy + 26, "gclk", 12, "start", OK, "bold"))
    b.append(text(gx + 84, gy + 42, "→ flops", 11, "start", MUTED))
    b.append(text(275, 228, "Stops the clock itself when en = 0.", 12))
    b.append(text(275, 244, "The latch passes en only while clk is", 12))
    b.append(text(275, 260, "low, so gclk never gets a short pulse.", 12))
    # (c) divider
    dx, dy = 575, 70
    b.append(rect(dx, dy, 70, 44, "#ffffff", INK, rx=3) + text(dx + 35, dy + 27, "÷ 4", 15, "middle", INK, "bold"))
    b.append(poly([(dx - 40, dy + 22), (dx, dy + 22)], CLK_A, 2.2) + text(dx - 42, dy + 17, "clk", 12, "start", CLK_A, "bold"))
    b.append(arrow(dx + 70, dy + 22, dx + 120, dy + 22, CLK_B) + text(dx + 74, dy + 14, "clk_div", 12, "start", CLK_B, "bold"))
    b.append(text(dx + 95, dy + 40, "→ flops", 11, "start", MUTED))
    b.append(text(530, 228, "Makes a new, slower clock", 12))
    b.append(text(530, 244, "(a generated clock) with its own", 12))
    b.append(text(530, 260, "clock tree.", 12))
    # waveforms
    ax = TimeAxis(150, 745, 0, 80)
    y0 = 300
    b.append(line(20, y0 - 18, 745, y0 - 18, GRID, 1))
    c, _ = clock(ax, 10, 5, y0)
    b.append(row_label(138, y0, "clk", "100 MHz")); b.append(c)
    b.append(row_label(138, y0 + 48, "en")); b.append(bit(ax, [(27, 1), (57, 0)], y0 + 48, 22, CLK_B))
    # plain AND: clk & en
    plain = [(27, 1), (30, 0), (35, 1), (40, 0), (45, 1), (50, 0), (55, 1), (57, 0)]
    b.append(row_label(138, y0 + 96, "clk AND en", "no latch")); b.append(bit(ax, plain, y0 + 96, 22, INK))
    for t0, t1 in ((27, 30), (55, 57)):
        b.append(rect(ax.x(t0) - 3, y0 + 90, ax.x(t1) - ax.x(t0) + 6, 34, BAD, op=0.18))
    b.append(text(ax.x(28.5), y0 + 136, "short pulses ✗", 11, "middle", BAD, "bold"))
    gclk = [(35, 1), (40, 0), (45, 1), (50, 0), (55, 1), (60, 0)]
    b.append(row_label(138, y0 + 150, "gclk", "ICG")); b.append(bit(ax, gclk, y0 + 150, 22, OK))
    b.append(text(ax.x(64), y0 + 166, "only full pulses ✔", 11, "start", OK, "bold"))
    c4, _ = clock(ax, 40, 5, y0 + 198, color=CLK_B)
    b.append(row_label(138, y0 + 198, "clk_div", "÷4, 25 MHz")); b.append(c4)
    return svg(760, y0 + 240, "".join(b))


# ---------------------------------------------------------------- figure 4: frequency vs phase
def fig_phase():
    b = []
    panels = [
        ("1 · Derived: clk_b = clk_a ÷ 4", 10, 0, 40, 1.5, 60, "always the same offset", OK, "STA ✔"),
        ("2 · Same PLL, 200 and 300 MHz", 5, 0, 10 / 3, 0.4, 20, "a small set that repeats", OK, "STA ✔"),
        ("3 · Two crystals (asynchronous)", 10, 0, 9.4, 3.0, 60, "drifts through every value", BAD, "STA ✗"),
    ]
    ph_h = 150
    for i, (title, Ta, pa, Tb, pb, win, verdict, vcol, sta) in enumerate(panels):
        y = 30 + i * ph_h
        b.append(text(20, y, title, 14, "start", INK, "bold"))
        ax = TimeAxis(90, 470, 0, win)
        ca, ra = clock(ax, Ta, pa, y + 14, 20, CLK_A)
        cb, rb = clock(ax, Tb, pb, y + 70, 20, CLK_B)
        b.append(text(80, y + 30, "clk_a", 12, "end", CLK_A, "bold") + ca)
        b.append(text(80, y + 86, "clk_b", 12, "end", CLK_B, "bold") + cb)
        lane = 0
        for r in rb:
            prev = max([a for a in ra if a <= r + 1e-9], default=None)
            if prev is None or r <= ax.t0 + 1e-9:
                continue
            ly_ = y + 44 + (lane % 2) * 12
            b.insert(0, line(ax.x(prev), y + 24, ax.x(prev), ly_, CLK_A, 1.2, "3 2").replace("/>", ' stroke-opacity="0.6"/>'))
            b.insert(0, line(ax.x(r), ly_, ax.x(r), y + 80, CLK_B, 1.2, "3 2").replace("/>", ' stroke-opacity="0.6"/>'))
            if ax.x(r) - ax.x(prev) > 9:
                b.append(arrow(ax.x(prev), ly_, ax.x(r), ly_, vcol, 2.2))
            else:
                b.append(line(ax.x(prev), ly_, ax.x(r) + 0.5, ly_, vcol, 3))
            lane += 1
        b.append(text(280, y + 112, "offset = time from the last clk_a edge to each clk_b edge", 11, "middle", MUTED))
        # offset strip
        sx0, sx1, sy0, sy1 = 520, 735, y + 10, y + 95
        b.append(rect(sx0, sy0, sx1 - sx0, sy1 - sy0, "#f9fafb", GRID))
        b.append(text(sx0 - 4, sy1, "0", 10, "end", MUTED) + text(sx0 - 4, sy0 + 8, f"{Ta:g} ns", 10, "end", MUTED))
        n = 26
        for k in range(n):
            off = (pb + k * Tb - pa) % Ta
            px = sx0 + 8 + k * (sx1 - sx0 - 16) / (n - 1)
            py = sy1 - 4 - off / Ta * (sy1 - sy0 - 8)
            b.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.3" fill="{vcol}"/>')
        b.append(text((sx0 + sx1) / 2, sy1 + 16, "offset at each clk_b edge →", 11, "middle", MUTED))
        b.append(text((sx0 + sx1) / 2, sy1 + 32, f"{verdict} · {sta}", 12, "middle", vcol, "bold"))
    return svg(760, 30 + 3 * ph_h, "".join(b))


# ---------------------------------------------------------------- figure 5: SoC clock map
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

def main():
    os.makedirs(OUT, exist_ok=True)
    figs = {
        "ch01_launch_capture.svg": fig_launch_capture(),
        "ch01_setup_hold.svg": fig_setup_hold(),
        "ch01_enable_icg_divider.svg": fig_enable_icg(),
        "ch01_phase.svg": fig_phase(),
        "ch01_soc_map.svg": fig_soc_map(),
    }
    for name, s in figs.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(s)
        print("wrote", os.path.normpath(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
