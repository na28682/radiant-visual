"""Three-set Venn diagram with callout boxes. Standard library only.

Panel spec:
  sets:    [top, left, right], each {label, note?, color?}
  regions: {center: [...], top_left: [...], top_right: [...], bottom: [...]}
           top_left = top ∩ left, top_right = top ∩ right, bottom = left ∩ right
  region_titles?: {center, top_left, top_right, bottom}
"""
from .svgkit import esc, wrap, text_width, text_block, colors, arrow_marker, svg_open, FONT

W, H = 940, 700
R = 150
CENTERS = [(470, 200), (380, 340), (560, 340)]              # top, left, right
ANCHORS = {"center": (470, 305), "top_left": (408, 252), "top_right": (532, 252), "bottom": (470, 420)}
BOX = {  # x, y, w
    "top_left": (24, 96, 250),
    "top_right": (666, 96, 250),
    "center": (24, 470, 300),
    "bottom": (616, 470, 300),
}
SET_COLORS = ["red", "green", "blue"]
DEFAULT_TITLES = {"center": "In all three", "top_left": "{a} and {b}",
                  "top_right": "{a} and {c}", "bottom": "{b} and {c}"}


def render(panel, pid):
    sets = panel["sets"]
    regions = panel.get("regions", {})
    titles = dict(DEFAULT_TITLES)
    titles.update(panel.get("region_titles", {}))
    a, b, c = (s["label"] for s in sets)
    out = [svg_open(W, H, panel.get("title", "")),
           f"<defs>{arrow_marker(pid + '-ah', '#334155')}</defs>"]
    for (cx, cy), s, nm in zip(CENTERS, sets, SET_COLORS):
        _, stroke, _ = colors(s.get("color", nm))
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{stroke}" fill-opacity="0.16" '
                   f'stroke="{stroke}" stroke-width="2.2"/>')
    # set labels and notes
    lab = [(470, 118, 0), (312, 372, 1), (628, 372, 2)]
    for (x, y, i) in lab:
        s = sets[i]
        _, stroke, tcol = colors(s.get("color", SET_COLORS[i]))
        out.append(text_block([s["label"]], x, y, 19, fill=tcol, weight="700"))
        if s.get("note"):
            lines = wrap(s["note"], 118, 11.5)
            out.append(text_block(lines, x, y + 18 + len(lines) * 7, 11.5, fill=tcol, line_h=14))
    # callouts
    for key, (bx, by, bw) in BOX.items():
        items = regions.get(key)
        if not items:
            continue
        title = titles[key].format(a=a, b=b, c=c)
        txt = ", ".join(items)
        lines = wrap(txt, bw - 24, 12)
        bh = 34 + len(lines) * 16 + 12
        if key in ("center", "bottom"):
            by = H - 24 - bh
        ax, ay = ANCHORS[key]
        # connector
        tx = bx + bw / 2 if key in ("center", "bottom") else (bx + bw if key == "top_left" else bx)
        ty = by if key in ("center", "bottom") else by + bh / 2
        out.append(f'<line x1="{tx}" y1="{ty}" x2="{ax}" y2="{ay}" stroke="#334155" stroke-width="1.4" '
                   f'marker-end="url(#{pid}-ah)"/>')
        out.append(f'<circle cx="{ax}" cy="{ay}" r="3.5" fill="#334155"/>')
        out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="#FFFFFF" stroke="#334155" stroke-width="1.4"/>')
        out.append(text_block([title], bx + 12, by + 18, 12.5, anchor="start", fill="#0F172A", weight="700"))
        for k, l in enumerate(lines):
            out.append(text_block([l], bx + 12, by + 40 + k * 16, 12, anchor="start", fill="#1E293B"))
    out.append("</svg>")
    return "".join(out)
