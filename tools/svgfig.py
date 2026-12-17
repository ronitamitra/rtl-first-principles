#!/usr/bin/env python3
"""Shared SVG drawing helpers for chapter figures (no dependencies).

Every figure has a white background so it reads the same in light and dark themes.
"""
import math
import os

CDC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cdc")
OUT = os.path.join(CDC, "figures")   # legacy flat folder, for chapters not yet moved


def chapter_out(n):
    """Figures folder of chapter n: cdc/NN-<topic>/figures."""
    import glob
    hits = glob.glob(os.path.join(CDC, f"{n:02d}-*", ""))
    if len(hits) != 1:
        raise SystemExit(f"expected one cdc/{n:02d}-* folder, found {len(hits)}")
    return os.path.join(hits[0], "figures")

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


# ---------------------------------------------------------------- schematic symbols
# Every symbol is 40 px tall (gates) or 64 px tall (flops). Pin positions:
#   flop(x, y):  D = (x, y+20), Q = (x+56, y+20), clock triangle at (x, y+46)
#   gates(x, y): inputs (x, y+10) and (x, y+30), output (x+40, y+20)
#   (OR/XOR inputs end at x+4, on the curved back)
FLOP_W, FLOP_H = 56, 64


def flop(x, y, name, clk, color, name_color=None):
    """D flop: box with D, Q and a clock triangle; name above, clock name below."""
    o = rect(x, y, FLOP_W, FLOP_H, "#fff", color, rx=2)
    o += text(x + 6, y + 24, "D", 11, "start", color, "bold") + text(x + FLOP_W - 6, y + 24, "Q", 11, "end", color, "bold")
    o += f'<polyline points="{x:.1f},{y+39:.1f} {x+9:.1f},{y+46:.1f} {x:.1f},{y+53:.1f}" fill="none" stroke="{color}" stroke-width="1.5"/>'
    o += text(x + FLOP_W / 2, y - 6, name, 12, "middle", name_color or color, "bold")
    o += text(x + FLOP_W / 2, y + FLOP_H + 14, clk, 10, "middle", MUTED)
    return o


def _gate_path(d, color):
    return f'<path d="{d}" fill="#fff" stroke="{color}" stroke-width="1.6"/>'


def bubble(x, y, color):
    """Inversion bubble whose right edge touches (x, y)."""
    return f'<circle cx="{x-4:.1f}" cy="{y:.1f}" r="4" fill="#fff" stroke="{color}" stroke-width="1.5"/>'


def and_gate(x, y, color, inv_lower=False, inv_upper=False):
    o = _gate_path(f"M{x},{y} L{x+20},{y} A20,20 0 0 1 {x+20},{y+40} L{x},{y+40} Z", color)
    if inv_upper:
        o += bubble(x, y + 10, color)
    if inv_lower:
        o += bubble(x, y + 30, color)
    return o


def or_gate(x, y, color):
    return _gate_path(f"M{x},{y} Q{x+28},{y} {x+40},{y+20} Q{x+28},{y+40} {x},{y+40} Q{x+12},{y+20} {x},{y} Z", color)


def xor_gate(x, y, color):
    return (or_gate(x, y, color)
            + f'<path d="M{x-6},{y} Q{x+6},{y+20} {x-6},{y+40}" fill="none" stroke="{color}" stroke-width="1.6"/>')


def wire(pts, color, w=1.8):
    return poly(pts, color, w)


def dot(x, y, color):
    """Junction dot where a net branches."""
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{color}"/>'


def boundary(x, y0, y1, marks=()):
    """Red dashed clock-domain boundary, with an ✕ where each crossing net passes it."""
    o = line(x, y0, x, y1, BAD, 1.6, "5 4")
    for ym in marks:
        o += text(x, ym - 6, "✕", 12, "middle", BAD, "bold")
    return o


def mux(x, y, color, sel_label=None):
    """2:1 mux, 60 px tall. Inputs 0 = (x, y+18), 1 = (x, y+42); output (x+28, y+30);
    select pin at (x+14, y+55), on the slanted bottom edge."""
    o = f'<polygon points="{x},{y} {x+28},{y+10} {x+28},{y+50} {x},{y+60}" fill="#fff" stroke="{color}" stroke-width="1.6"/>'
    o += text(x + 4, y + 22, "0", 10, "start", color, "bold") + text(x + 4, y + 46, "1", 10, "start", color, "bold")
    if sel_label:
        o += text(x + 18, y + 72, sel_label, 10, "start", MUTED)
    return o


def bus_wire(pts, color, width_label=None, at=0):
    """Thick multi-bit wire with a width slash on segment `at`."""
    o = poly(pts, color, 3.6)
    if width_label:
        (x1, y1), (x2, y2) = pts[at], pts[at + 1]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        o += line(mx - 5, my + 7, mx + 5, my - 7, color, 1.6)
        o += text(mx + 7, my - 6, width_label, 10, "start", color)
    return o
