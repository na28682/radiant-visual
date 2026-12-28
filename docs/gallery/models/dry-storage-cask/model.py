"""CadQuery model exported by RADIANT-Visual. Change the numbers in SPEC (mm) and run it again:
    pip install cadquery
    python model.py            writes model.step
A concept model: check every dimension before use."""
import json
import math

SPEC = json.loads(r'''
{
 "title": "Canister in concrete overpack",
 "parts": [
  {
   "name": "Concrete overpack",
   "color": "#4b93bf",
   "features": [
    {
     "op": "add",
     "shape": "tube",
     "d": 3000,
     "id": 1900,
     "h": 5000,
     "at": [
      0,
      0,
      0
     ],
     "axis": "z"
    },
    {
     "op": "cut",
     "shape": "box",
     "x": 1700,
     "y": 1700,
     "z": 5000,
     "at": [
      650,
      0,
      0
     ],
     "axis": "z"
    }
   ]
  },
  {
   "name": "Steel liner",
   "color": "#e39a3b",
   "features": [
    {
     "op": "add",
     "shape": "tube",
     "d": 1900,
     "id": 1860,
     "h": 5000,
     "at": [
      0,
      0,
      0
     ],
     "axis": "z"
    },
    {
     "op": "cut",
     "shape": "box",
     "x": 1700,
     "y": 1700,
     "z": 5000,
     "at": [
      650,
      0,
      0
     ],
     "axis": "z"
    }
   ]
  },
  {
   "name": "Canister shell",
   "color": "#7a9e6b",
   "features": [
    {
     "op": "add",
     "shape": "tube",
     "d": 1700,
     "id": 1650,
     "h": 4400,
     "at": [
      0,
      0,
      300
     ],
     "axis": "z"
    }
   ]
  },
  {
   "name": "Fuel bundle envelope",
   "color": "#c45b4a",
   "features": [
    {
     "op": "add",
     "shape": "box",
     "x": 220,
     "y": 220,
     "z": 4000,
     "at": [
      -360,
      -360,
      500
     ],
     "axis": "z",
     "pattern": {
      "kind": "grid",
      "nx": 4,
      "ny": 4,
      "dx": 240,
      "dy": 240
     }
    }
   ]
  },
  {
   "name": "Canister lid",
   "color": "#8d7bb8",
   "features": [
    {
     "op": "add",
     "shape": "cylinder",
     "d": 1700,
     "h": 80,
     "at": [
      0,
      0,
      4700
     ],
     "axis": "z"
    },
    {
     "op": "cut",
     "shape": "cylinder",
     "d": 30,
     "h": 80,
     "at": [
      0,
      0,
      4700
     ],
     "axis": "z",
     "pattern": {
      "kind": "circle",
      "n": 16,
      "d": 1540
     }
    }
   ]
  },
  {
   "name": "Lid bolts",
   "color": "#b9b5aa",
   "features": [
    {
     "op": "add",
     "shape": "cylinder",
     "d": 24,
     "h": 140,
     "at": [
      0,
      0,
      4660
     ],
     "axis": "z",
     "pattern": {
      "kind": "circle",
      "n": 16,
      "d": 1540
     }
    }
   ]
  }
 ]
}
''')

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


if __name__ == "__main__":
    assembly(SPEC, build_all(SPEC)).export("model.step")
