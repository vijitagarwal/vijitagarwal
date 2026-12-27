"""The flight path: your twelve monthly contribution totals drawn as a trajectory, redrawn from your GitHub contribution calendar.

draw(snap) -> the complete SVG text for assets/flight-path.svg. Pure function of the data; standard library only.
"""
import json
import math
import os

import kitlib
from kitlib import a_attr, a_motion, esc, fmt, rings, short

HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT = "assets/flight-path.svg"
G = kitlib.Glyphs(os.path.join(HERE, "glyphs.json"))
with open(os.path.join(HERE, "frame.json"), encoding="utf-8") as _fh:
    FRAME = json.load(_fh)

DARK = "#04060B"
PANEL, PANEL2, LINE, LINE2 = "#0A0F18", "#101827", "#1C2740", "#2E3F5F"
TXT, TXT2, MUTE = "#F4F1EA", "#CBD3E1", "#9AA9C0"
AMBER, ICE = "#FFB547", "#7FD8FF"
LT = 14.0                     # one pass of the craft along the path, then it waits at the latest month
FLY = 9.0                     # seconds the craft spends flying
FOOT = "Height is on a square-root scale, so quiet months stay visible next to the peak."


def _f(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def monotone(pts):
    """Cubic Bezier segments through pts (Fritsch-Carlson monotone interpolation: the curve never overshoots a data point, so a quiet
    month never dips below the baseline). -> [(p0, c1, c2, p1)]"""
    n = len(pts)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / math.sqrt(s)
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    return [((xs[i], ys[i]), (xs[i] + h[i] / 3, ys[i] + m[i] * h[i] / 3), (xs[i + 1] - h[i] / 3, ys[i + 1] - m[i + 1] * h[i] / 3), (xs[i + 1], ys[i + 1])) for i in range(n - 1)]


def seg_len(seg, k=32):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = seg
    px, py, tot = x0, y0, 0.0
    for j in range(1, k + 1):
        t = j / k
        u = 1 - t
        x = u ** 3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3
        y = u ** 3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3
        tot += math.hypot(x - px, y - py)
        px, py = x, y
    return tot


def label(n):
    return fmt(n) if n < 10000 else short(n)


def draw(snap, live=False):
    G.live = live
    rows, total, pk_i, pd = snap["months"], snap["total"], snap["peak_i"], snap["peak_day"]
    top = rows[pk_i]["n"] if pk_i is not None else 0
    w, M = 1000, 28
    xL, xR = 84, 952
    yb, ph = 372, 206
    h = 484
    b = f'<path d="M14,.5 H{w - .5} V{h - 14} L{w - 14},{h - .5} H.5 V14 Z" fill="{PANEL}" stroke="{LINE}" stroke-width="1"/>'
    b += f'<path d="M.5,14 L14,.5 M{w - .5},{h - 14} L{w - 14},{h - .5}" stroke="{AMBER}" stroke-width="1.8" stroke-linecap="round" fill="none"/>'

    # ---- readouts
    if pk_i is not None:
        pm = rows[pk_i]
        cards = ((fmt(total), "CONTRIBUTIONS", "last 12 months", TXT), (fmt(pm["n"]), "PEAK MONTH", f"{pm['full']} {pm['y']}", AMBER),
                 (fmt(pd["n"]), "PEAK DAY", pd["long"], TXT) if pd else ("0", "PEAK DAY", "none yet", TXT))
    else:
        cards = (("0", "CONTRIBUTIONS", "last 12 months", TXT), ("0", "PEAK MONTH", "none yet", AMBER), ("0", "PEAK DAY", "none yet", TXT))
    cw = (w - 2 * M) / 3
    for i, (num, l1, l2, col) in enumerate(cards):
        x = M + i * cw
        if i:
            b += f'<path d="M{x:.1f},34 V96" stroke="{LINE2}"/>'
        lw = max(G.adv(l1, "mb", 12.5, 1.8), G.adv(l2, "t5", 15))
        size = G.fit(num, "dp", 40, cw - 24 - 18 - lw - 14, .8, floor=.5)
        nx = round(x + 22 + G.adv(num, "dp", size, .8) + 18, 1)
        b += (G.text(round(x + 22, 1), 78, num, "dp", size, col, ls=.8) + G.text(nx, 56, l1, "mb", 12.5, TXT2, ls=1.8) + G.text(nx, 80, l2, "t5", 15, TXT2))
    b += f'<path d="M{M},112 H{w - M}" stroke="{LINE}"/>'

    # ---- plot frame: guides on a square-root scale, baseline with a tick per month
    sc = lambda v: (v / top) ** .5 if top else 0
    for v in rings(top) if top else []:
        y = yb - ph * sc(v)
        b += (f'<path d="M{xL - 20},{_f(y)} H{xR + 20}" stroke="{LINE2}" stroke-width="1" stroke-dasharray="3 7"/>'
              + G.text(xL - 30, round(y + 4.4, 1), label(v), "mo", 12.5, MUTE, "end"))
    b += f'<path d="M{xL - 20},{yb} H{xR + 20}" stroke="{LINE2}" stroke-width="1.4"/>'
    xs = [xL + i * (xR - xL) / 11 for i in range(12)]
    ys = [yb - ph * sc(r["n"]) for r in rows]
    b += f'<path d="{"".join(f"M{_f(x)},{yb}v6" for x in xs)}" stroke="{LINE2}" stroke-width="1.4"/>'
    for i, r in enumerate(rows):
        peak, zero = i == pk_i, r["n"] == 0
        b += (G.text(round(xs[i], 1), yb + 28, f"{r['abbr'].upper()} ’{str(r['y'])[-2:]}", "mo", 12.5, AMBER if peak else TXT2, "middle")
              + G.text(round(xs[i], 1), yb + 52, label(r["n"]), "mb", 15, AMBER if peak else (MUTE if zero else TXT), "middle"))

    # ---- the trajectory
    segs = monotone(list(zip(xs, ys)))
    d = f"M{_f(xs[0])},{_f(ys[0])}" + "".join(f"C{_f(s[1][0])},{_f(s[1][1])} {_f(s[2][0])},{_f(s[2][1])} {_f(s[3][0])},{_f(s[3][1])}" for s in segs)
    area = d + f"L{_f(xs[-1])},{yb}L{_f(xs[0])},{yb}Z"
    lens = [seg_len(s) for s in segs]
    tot = sum(lens) or 1.0
    prog, run = [0.0], 0.0
    for ln in lens:
        run += ln
        prog.append(run / tot)
    arrive = [.4 + p * FLY for p in prog]                                   # second at which the craft reaches each month
    b += (f'<defs><linearGradient id="fpG" x2="0" y2="1"><stop offset="0" stop-color="{AMBER}" stop-opacity=".34"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></linearGradient>'
          f'<clipPath id="fpC"><rect x="{xL - 20}" y="0" width="{xR - xL + 40}" height="{yb}"/></clipPath>'
          f'<clipPath id="fpR"><rect x="{xL - 20}" y="0" width="{xR - xL + 40}" height="{yb}">'
          f'{a_attr("width", LT, [(0, 0)] + [(arrive[i], xs[i] - xL + 20) for i in range(12)] + [(LT, xs[-1] - xL + 20)])}</rect></clipPath></defs>')
    glow = (f'<path d="{d}" fill="none" stroke="{AMBER}" stroke-opacity=".07" stroke-width="18" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{AMBER}" stroke-opacity=".14" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>')
    still = (f'<g class="nm"><g clip-path="url(#fpC)"><path d="{area}" fill="url(#fpG)"/></g>{glow}<path d="{d}" fill="none" stroke="{AMBER}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/></g>')
    motion = (f'<g class="mt"><g clip-path="url(#fpR)"><path d="{area}" fill="url(#fpG)"/>{glow}</g>'
              f'<path d="{d}" fill="none" stroke="{AMBER}" stroke-opacity=".3" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
              f'<path d="{d}" fill="none" stroke="{AMBER}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
              f'{a_attr("stroke-dashoffset", LT, [(0, 1), (.4, 1), (.4 + FLY, 0), (LT, 0)])}</path></g>')
    b += still + motion

    # ---- months: a dot each, a flash when the craft passes, the peak marked
    for i, r in enumerate(rows):
        peak = i == pk_i
        x, y = xs[i], ys[i]
        flash = (f'<g class="mt"><g opacity="0">{a_attr("opacity", LT, [(0, 0), (arrive[i] - .03, 0), (arrive[i], 1), (arrive[i] + 1.2, 0)])}'
                 f'<path d="M{_f(x)},{_f(y)} V{yb}" stroke="{AMBER}" stroke-opacity=".7" stroke-dasharray="2 5"/><circle cx="{_f(x)}" cy="{_f(y)}" r="11" fill="none" stroke="{AMBER}" stroke-width="2"/></g></g>')
        if peak:
            b += (flash + f'<path d="M{_f(x)},{_f(y + 10)} V{yb}" stroke="{AMBER}" stroke-opacity=".5" stroke-dasharray="2 5"/>'
                  f'<circle class="pls" cx="{_f(x)}" cy="{_f(y)}" r="13" fill="none" stroke="{AMBER}" stroke-opacity=".6"/>'
                  f'<circle cx="{_f(x)}" cy="{_f(y)}" r="6.5" fill="{AMBER}" stroke="{DARK}" stroke-width="2"/>')
            tag = "PEAK"
            tw_ = G.adv(tag, "mb", 12.5, 1.6) + 22
            tx = min(max(x - tw_ / 2, xL - 20), xR + 20 - tw_)
            ty = max(y - 44, 122)
            b += (f'<path d="M{_f(tx)},{_f(ty)} H{_f(tx + tw_)} V{_f(ty + 22)} H{_f(x + 5)} L{_f(x)},{_f(ty + 28)} L{_f(x - 5)},{_f(ty + 22)} H{_f(tx)}Z" fill="{AMBER}"/>'
                  + G.text(round(tx + tw_ / 2, 1), round(ty + 15.6, 1), tag, "mb", 12.5, DARK, "middle", 1.6))
        else:
            zero = r["n"] == 0
            b += (flash + f'<circle cx="{_f(x)}" cy="{_f(y)}" r="4.6" fill="{DARK}" stroke="{MUTE if zero else ICE}" stroke-width="2"/>')

    # ---- the craft: rides the path while moving, waits at the latest month
    craft = (f'<circle r="11" fill="{AMBER}" fill-opacity=".25"/><path d="M-13,0 L-6,-3.4 V3.4Z" fill="{AMBER}"/><rect x="-6" y="-3.6" width="13" height="7.2" rx="2.6" fill="#F4F1EA"/>'
             f'<rect x="-6" y="-.9" width="13" height="1.8" fill="{AMBER}"/><path d="M7,-3.6 L12,0 L7,3.6Z" fill="#B7BECC"/>')
    b += (f'<g class="mt"><g>{a_motion(LT, d, [(0, 0), (.4, 0), (.4 + FLY, 1), (LT, 1)])}<g>{craft}</g></g></g>'
          f'<g class="nm"><g transform="translate({_f(xs[-1])} {_f(ys[-1])})">{craft}</g></g>')
    b += G.text(M + 6, h - 28, FOOT, "t5", 15, MUTE)

    alt = kitlib.alt_text(snap, "Flight path").replace("12 months.", "12 months, drawn as a trajectory with one point per month.", 1)
    css = (FRAME["font_css"] if live else "") + FRAME["css"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(alt)}">'
            f'<style>{css}</style>{b}</svg>')
