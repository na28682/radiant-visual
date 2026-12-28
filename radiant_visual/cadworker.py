"""Build a parts description into solids with CadQuery. Runs as its own process: python cadworker.py spec.json out_folder

The description is data, never code, so nothing a language model or a paper says is executed. Units are mm, z is up.
Everything above the line "# ---- app only" is also copied into the exported script, which needs only cadquery.
"""
import json
import math
import sys

import cadquery as cq


def _along(solid, axis, at):
    """Shapes are made on the origin along +z. Turn them to `axis` and move their base to `at`."""
    turn = {"z": None, "-z": ((1, 0, 0), 180), "x": ((0, 1, 0), 90), "-x": ((0, 1, 0), -90), "y": ((1, 0, 0), -90), "-y": ((1, 0, 0), 90)}[axis]
    if turn:
        solid = solid.rotate(cq.Vector(0, 0, 0), cq.Vector(*turn[0]), turn[1])
    return solid.translate(cq.Vector(*at))


def shape(f):
    k, W = f["shape"], cq.Workplane("XY")
    if k == "cylinder":
        s = W.circle(f["d"] / 2).extrude(f["h"])
    elif k == "tube":
        s = W.circle(f["d"] / 2).circle(f["id"] / 2).extrude(f["h"])
    elif k == "cone":
        s = cq.Workplane(obj=cq.Solid.makeCone(f["d1"] / 2, f["d2"] / 2, f["h"]))
    elif k == "box":
        s = W.box(f["x"], f["y"], f["z"], centered=(True, True, False))
    elif k == "sphere":
        s = W.sphere(f["d"] / 2)
    elif k == "dome":           # half an ellipsoid, flat side down
        r, h, n = f["d"] / 2, f.get("h", f["d"] / 2), 24
        pts = [(r * math.cos(math.pi / 2 * i / n), h * math.sin(math.pi / 2 * i / n)) for i in range(n)] + [(0, h)]
        s = cq.Workplane("XZ").moveTo(0, 0).lineTo(r, 0).spline(pts[1:], includeCurrent=True).close().revolve(360, (0, 0, 0), (0, 1, 0))
    elif k == "hex":
        s = W.polygon(6, f["af"] / math.cos(math.pi / 6)).extrude(f["h"])
    elif k == "torus":
        s = cq.Workplane(obj=cq.Solid.makeTorus(f["ring_d"] / 2, f["d"] / 2))
    elif k == "revolve":        # profile points are [radius, z]
        s = cq.Workplane("XZ").polyline([tuple(p) for p in f["profile"]]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    elif k == "extrude":
        s = W.polyline([tuple(p) for p in f["points"]]).close().extrude(f["h"])
    elif k == "pipe":           # round bends at the corners, or mitred ones where a bend does not fit
        P = [cq.Vector(*p) for p in f["path"]]
        path = cq.Workplane("XY").polyline([p.toTuple() for p in P])
        if len(P) > 2:
            try:
                w = path.val() if isinstance(path.val(), cq.Wire) else cq.Wire.assembleEdges(path.vals())
                path = cq.Workplane(obj=w.fillet(f.get("bend", 1.5 * f["d"]), w.Vertices()[1:-1]))
            except Exception:
                pass
        start = cq.Workplane(cq.Plane(origin=P[0].toTuple(), normal=(P[1] - P[0]).toTuple())).circle(f["d"] / 2)
        s = start.sweep(path, transition="round")
        if f.get("id"):
            s = s.cut(cq.Workplane(cq.Plane(origin=P[0].toTuple(), normal=(P[1] - P[0]).toTuple())).circle(f["id"] / 2).sweep(path, transition="round"))
        return s.val()
    else:
        raise ValueError(f"unknown shape {k}")
    s = s.val()
    if f.get("fillet") or f.get("chamfer"):
        try:
            s = s.fillet(f["fillet"], s.Edges()) if f.get("fillet") else s.chamfer(f["chamfer"], None, s.Edges())
        except Exception:
            pass            # an edge treatment that does not fit is left out
    return _along(s, f.get("axis", "z"), f.get("at", [0, 0, 0]))


def copies(f):
    """The feature's copies. Circles and grids are centred on pattern "center" (default the z axis) at the height of "at";
    only a line starts at "at" itself. On a circle, anything not upright is turned with it, so nozzles point outwards."""
    p = f.get("pattern")
    if not p:
        return [shape(f)]
    k, (cx, cy) = p["kind"], p.get("center", [0, 0])
    pipe = f["shape"] == "pipe"
    if k == "line":
        one = shape(f)
        return [one.translate(cq.Vector(i * p.get("dx", 0), i * p.get("dy", 0), i * p.get("dz", 0))) for i in range(p["n"])]
    one = shape(f if pipe else {**f, "at": [0, 0, f.get("at", [0, 0, 0])[2]]})
    if k == "circle":
        out = []
        for i in range(p["n"]):
            t = p.get("start", 0) + 360 * i / p["n"]
            if pipe or f.get("axis", "z") not in ("z", "-z"):
                c = one if pipe else one.translate(cq.Vector(p["d"] / 2, 0, 0))
                out.append(c.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), t).translate(cq.Vector(cx, cy, 0)))
            else:
                out.append(one.translate(cq.Vector(cx + p["d"] / 2 * math.cos(math.radians(t)), cy + p["d"] / 2 * math.sin(math.radians(t)), 0)))
        return out
    if k == "grid":
        spots = [((i - (p["nx"] - 1) / 2) * p["dx"], (j - (p["ny"] - 1) / 2) * p["dy"]) for i in range(p["nx"]) for j in range(p["ny"])]
    else:                       # rings of a triangular lattice, rings = 1 is the centre alone
        n = p["rings"] - 1
        spots = [(p["pitch"] * (q + r / 2), p["pitch"] * r * math.sqrt(3) / 2) for q in range(-n, n + 1) for r in range(max(-n, -q - n), min(n, -q + n) + 1)]
    return [one.translate(cq.Vector(cx + x, cy + y, 0)) for x, y in spots]


def build_part(part):
    body = None
    for f in part["features"]:
        new = copies(f)
        if f.get("op") == "cut":
            body = body.cut(*new)
        elif body is None:
            body = new[0] if len(new) == 1 else cq.Compound.makeCompound(new)
        elif len(new) > 40:             # many separate copies: fusing them one by one would take minutes
            body = cq.Compound.makeCompound([body, *new])
        else:
            body = body.fuse(*new)
    return body


def build_all(spec):
    """All solids. "holes" lists [part, other]: the other part is cut out of the part, as a drilled hole or a pocket."""
    solids, names = [build_part(p) for p in spec["parts"]], [p["name"] for p in spec["parts"]]
    for a, b in spec.get("holes", []):
        i = names.index(a)
        solids[i] = solids[i].cut(solids[names.index(b)])
    return solids


def assembly(spec, solids):
    a = cq.Assembly(name="assembly")
    for i, (p, s) in enumerate(zip(spec["parts"], solids)):
        c = p.get("color", "#8899aa").lstrip("#")
        a.add(s, name=f"{i + 1} {p['name']}".replace("/", "-"), color=cq.Color(*(int(c[k:k + 2], 16) / 255 for k in (0, 2, 4))))
    return a


# ---- app only
def _r(x, n=2):
    return round(float(x), n)


def measure(spec, solids, size):
    """Facts from the finished solids: size, volume, parts that share space, and parts that touch nothing."""
    facts, boxes = [], [s.BoundingBox() for s in solids]
    for p, s, b in zip(spec["parts"], solids, boxes):
        facts.append({"name": p["name"], "volume": _r(s.Volume(), 1), "valid": bool(s.isValid()), "pieces": len(s.Solids()),
                      "min": [_r(b.xmin), _r(b.ymin), _r(b.zmin)], "max": [_r(b.xmax), _r(b.ymax), _r(b.zmax)]})
    clash, touch, tol = [], {i: False for i in range(len(solids))}, max(0.5, size / 2000)
    for i in range(len(solids)):
        for j in range(i + 1, len(solids)):
            a, b = boxes[i], boxes[j]
            if any(lo1 > hi2 + tol or lo2 > hi1 + tol for lo1, hi1, lo2, hi2 in
                   ((a.xmin, a.xmax, b.xmin, b.xmax), (a.ymin, a.ymax, b.ymin, b.ymax), (a.zmin, a.zmax, b.zmin, b.zmax))):
                continue
            if not (touch[i] and touch[j]) and solids[i].distance(solids[j]) <= tol:
                touch[i] = touch[j] = True
            v = solids[i].intersect(solids[j]).Volume()
            if v > max(1, 0.002 * min(facts[i]["volume"], facts[j]["volume"])):
                clash.append([spec["parts"][i]["name"], spec["parts"][j]["name"], _r(v, 1)])
    loose = []
    for i, t in touch.items():
        if not t and len(solids) > 1:
            gap, j = min((solids[i].distance(s), j) for j, s in enumerate(solids) if j != i)
            loose.append([spec["parts"][i]["name"], spec["parts"][j]["name"], _r(gap, 1)])
    return facts, clash, loose


def mesh(s, size):
    v, t = s.tessellate(size / 2000, 0.12)
    lines = []
    for e in s.Edges():
        n = 1 if e.geomType() == "LINE" else 24
        try:
            pts = [e.positionAt(k / n) for k in range(n + 1)]
        except Exception:
            continue
        for a, b in zip(pts, pts[1:]):
            lines += [_r(a.x), _r(a.y), _r(a.z), _r(b.x), _r(b.y), _r(b.z)]
    return {"v": [_r(c) for p in v for c in (p.x, p.y, p.z)], "t": [i for tri in t for i in tri], "e": lines}


def outline(shape_, direction, xdir):
    """Visible edges (hidden lines removed), as polylines in mm in the view plane."""
    from OCP.BRepLib import BRepLib
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
    h = HLRBRep_Algo()
    h.Add(shape_.wrapped)
    h.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*direction), gp_Dir(*xdir))))
    h.Update()
    h.Hide()
    got, out = HLRBRep_HLRToShape(h), []
    for c in (got.VCompound(), got.Rg1LineVCompound(), got.OutLineVCompound()):
        if c is None or c.IsNull():
            continue
        BRepLib.BuildCurves3d_s(c)
        for e in cq.Shape.cast(c).Edges():
            n = 1 if e.geomType() == "LINE" else 60
            try:
                out.append([[_r(p.x), _r(p.y)] for p in (e.positionAt(k / n) for k in range(n + 1))])
            except Exception:
                continue
    return out


def drawing(solids, size):
    """Front section, top and isometric views from the solids themselves."""
    big = cq.Workplane("XY").box(4 * size, 4 * size, 8 * size).translate((0, 2 * size, 0)).val()       # keeps y >= 0
    cy = 0.0
    halves, faces = [], []
    for i, s in enumerate(solids):
        h = s.intersect(big)
        if h.Volume() > 0:
            halves.append(h)
        for f in h.Faces():
            b = f.BoundingBox()
            if abs(b.ymin - cy) < 1e-4 and abs(b.ymax - cy) < 1e-4:
                loops = []
                for w in [f.outerWire()] + f.innerWires():
                    pts = []
                    for e in w:
                        n = 1 if e.geomType() == "LINE" else 40
                        seg = [e.positionAt(k / n) for k in range(n + 1)]
                        seg = [[_r(p.x), _r(p.z)] for p in seg]
                        if pts and seg[0] != pts[-1] and seg[-1] == pts[-1]:
                            seg.reverse()
                        elif len(pts) and seg[0] != pts[-1] and pts[0] in (seg[0], seg[-1]) and len(pts) == n + 1:
                            pts.reverse()
                            if seg[0] != pts[-1]:
                                seg.reverse()
                        pts += seg
                    loops.append(pts)
                faces.append({"part": i, "loops": loops})
    whole = cq.Compound.makeCompound(solids)
    out = {"faces": faces}
    if halves:
        out["section"] = outline(cq.Compound.makeCompound(halves), (0, -1, 0), (1, 0, 0))
    out["top"] = outline(whole, (0, 0, 1), (1, 0, 0))
    out["iso"] = outline(whole, (1, -1, 0.8), (1, 1, 0))
    return out


def main(spec_path, out):
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)

    def save(name, obj):
        with open(f"{out}/{name}", "w", encoding="utf-8") as f:
            json.dump(obj, f, separators=(",", ":"))
    solids, errors = [], []
    for p in spec["parts"]:
        try:
            s = build_part(p)
            if s is None or s.Volume() <= 0:
                raise ValueError("it has no volume")
            solids.append(s)
        except Exception as e:
            errors.append(f'part "{p["name"]}" could not be built: {type(e).__name__}: {str(e)[:160]}')
    if errors:
        return save("result.json", {"errors": errors})
    if spec.get("holes"):
        solids = build_all(spec)
    b = cq.Compound.makeCompound(solids).BoundingBox()
    size = max(b.xlen, b.ylen, b.zlen)
    facts, clash, loose = measure(spec, solids, size)
    save("mesh.json", {"size": _r(size), "center": [_r((b.xmin + b.xmax) / 2), _r((b.ymin + b.ymax) / 2), _r((b.zmin + b.zmax) / 2)],
                       "parts": [{"name": p["name"], "color": p["color"], **mesh(s, size)} for p, s in zip(spec["parts"], solids)]})
    a = assembly(spec, solids)
    a.export(f"{out}/model.step")
    cq.exporters.export(cq.Workplane(obj=cq.Compound.makeCompound(solids)), f"{out}/model.stl", tolerance=size / 1500, angularTolerance=0.2)
    res = {"errors": [], "size": [_r(b.xlen), _r(b.ylen), _r(b.zlen)], "facts": facts, "clash": clash, "loose": loose}
    save("result.json", res)        # the model is usable from here on; the drawing may take longer
    try:
        save("drawing.json", drawing(solids, size))
    except Exception as e:
        res["drawing_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        save("result.json", res)


if __name__ == "__main__":
    main(*sys.argv[1:3])
