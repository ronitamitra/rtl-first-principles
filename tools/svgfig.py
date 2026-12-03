#!/usr/bin/env python3
"""Shared SVG drawing helpers for chapter figures (no dependencies).

Every figure has a white background so it reads the same in light and dark themes.
"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cdc", "figures")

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
