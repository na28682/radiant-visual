"""Numbered balloons with leader lines, as on an assembly drawing. The numbers are those of the parts list."""


def balloons(points, w=1000, h=750, r=17, x0=None, x1=None):
    """SVG for {number: (x, y)}. Balloons stand in the left and right margins, spread out so that none overlap."""
    x0, x1 = r + 8 if x0 is None else x0, w - r - 8 if x1 is None else x1
    sides = {x0: [], x1: []}
    for n, (x, y) in sorted(points.items(), key=lambda p: p[1][1]):
        near, far = (x0, x1) if x < w / 2 else (x1, x0)
        sides[near if len(sides[near]) <= len(points) * 0.65 else far].append((n, x, y))
    out, gap = [], 2 * r + 8
    for bx, items in sides.items():
        ys = []
        for _, _, y in items:
            ys.append(max(y, ys[-1] + gap if ys else r + 6))
        over = ys[-1] + r + 6 - h if ys else 0
        if over > 0:
            ys[-1] -= over
            for i in range(len(ys) - 2, -1, -1):
                ys[i] = min(ys[i], ys[i + 1] - gap)
        for (n, x, y), by in zip(items, ys):
            out.append(f'<path d="M{bx} {by:.0f}L{x:.0f} {y:.0f}" stroke="#fff" stroke-width="4"/><path d="M{bx} {by:.0f}L{x:.0f} {y:.0f}" stroke="#0b3a57" stroke-width="1.6"/>'
                       f'<circle cx="{x:.0f}" cy="{y:.0f}" r="3.5" fill="#0b3a57"/><circle cx="{bx}" cy="{by:.0f}" r="{r}" fill="#fff" stroke="#0b3a57" stroke-width="2"/>'
                       f'<text x="{bx}" y="{by + 5.5:.1f}" text-anchor="middle" font-family="Helvetica,Arial,sans-serif" font-size="16" font-weight="700" fill="#0b3a57">{n}</text>')
    return "".join(out)
