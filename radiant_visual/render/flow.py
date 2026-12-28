"""Layered flowchart renderer (top-to-bottom). Standard library only.

Panel spec:
  nodes: [{id, label, sub?, kind?, color?, layer?, order?}]
  edges: [{from, to, label?, style?: solid|dashed|loop|link, side?: left|right, both?: bool}]
  groups: [{label, nodes: [ids], color?}]
Rules: edges between nodes on the same layer are drawn sideways. Edges that point
"upwards" (or style 'loop') are drawn as loops around the side of the chart.
"""
from .svgkit import (esc, wrap, text_width, text_block, colors, arrow_marker,
                     svg_open, FONT)

FS = 13          # node font size
SUB = 11.5
PAD_X, PAD_Y = 14, 10
MAX_W = 190
GAP_X = 34
GAP_Y = 58


class N:
    def __init__(self, d, dummy=False):
        self.id = d["id"]
        self.d = d
        self.dummy = dummy
        self.kind = d.get("kind", "process")
        self.layer = d.get("layer")
        self.order_hint = d.get("order")
        self.x = self.y = 0.0
        if dummy:
            self.w = self.h = 10
            self.lines, self.sub = [], []
            return
        self.lines = wrap(d["label"], MAX_W - 2 * PAD_X, FS, bold=True)
        self.sub = wrap(d["sub"], MAX_W - 2 * PAD_X, SUB) if d.get("sub") else []
        tw = max([text_width(l, FS, True) for l in self.lines] +
                 [text_width(l, SUB) for l in self.sub] + [40])
        th = len(self.lines) * FS * 1.25 + len(self.sub) * SUB * 1.25
        if self.kind == "decision":
            self.w = tw * 1.45 + 34
            self.h = th * 1.55 + 28
        else:
            self.w = tw + 2 * PAD_X
            self.h = th + 2 * PAD_Y
        self.w = max(self.w, 70)
        self.h = max(self.h, 34)


def _classify(nodes, edges):
    """Split edges into forward / side / loop / link and assign layers."""
    ids = list(nodes)
    fwd, loop, link = [], [], []
    for e in edges:
        st = e.get("style", "solid")
        if st == "link":
            link.append(e)
        elif st == "loop":
            loop.append(e)
        else:
            fwd.append(e)
    layer = {i: nodes[i].layer for i in ids if nodes[i].layer is not None}
    # auto-detect cycles among forward edges with DFS
    adj = {i: [] for i in ids}
    for e in fwd:
        adj[e["from"]].append(e)
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for e in adj[u]:
            v = e["to"]
            if state.get(v) == 1:
                back.add(id(e))
            elif state.get(v) is None:
                dfs(v)
        state[u] = 2
    for i in ids:
        if state.get(i) is None:
            dfs(i)
    dag = []
    for e in fwd:
        (loop if id(e) in back else dag).append(e)
    # longest-path layering over the DAG, respecting hints
    indeg = {i: 0 for i in ids}
    for e in dag:
        indeg[e["to"]] += 1
    order, q = [], [i for i in ids if indeg[i] == 0]
    indeg2 = dict(indeg)
    while q:
        u = q.pop(0)
        order.append(u)
        for e in dag:
            if e["from"] == u:
                indeg2[e["to"]] -= 1
                if indeg2[e["to"]] == 0:
                    q.append(e["to"])
    for u in order:
        if u in layer:
            continue
        preds = [layer[e["from"]] for e in dag if e["to"] == u and e["from"] in layer]
        layer[u] = (max(preds) + 1) if preds else 0
    for i in ids:
        layer.setdefault(i, 0)
    remap = {v: k for k, v in enumerate(sorted(set(layer.values())))}   # no empty layers
    layer = {i: remap[v] for i, v in layer.items()}
    fwd2, side = [], []
    for e in dag:
        a, b = layer[e["from"]], layer[e["to"]]
        if a == b:
            side.append(e)
        elif a > b:
            loop.append(e)
        else:
            fwd2.append(e)
    return layer, fwd2, side, loop, link


def layout(panel):
    nodes = {n["id"]: N(n) for n in panel["nodes"]}
    edges = panel.get("edges", [])
    layer, fwd, side, loop, link = _classify(nodes, edges)
    for i, n in nodes.items():
        n.layer = layer[i]
    # dummy nodes for long forward edges
    chains = {}
    allnodes = dict(nodes)
    for k, e in enumerate(fwd):
        a, b = e["from"], e["to"]
        chain = [a]
        for L in range(layer[a] + 1, layer[b]):
            did = f"_d{k}_{L}"
            dn = N({"id": did}, dummy=True)
            dn.layer = L
            allnodes[did] = dn
            chain.append(did)
        chain.append(b)
        chains[id(e)] = chain
    nl = max(n.layer for n in allnodes.values()) + 1
    layers = [[] for _ in range(nl)]
    idx = {i: k for k, i in enumerate(allnodes)}
    for i, n in allnodes.items():
        layers[n.layer].append(n)
    # neighbours through chains
    up = {i: [] for i in allnodes}
    down = {i: [] for i in allnodes}
    for ch in chains.values():
        for u, v in zip(ch, ch[1:]):
            down[u].append(v)
            up[v].append(u)
    # ordering
    pos = {}
    for L in layers:
        hinted = any(n.order_hint is not None for n in L)
        if hinted:
            L.sort(key=lambda n: (n.order_hint if n.order_hint is not None else 999, idx[n.id]))
        else:
            L.sort(key=lambda n: idx[n.id])
        for k, n in enumerate(L):
            pos[n.id] = k
    for _ in range(4):
        for li in range(1, nl):
            L = layers[li]
            if any(n.order_hint is not None for n in L):
                continue
            L.sort(key=lambda n: (sum(pos[u] for u in up[n.id]) / len(up[n.id])
                                  if up[n.id] else pos[n.id]))
            for k, n in enumerate(L):
                pos[n.id] = k
    # x coordinates
    for L in layers:
        total = sum(n.w for n in L) + GAP_X * (len(L) - 1)
        x = -total / 2
        for n in L:
            n.x = x + n.w / 2
            x += n.w + GAP_X
    for it in range(10):
        seq = list(range(1, nl)) if it % 2 == 0 else list(range(nl - 2, -1, -1))
        for li in seq:
            L = layers[li]
            nb = up if it % 2 == 0 else down
            want = []
            for n in L:
                ns = [allnodes[j] for j in nb[n.id]]
                want.append(sum(m.x for m in ns) / len(ns) if ns else n.x)
            for n, wx in zip(L, want):
                n.x = n.x * 0.35 + wx * 0.65
            for k in range(1, len(L)):
                mn = L[k - 1].x + (L[k - 1].w + L[k].w) / 2 + GAP_X
                if L[k].x < mn:
                    L[k].x = mn
            for k in range(len(L) - 2, -1, -1):
                mx = L[k + 1].x - (L[k + 1].w + L[k].w) / 2 - GAP_X
                if L[k].x > mx:
                    L[k].x = mx
    # y coordinates (extra room for edge labels)
    y = 0.0
    has_label = {}
    for e in fwd:
        has_label[layer[e["from"]]] = has_label.get(layer[e["from"]], False) or bool(e.get("label"))
    layer_y = []
    for li, L in enumerate(layers):
        h = max(n.h for n in L)
        layer_y.append(y + h / 2)
        for n in L:
            n.y = y + h / 2
        y += h + GAP_Y + (16 if has_label.get(li) else 0)
    return nodes, allnodes, layers, chains, fwd, side, loop, link, layer


def _rounded_poly(pts, r=10):
    """Polyline with rounded corners as an SVG path."""
    if len(pts) < 3:
        return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        def toward(ax, ay, bx, by, dist):
            dx, dy = bx - ax, by - ay
            ln = (dx * dx + dy * dy) ** 0.5 or 1
            k = min(dist, ln / 2) / ln
            return ax + dx * k, ay + dy * k
        sx, sy = toward(x1, y1, x0, y0, r)
        ex, ey = toward(x1, y1, x2, y2, r)
        d += f" L{sx:.1f},{sy:.1f} Q{x1:.1f},{y1:.1f} {ex:.1f},{ey:.1f}"
    d += f" L{pts[-1][0]:.1f},{pts[-1][1]:.1f}"
    return d


def render(panel, pid):
    nodes, allnodes, layers, chains, fwd, side, loop, link, layer = layout(panel)
    real = [n for n in allnodes.values() if not n.dummy]
    minx = min(n.x - n.w / 2 for n in real)
    maxx = max(n.x + n.w / 2 for n in real)
    miny = min(n.y - n.h / 2 for n in real)
    maxy = max(n.y + n.h / 2 for n in real)
    n_loops = len(loop)
    margin_side = 34 + 26 * max(1, (n_loops + 1) // 2) if n_loops else 24
    for g in panel.get("groups", []):
        margin_side = max(margin_side, 36)
    # loop routing lanes
    lanes = {"left": 0, "right": 0}
    loop_paths = []
    for e in loop:
        a, b = allnodes[e["from"]], allnodes[e["to"]]
        sd = e.get("side") or ("right" if a.x >= b.x or len(loop) == 1 else "left")
        if sd == "left" and sum(1 for x in loop if x.get("side") == "left") == 0 and len(loop) > 1:
            pass
        lanes[sd] += 1
        lo, hi = sorted((layer[a.id], layer[b.id]))
        between = [n for n in real if lo <= n.layer <= hi]
        if sd == "right":
            X = max(n.x + n.w / 2 for n in between) + 22 * lanes[sd] + 8
            xs, xt = a.x + a.w / 2, b.x + b.w / 2
            pts = [(xs, a.y), (X, a.y), (X, b.y), (xt, b.y)]
        else:
            X = min(n.x - n.w / 2 for n in between) - 22 * lanes[sd] - 8
            xs, xt = a.x - a.w / 2, b.x - b.w / 2
            pts = [(xs, a.y), (X, a.y), (X, b.y), (xt, b.y)]
        loop_paths.append((e, pts, X, sd))
        minx = min(minx, X - 14) if sd == "left" else minx
        maxx = max(maxx, X + 14) if sd == "right" else maxx
    pad = 26
    # groups (computed in layout space, drawn after the offset is known)
    group_rects = []
    for g in panel.get("groups", []):
        mem = [nodes[i] for i in g["nodes"] if i in nodes]
        if not mem:
            continue
        gx0 = min(n.x - n.w / 2 for n in mem) - 16
        gx1 = max(n.x + n.w / 2 for n in mem) + 16
        gy0 = min(n.y - n.h / 2 for n in mem) - 26
        gy1 = max(n.y + n.h / 2 for n in mem) + 14
        group_rects.append((gx0, gy0, gx1, gy1, g.get("label"), colors(g.get("color", "orange"))[1]))
        minx, maxx = min(minx, gx0), max(maxx, gx1)
        miny, maxy = min(miny, gy0), max(maxy, gy1)
    W = (maxx - minx) + 2 * pad
    H = (maxy - miny) + 2 * pad
    ox, oy = -minx + pad, -miny + pad
    group_svg = ""
    for gx0, gy0, gx1, gy1, glabel, stroke in group_rects:
        group_svg += (f'<rect x="{gx0 + ox:.1f}" y="{gy0 + oy:.1f}" width="{gx1 - gx0:.1f}" height="{gy1 - gy0:.1f}" '
                      f'rx="16" fill="none" stroke="{stroke}" stroke-width="1.6" stroke-dasharray="7 5"/>')
        if glabel:
            group_svg += (f'<text x="{gx0 + ox + 12:.1f}" y="{gy0 + oy + 16:.1f}" font-family="{FONT}" font-size="11.5" '
                          f'font-weight="600" fill="{stroke}">{esc(glabel)}</text>')
    # ports: spread connection points along node edges
    out_cnt, in_cnt = {}, {}
    for e in fwd:
        ch = chains[id(e)]
        out_cnt.setdefault(ch[0], []).append((allnodes[ch[1]].x, id(e)))
        in_cnt.setdefault(ch[-1], []).append((allnodes[ch[-2]].x, id(e)))
    def port(table, nid, eid, n):
        lst = sorted(table.get(nid, []))
        k = [i for i, (_, x) in enumerate(lst) if x == eid]
        if not lst or not k:
            return n.x
        span = min(n.w * 0.6, 28 * (len(lst) - 1))
        if len(lst) == 1:
            return n.x
        return n.x - span / 2 + span * k[0] / (len(lst) - 1)
    defs, body = [], []
    markers = {}
    def mk(color):
        if color not in markers:
            markers[color] = f"{pid}-m{len(markers)}"
            defs.append(arrow_marker(markers[color], color))
        return markers[color]
    labels = []
    def stroke_of(e):
        return "#475569"
    def path_el(d, e, color="#475569", both=False):
        dash = ' stroke-dasharray="6 4"' if e.get("style") == "dashed" or e.get("style") == "link" else ""
        ms = f' marker-end="url(#{mk(color)})"'
        if both:
            ms += f' marker-start="url(#{mk(color)})"'
        return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.6"{dash}{ms}/>'
    for e in fwd:
        ch = chains[id(e)]
        a, b = allnodes[ch[0]], allnodes[ch[-1]]
        x0 = port(out_cnt, ch[0], id(e), a)
        x1 = port(in_cnt, ch[-1], id(e), b)
        pts = [(x0 + ox, a.y + a.h / 2 + oy)]
        for m in ch[1:-1]:
            dn = allnodes[m]
            pts.append((dn.x + ox, dn.y + oy))
        pts.append((x1 + ox, b.y - b.h / 2 + oy - 1))
        d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            ym = (ya + yb) / 2
            d += f" C{xa:.1f},{ym:.1f} {xb:.1f},{ym:.1f} {xb:.1f},{yb:.1f}"
        body.append(path_el(d, e, both=e.get("both", False)))
        if e.get("label"):
            labels.append((pts[0][0] * 0.5 + pts[1][0] * 0.5, (pts[0][1] + pts[1][1]) / 2 - 2, e["label"]))
    for e in side + link:
        a, b = allnodes[e["from"]], allnodes[e["to"]]
        if a.layer != b.layer:
            continue
        l, r = (a, b) if a.x < b.x else (b, a)
        x0, x1 = l.x + l.w / 2 + ox, r.x - r.w / 2 + ox
        y = (a.y + b.y) / 2 + oy
        if (a is r) and e.get("style") != "link":
            x0, x1 = x1, x0
        body.append(path_el(f"M{x0:.1f},{y:.1f} L{x1:.1f},{y:.1f}", e, both=e.get("both", False) or e.get("style") == "link"))
        if e.get("label"):
            labels.append(((x0 + x1) / 2, y - 7, e["label"]))
    for e, pts, X, sd in loop_paths:
        p2 = [(x + ox, y + oy) for x, y in pts]
        body.append(path_el(_rounded_poly(p2, 12), e, "#B45309"))
        if e.get("label"):
            labels.append((p2[1][0] + (14 if sd == "right" else -14), (p2[1][1] + p2[2][1]) / 2, e["label"]))
    node_svg = []
    for n in real:
        fill, stroke, tcol = colors(n.d.get("color") or n.kind)
        cx, cy = n.x + ox, n.y + oy
        if n.kind == "decision":
            shape = (f'<polygon points="{cx:.1f},{cy - n.h / 2:.1f} {cx + n.w / 2:.1f},{cy:.1f} '
                     f'{cx:.1f},{cy + n.h / 2:.1f} {cx - n.w / 2:.1f},{cy:.1f}" fill="{fill}" '
                     f'stroke="{stroke}" stroke-width="1.8"/>')
        else:
            rx = n.h / 2 if n.kind == "start" else 9
            shape = (f'<rect x="{cx - n.w / 2:.1f}" y="{cy - n.h / 2:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" '
                     f'rx="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        total_lines = len(n.lines) * FS * 1.25 + len(n.sub) * SUB * 1.25
        top = cy - total_lines / 2
        t = text_block(n.lines, cx, top + len(n.lines) * FS * 1.25 / 2, FS, fill=tcol, weight="600", line_h=FS * 1.25)
        if n.sub:
            t += text_block(n.sub, cx, top + len(n.lines) * FS * 1.25 + len(n.sub) * SUB * 1.25 / 2, SUB,
                            fill=tcol, line_h=SUB * 1.25, italic=True)
        node_svg.append(f"<g>{shape}{t}</g>")
    label_svg = ""
    for x, y, txt in labels:
        w = text_width(txt, 11, True) + 10
        label_svg += (f'<rect x="{x - w / 2:.1f}" y="{y - 9:.1f}" width="{w:.1f}" height="16" rx="8" fill="#FFFFFF" '
                      f'stroke="#CBD5E1" stroke-width="0.8"/>'
                      f'<text x="{x:.1f}" y="{y + 3:.1f}" text-anchor="middle" font-family="{FONT}" font-size="11" '
                      f'font-weight="700" fill="#334155">{esc(txt)}</text>')
    return (svg_open(W, H, panel.get("title", "")) + f"<defs>{''.join(defs)}</defs>"
            + group_svg + "".join(body) + "".join(node_svg) + label_svg + "</svg>")


def overlaps(panel):
    """Layout self-check: returns pairs of real nodes whose boxes overlap."""
    nodes, allnodes, *_ = layout(panel)
    real = [n for n in allnodes.values() if not n.dummy]
    bad = []
    for i, a in enumerate(real):
        for b in real[i + 1:]:
            if abs(a.x - b.x) < (a.w + b.w) / 2 - 1 and abs(a.y - b.y) < (a.h + b.h) / 2 - 1:
                bad.append((a.id, b.id))
    return bad
