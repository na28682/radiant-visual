"""Small SVG helpers: text measuring, wrapping, colours. Standard library only."""
import html

FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
CHAR_W = 0.56          # average character width as a fraction of font size


def esc(s):
    return html.escape(str(s), quote=True)


def text_width(s, size, bold=False):
    return len(str(s)) * size * CHAR_W * (1.07 if bold else 1.0)


def wrap(text, max_w, size, bold=False):
    """Greedy word wrap. Returns a list of lines that fit max_w where possible."""
    out = []
    for para in str(text).split("\n"):
        words = para.split()
        if not words:
            out.append("")
            continue
        line = words[0]
        for w in words[1:]:
            if text_width(line + " " + w, size, bold) <= max_w:
                line += " " + w
            else:
                out.append(line)
                line = w
        out.append(line)
    return out or [""]


# name -> (tint fill, stroke, text)
PALETTE = {
    "gray":   ("#EEF2F7", "#64748B", "#1E293B"),
    "red":    ("#FDE8E8", "#DC2626", "#7F1D1D"),
    "orange": ("#FFF1DE", "#EA8A12", "#7C3F00"),
    "green":  ("#E3F6EA", "#16A34A", "#14532D"),
    "blue":   ("#E3EEFD", "#2563EB", "#1E3A8A"),
    "purple": ("#F1E8FD", "#7C3AED", "#4C1D95"),
    "teal":   ("#DDF5F3", "#0D9488", "#134E4A"),
    "black":  ("#E5E7EB", "#111827", "#111827"),
}
KIND_COLOR = {"process": "gray", "input": "orange", "output": "green",
              "decision": "purple", "start": "blue", "note": "gray"}


def colors(name_or_kind, fallback="gray"):
    if name_or_kind in PALETTE:
        return PALETTE[name_or_kind]
    if name_or_kind in KIND_COLOR:
        return PALETTE[KIND_COLOR[name_or_kind]]
    return PALETTE[fallback]


def text_block(lines, x, y_center, size, anchor="middle", fill="#1E293B",
               weight="400", line_h=None, italic=False):
    """Vertically centred multi-line <text>."""
    line_h = line_h or size * 1.25
    n = len(lines)
    y0 = y_center - (n - 1) * line_h / 2 + size * 0.34
    style = ' font-style="italic"' if italic else ""
    spans = "".join(
        f'<tspan x="{x:.1f}" y="{y0 + i * line_h:.1f}">{esc(l)}</tspan>'
        for i, l in enumerate(lines))
    return (f'<text text-anchor="{anchor}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}"{style}>{spans}</text>')


def arrow_marker(mid, color):
    return (f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            f'markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')


def svg_open(w, h, title=""):
    t = f"<title>{esc(title)}</title>" if title else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" '
            f'width="100%" style="max-width:{w:.0f}px;height:auto" role="img">{t}')
