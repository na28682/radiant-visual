"""Horizontal bar chart with linear or log axis. Standard library only.

Panel spec: scale: linear|log, unit: "%", axis_max?, items: [{label, value, note?, group?}]
"""
import math
from .svgkit import esc, wrap, text_width, text_block, svg_open, FONT, PALETTE

W = 640
LABEL_W = 230
BAR_X = LABEL_W + 20
BAR_W = 330
ROW_H = 44
GROUP_COLORS = ["blue", "green", "orange", "purple", "red", "teal"]


def _fmt(v):
    return f"{v:g}"


def render(panel, pid):
    items = panel["items"]
    unit = panel.get("unit", "")
    log = panel.get("scale", "linear") == "log"
    vals = [float(i["value"]) for i in items]
    if log:
        lo = 10 ** math.floor(math.log10(min(vals)) - 1)
        hi = 10 ** math.ceil(math.log10(max(vals)))
        span = math.log10(hi) - math.log10(lo)
        pos = lambda v: (math.log10(v) - math.log10(lo)) / span
        ticks = [10 ** k for k in range(int(math.log10(lo)), int(math.log10(hi)) + 1)]
    else:
        hi = float(panel.get("axis_max") or max(vals))
        step = 25 if hi <= 100 else 10 ** math.floor(math.log10(hi))
        hi = math.ceil(hi / step) * step if not panel.get("axis_max") else hi
        pos = lambda v: v / hi
        ticks = [k * step for k in range(int(hi // step) + 1)]
    groups = []
    for i in items:
        g = i.get("group")
        if g not in groups:
            groups.append(g)
    gcol = {g: GROUP_COLORS[k % len(GROUP_COLORS)] for k, g in enumerate(groups)}
    top = 34
    H = top + len(items) * ROW_H + 54
    o = [svg_open(W, H, panel.get("title", ""))]
    for t in ticks:
        x = BAR_X + pos(t) * BAR_W
        o.append(f'<line x1="{x:.1f}" y1="{top - 8}" x2="{x:.1f}" y2="{H - 44}" stroke="#E2E8F0" stroke-width="1"/>')
        o.append(f'<text x="{x:.1f}" y="{H - 30}" text-anchor="middle" font-family="{FONT}" font-size="11" '
                 f'fill="#64748B">{_fmt(t)}</text>')
    axis_label = (unit + (" (log scale)" if log else "")).strip()
    if axis_label:
        o.append(f'<text x="{BAR_X + BAR_W / 2}" y="{top - 14}" text-anchor="middle" font-family="{FONT}" '
                 f'font-size="11" fill="#64748B">{esc(axis_label)}</text>')
    for k, it in enumerate(items):
        y = top + k * ROW_H
        _, stroke, tcol = PALETTE[gcol[it.get("group")]]
        fill = PALETTE[gcol[it.get("group")]][1]
        lines = wrap(it["label"], LABEL_W, 12.5, bold=True)
        sub = wrap(it["note"], LABEL_W, 11) if it.get("note") else []
        o.append(text_block(lines + [], LABEL_W, y + ROW_H / 2 - (len(sub) * 6), 12.5, anchor="end",
                            fill="#0F172A", weight="600", line_h=14))
        if sub:
            o.append(text_block(sub, LABEL_W, y + ROW_H / 2 + len(lines) * 7 + 2, 11, anchor="end",
                                fill="#64748B", line_h=13))
        w = max(3, pos(float(it["value"])) * BAR_W)
        o.append(f'<rect x="{BAR_X}" y="{y + 8}" width="{w:.1f}" height="{ROW_H - 18}" rx="5" fill="{fill}" fill-opacity="0.85"/>')
        o.append(f'<text x="{BAR_X + w + 8:.1f}" y="{y + ROW_H / 2 + 4}" font-family="{FONT}" font-size="13" '
                 f'font-weight="700" fill="#0F172A">{_fmt(float(it["value"]))}{esc(unit)}</text>')
    if len([g for g in groups if g]) > 1:
        lx = BAR_X
        for g in groups:
            if not g:
                continue
            o.append(f'<rect x="{lx}" y="{H - 10}" width="9" height="9" rx="2" fill="{PALETTE[gcol[g]][1]}"/>'
                     f'<text x="{lx + 14}" y="{H - 2}" font-family="{FONT}" font-size="10.5" fill="#475569">{esc(g)}</text>')
            lx += 24 + text_width(g, 10.5)
    o.append("</svg>")
    return "".join(o)
