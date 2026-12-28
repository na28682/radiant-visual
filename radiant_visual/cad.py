"""Real CAD models: a parts description from the language model, built by cadworker.py with CadQuery in its own process.

The idea of describing CAD in a form that a language model writes well, building it, and feeding build errors back, follows
Text-to-CadQuery (arXiv 2505.06507). Here the model writes data instead of code, so nothing it says is executed.
"""
import hashlib
import json
import os
import re
import subprocess
import sys

from . import grounding
from .callouts import balloons
from .render.svgkit import esc

NEED = {"cylinder": ("d", "h"), "tube": ("d", "id", "h"), "cone": ("d1", "d2", "h"), "box": ("x", "y", "z"), "sphere": ("d",), "dome": ("d",),
        "hex": ("af", "h"), "torus": ("ring_d", "d"), "revolve": (), "extrude": ("h",), "pipe": ("d",)}
OPTIONAL = ("fillet", "chamfer", "bend", "id", "h")
PATTERN = {"circle": ("n", "d"), "grid": ("nx", "ny", "dx", "dy"), "hex": ("rings", "pitch"), "line": ("n",)}
COLORS = ("#4b93bf", "#e39a3b", "#7a9e6b", "#c45b4a", "#8d7bb8", "#b9b5aa", "#3f7f8c", "#d3b94f", "#7d8b97", "#a86c8c", "#5f8fd0", "#94784f")
TO_MM = {"mm": 1, "cm": 10, "m": 1000, "in": 25.4, "inch": 25.4, "inches": 25.4, "ft": 304.8, "feet": 304.8, "foot": 304.8}
FILES = {"model.step": "application/step", "model.stl": "model/stl", "model.py": "text/x-python", "mesh.json": "application/json",
         "openmc_model.py": "text/x-python"}
KEY = re.compile(r"[0-9a-f]{16}")

DOC = '''Type "cad", a buildable 3D assembly:
{"id": slug, "type": "cad", "title": str, "caption": str (one sentence on what to look at),
 "parts": [{"name": str, "function": str (under 12 words), "material": str, "features": [feature, ...]}]   (3 to 16 parts),
 "key_dims": [{"name": str, "as_written": str (number and unit as in the quote, e.g. "68 in"), "part": str (exact part name), "measure": "x" | "y" | "z" | "diameter" | "length" | "wall" | null}]
             (up to 10. x, y, z: overall size of that whole part, copies included. diameter, length: of one feature. wall: thickness between an outer and an inner diameter. null: anything else, such as a gap. Lengths only, no torques or volumes),
 "imagined": [str] (1 to 5 short points: dimensions and shapes that the passages do not give), "evidence": [...]}
Units are mm, z is up, the assembly stands on z = 0 and is centred on x = y = 0. Convert the papers' units.
A feature is {"op": "add" | "cut", "shape": ..., sizes, "at": [x, y, z], "axis": "z" | "-z" | "x" | "-x" | "y" | "-y", "pattern"?: {...}}. The first one is "add".
Shapes and sizes ("at" is the centre of the base face; the shape grows along "axis"):
 A box is centred on "at" in x and y, like every other shape: "at" is never a corner.
 cylinder d,h | tube d,id,h | cone d1,d2,h | box x,y,z | hex af,h (across flats) | dome d,h (half ellipsoid, flat side at the base)
 sphere d ("at" is its centre) | torus ring_d,d (centre) | extrude points [[x,y],...],h | revolve profile [[radius,z],...] (closed, about z)
 pipe d,id?,path [[x,y,z],...],bend? (absolute points, no "at")
 Any solid may have "fillet" or "chamfer" in mm.
Patterns copy the feature: {"kind":"circle","n","d"} on a circle of diameter d | {"kind":"grid","nx","ny","dx","dy"} | {"kind":"hex","rings","pitch"} |
 {"kind":"line","n","dx","dy","dz"}. Circle, grid and hex patterns are centred on the z axis, so "at" gives only their height: [0, 0, z]. Add "center": [x, y]
 to centre one elsewhere. A line starts at "at". Around a circle, a feature with axis "x" points outwards at every copy.
Building rules:
 a. Parts touch but never share space. Where one passes through another, cut the hole. A bolt needs a hole in every part it crosses. Hollow parts are really hollow.
    Work out where each part begins and ends in x, y and z, and check it against its neighbours. The corner of a square inside a round shell is
    at 0.707 times its width from the centre; a grid of n boxes is (n - 1) * dx + x wide.
    Only solid things are parts: never model water, salt, air, gas or a gap. Leave that space empty.
 b. Every part touches another part or the floor. Parts fit inside their housing with clearance.
 c. Use the papers' dimensions wherever they give them. Choose sensible ones otherwise and say so in "imagined".
 d. Repeat pins, bolts and fins with patterns, never as separate parts. At most 1000 copies in all.'''


def installed():
    try:
        import importlib.util
        return importlib.util.find_spec("cadquery") is not None
    except (ImportError, ValueError):
        return False


def _num(x, lo=0.0, hi=1e6):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and lo <= x <= hi


def _points(xs, n, least):
    return isinstance(xs, list) and least <= len(xs) <= 60 and all(isinstance(p, list) and len(p) == n and all(_num(v, -1e6) for v in p) for p in xs)


def validate(p):
    """Problems with a "cad" panel, in words for the model. Cleans the parts in place."""
    errs, copies = [], 0
    parts = p.get("parts")
    if not isinstance(parts, list) or not 1 <= len(parts) <= 24:
        return ["parts must be a list of 1 to 24 parts"]
    names = set()
    for i, x in enumerate(parts):
        if not isinstance(x, dict) or not str(x.get("name") or "").strip():
            errs.append(f"part {i + 1}: name is missing")
            continue
        x["name"] = " ".join(str(x["name"]).split())[:60]
        where = f'part "{x["name"]}"'
        if x["name"].lower() in names:
            errs.append(f"{where}: name is used twice")
        names.add(x["name"].lower())
        x["color"] = COLORS[i % len(COLORS)]
        feats = x.get("features")
        if not isinstance(feats, list) or not 1 <= len(feats) <= 30:
            errs.append(f"{where}: features must be a list of 1 to 30")
            continue
        for k, f in enumerate(feats):
            w = f"{where}, feature {k + 1}"
            if not isinstance(f, dict) or f.get("shape") not in NEED:
                errs.append(f"{w}: unknown shape")
                continue
            f.setdefault("op", "add")
            if f["op"] not in ("add", "cut") or (k == 0 and f["op"] != "add"):
                errs.append(f'{w}: op must be "add" or "cut", and the first feature "add"')
            if f.get("id") == 0:
                del f["id"]
                f["shape"] = "cylinder" if f["shape"] == "tube" else f["shape"]
            for n in NEED[f["shape"]]:
                if not _num(f.get(n), 0 if n in ("d1", "d2") else 0.01):
                    errs.append(f"{w}: {n} must be a positive number of mm")
            for n in OPTIONAL:
                if n in f and n not in NEED[f["shape"]] and not _num(f[n], 0.01):
                    del f[n]
            if _num(f.get("id")) and _num(f.get("d")) and f["id"] >= f["d"]:
                errs.append(f"{w}: id must be smaller than d")
            if f["shape"] == "revolve" and not _points(f.get("profile"), 2, 3):
                errs.append(f"{w}: profile must be [[radius, z], ...]")
            if f["shape"] == "revolve" and _points(f.get("profile"), 2, 3) and min(q[0] for q in f["profile"]) < 0:
                errs.append(f"{w}: a radius cannot be negative")
            if f["shape"] == "extrude" and not _points(f.get("points"), 2, 3):
                errs.append(f"{w}: points must be [[x, y], ...]")
            if f["shape"] == "pipe" and not _points(f.get("path"), 3, 2):
                errs.append(f"{w}: path must be [[x, y, z], ...]")
            if f["shape"] != "pipe" and not (isinstance(f.setdefault("at", [0, 0, 0]), list) and len(f["at"]) == 3 and all(_num(v, -1e6) for v in f["at"])):
                errs.append(f"{w}: at must be [x, y, z]")
            if f.setdefault("axis", "z") not in ("z", "-z", "x", "-x", "y", "-y"):
                errs.append(f"{w}: unknown axis")
            pt, n = f.get("pattern"), 1
            if pt:
                kind = pt.get("kind") if isinstance(pt, dict) else None
                whole = ("n", "nx", "ny", "rings")
                if kind not in PATTERN or not all((type(pt.get(v)) is int and 1 <= pt[v] <= 500) if v in whole else _num(pt.get(v), 0) for v in PATTERN[kind]):
                    errs.append(f"{w}: the pattern is incomplete")
                else:
                    if "center" in pt and not (isinstance(pt["center"], list) and len(pt["center"]) == 2 and all(_num(v, -1e6) for v in pt["center"])):
                        del pt["center"]
                    for v in ("dx", "dy", "dz", "start"):
                        if v in pt and not _num(pt[v], -1e6):
                            del pt[v]
                    n = pt["nx"] * pt["ny"] if kind == "grid" else 3 * pt["rings"] * (pt["rings"] - 1) + 1 if kind == "hex" else pt["n"]
            copies += n
    if copies > 1500:
        errs.append(f"{copies} copies are too many: at most 1000. Model fewer pins, or a representative region")
    p["key_dims"] = [d for d in p.get("key_dims") or [] if isinstance(d, dict) and d.get("name") and to_mm(d.get("as_written"))][:10]
    p["imagined"] = [str(x)[:300] for x in p.get("imagined") or [] if isinstance(x, (str, int, float))][:6]
    return errs


def cut_holes(p, model, models_dir):
    """For overlaps that repair did not solve: cut the smaller part out of the larger one, as for a bolt or a pipe through a wall."""
    vol = {f["name"]: f["volume"] for f in model["facts"]}
    holes = [[a, b] if vol[a] >= vol[b] else [b, a] for a, b, _ in model["clash"]]
    new, problems = build(p, models_dir, holes=holes)
    if not new or len(new["clash"]) >= len(model["clash"]):
        return model, None
    new["holes"] = holes
    return new, problems


def to_mm(text):
    text = re.sub(r"(\d+)[ -](\d+)/(\d+)", lambda m: f"{int(m[1]) + int(m[2]) / max(int(m[3]), 1):g}", str(text))
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*[- ]?\s*(mm|cm|m|inches|inch|in|feet|foot|ft|\"|\u2033)(?![a-z^0-9\u00b2\u00b3*\-])", str(text).lower())
    return float(m.group(1).replace(",", "")) * TO_MM.get(m.group(2), 25.4) if m else None


def _script(spec):
    with open(os.path.join(os.path.dirname(__file__), "cadworker.py"), encoding="utf-8") as f:
        body = f.read().split("\n# ---- app only")[0]
    body = body[body.index("import cadquery as"):]
    return ('"""CadQuery model exported by RADIANT-Visual. Change the numbers in SPEC (mm) and run it again:\n'
            '    pip install cadquery\n    python model.py            writes model.step\n'
            'A concept model: check every dimension before use."""\nimport json\nimport math\n\n'
            f"SPEC = json.loads(r'''\n{json.dumps(spec, indent=1).replace(chr(39) * 3, '')}\n''')\n\n{body}\n"
            'if __name__ == "__main__":\n    assembly(SPEC, build_all(SPEC)).export("model.step")\n')


def build(p, models_dir, timeout=150, holes=None):
    """Build a validated panel. Returns (model, problems). `model` is None when no solid could be made; problems are for a repair."""
    spec = {"title": p.get("title", ""), "parts": [{k: x[k] for k in ("name", "color", "features")} for x in p["parts"]]}
    if holes:
        spec["holes"] = holes
    raw = json.dumps(spec, sort_keys=True)
    key = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    out = os.path.join(models_dir, key)
    done = os.path.join(out, "result.json")
    if not os.path.isfile(done):
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "spec.json"), "w", encoding="utf-8") as f:
            f.write(raw)
        env = {k: v for k, v in os.environ.items() if not re.search(r"KEY|TOKEN|SECRET|SLUG", k)}      # the builder needs none of them
        try:
            r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cadworker.py"), os.path.join(out, "spec.json"), out],
                               capture_output=True, text=True, timeout=timeout, env=env)
            if not os.path.isfile(done):
                return None, ["the model could not be built: " + ((r.stderr or "").strip().splitlines() or ["the CAD engine stopped"])[-1][:200]]
        except subprocess.TimeoutExpired:
            if not os.path.isfile(done):
                return None, ["building took too long: use fewer copies and simpler shapes"]
        with open(os.path.join(out, "model.py"), "w", encoding="utf-8") as f:
            f.write(_script(spec))
    with open(done, encoding="utf-8") as f:
        res = json.load(f)
    if res["errors"]:
        return None, res["errors"]
    box = {f["name"]: ", ".join(f"{a} {lo:g} to {hi:g}" for a, lo, hi in zip("xyz", f["min"], f["max"])) for f in res["facts"]}
    problems = [f'parts "{a}" ({box[a]}) and "{b}" ({box[b]}) share {v:g} mm3 of space: change a size, move one or cut a clearance' for a, b, v in res["clash"][:8]]
    problems += [f'part "{n}" ({box[n]}) touches nothing: the nearest part, "{o}" ({box[o]}), is {g:g} mm away. Close the gap or add a support' for n, o, g in res["loose"][:8]]
    problems += [f'part "{f["name"]}" is not a valid solid' for f in res["facts"] if not f["valid"]]
    model = {"key": key, "kind": "cad", **{k: res[k] for k in ("size", "facts", "clash", "loose")}}
    try:
        with open(os.path.join(out, "drawing.json"), encoding="utf-8") as f:
            model["drawing"] = json.load(f)
    except (OSError, ValueError):
        pass
    return model, problems


def _sizes(part, measure):
    """Every diameter, length or wall thickness in a part's features, in mm."""
    fs = part.get("features", [])
    dia = {f[k] for f in fs for k in ("d", "id", "d1", "d2", "af") if f.get(k)}
    if measure == "diameter":
        return dia
    if measure == "length":
        return {f[k] for f in fs for k in ("h", "x", "y", "z") if f.get(k)}
    walls = {abs(a - b) / 2 for a in dia for b in dia if a != b}
    return walls | {f[k] for f in fs for k in ("h", "x", "y", "z") if f.get(k)}


def check_dims(p):
    """Compare the finished solids with the papers' dimensions, and those dimensions with the matched quotes. Returns problems."""
    pool = set()
    for e in p.get("evidence", []):
        if e.get("status") in ("exact", "close"):
            pool.update(grounding.number_tokens(e.get("quote", "")))
    facts = {f["name"].lower(): f for f in (p.get("model") or {}).get("facts", [])}
    errs = []
    for d in p.get("key_dims", []):
        nums = grounding.number_tokens(str(d["as_written"]))
        d["basis"] = "paper" if nums and all(n in pool for n in nums) else "assumed"
        f, want, axis = facts.get(str(d.get("part", "")).lower()), to_mm(d["as_written"]), {"x": 0, "y": 1, "z": 2}.get(d.get("measure"))
        d["built"] = round(f["max"][axis] - f["min"][axis], 2) if f and axis is not None else None
        if f and want is not None and d.get("measure") in ("diameter", "length", "wall"):
            part = next(x for x in p["parts"] if x["name"].lower() == str(d["part"]).lower())
            near = min(_sizes(part, d["measure"]), key=lambda v: abs(v - want), default=None)
            d["built"] = None if near is None else round(near, 2)
        d["fits"] = None if d["built"] is None or want is None else abs(d["built"] - want) <= max(0.5, 0.01 * want)
        if d["fits"] is False:
            errs.append(f'"{d["name"]}" is {d["as_written"]} = {want:g} mm, but in part "{d["part"]}" the {"size along " if axis is not None else ""}{d["measure"]} is {d["built"]:g} mm')
    return errs


def _paths(lines, s, ox, oy):
    return "".join("M" + "L".join(f"{ox + s * x:.1f} {oy - s * y:.1f}" for x, y in ln) for ln in lines)


def sheet(p, w=1160):
    """The drawing sheet: front section, top and isometric views at one scale, with overall sizes. Made from the solids."""
    m = p.get("model") or {}
    d = m.get("drawing") or {}
    if not d.get("top"):
        return ""
    X, Y, Z = m["size"]
    lo = [min(f["min"][k] for f in m["facts"]) for k in range(3)]
    hi = [max(f["max"][k] for f in m["facts"]) for k in range(3)]
    iso = [q for ln in d.get("iso", []) for q in ln] or [[0, 0]]
    ix0, ix1, iy0, iy1 = min(q[0] for q in iso), max(q[0] for q in iso), min(q[1] for q in iso), max(q[1] for q in iso)
    s = min(430 / max(X, 1), 560 / max(Z, 1), 330 / max(Y, 1))
    pad, fh, th = 70, s * Z, s * Y
    left = pad + 60 + s * X / 2
    fy = 60 + fh                    # paper y of z = lo
    ty = fy + 90 + th / 2
    h = max(ty + th / 2 + 70, 700)
    colw = w - (left + s * X / 2 + 110) - 30
    si = min(colw / max(ix1 - ix0, 1), (h - 190) / max(iy1 - iy0, 1))
    icx, icy = w - 30 - colw / 2, 60 + (h - 190) / 2
    fmt = lambda v: f"{v:,.0f}" if v >= 100 else f"{v:.4g}"
    defs, body = [], []
    ox, oz = left - s * (lo[0] + hi[0]) / 2, fy + s * lo[2]
    spots = {}
    for f in d.get("faces", []):
        i = f["part"]
        color = p["parts"][i]["color"]
        defs.append(f'<pattern id="h{m["key"][:6]}{i}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate({(45, -45, 30, -30, 60, -60)[i % 6]})">'
                    f'<rect width="7" height="7" fill="{color}" fill-opacity=".28"/><path d="M0 0V7" stroke="{color}" stroke-width="1.6"/></pattern>')
        body.append(f'<path d="{"".join(_paths([lp], s, ox, oz) + "Z" for lp in f["loops"])}" fill="url(#h{m["key"][:6]}{i})" fill-rule="evenodd"/>')
        xs, zs = [v[0] for v in f["loops"][0]], [v[1] for v in f["loops"][0]]
        spot = (ox + s * max(xs) - min(6, s * (max(xs) - min(xs)) / 2), oz - s * max(zs) + min(6, s * (max(zs) - min(zs)) / 2))
        if i + 1 not in spots or spot[0] > spots[i + 1][0]:
            spots[i + 1] = spot
    defs = list(dict.fromkeys(defs))
    ink = 'fill="none" stroke="#14202b" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"'
    body.append(f'<path d="{_paths(d.get("section", []), s, ox, oz)}" {ink}/>')
    tx, tyy = left - s * (lo[0] + hi[0]) / 2, ty + s * (lo[1] + hi[1]) / 2
    body.append(f'<path d="{_paths(d["top"], s, tx, tyy)}" {ink}/>')
    body.append(f'<path d="{_paths(d.get("iso", []), si, icx - si * (ix0 + ix1) / 2, icy + si * (iy0 + iy1) / 2)}" {ink}/>')
    L, R, T = left - s * X / 2, left + s * X / 2, fy - fh
    dim = 'stroke="#0b6fa4" stroke-width="1" fill="none"'
    txt = 'font-family="Helvetica,Arial,sans-serif" font-size="13" fill="#0b4f77" text-anchor="middle"'
    body += [f'<path d="M{L:.1f} {fy + 6:.1f}V{fy + 34:.1f}M{R:.1f} {fy + 6:.1f}V{fy + 34:.1f}M{L:.1f} {fy + 28:.1f}H{R:.1f}M{L - 6:.1f} {T:.1f}H{L - 40:.1f}M{L - 6:.1f} {fy:.1f}H{L - 40:.1f}M{L - 34:.1f} {T:.1f}V{fy:.1f}'
             f'M{L - 6:.1f} {ty - th / 2:.1f}H{L - 40:.1f}M{L - 6:.1f} {ty + th / 2:.1f}H{L - 40:.1f}M{L - 34:.1f} {ty - th / 2:.1f}V{ty + th / 2:.1f}" {dim}/>',
             f'<text x="{left:.1f}" y="{fy + 46:.1f}" {txt}>{fmt(X)}</text>',
             f'<text transform="translate({L - 42:.1f} {fy - fh / 2:.1f}) rotate(-90)" {txt}>{fmt(Z)}</text>',
             f'<text transform="translate({L - 42:.1f} {ty:.1f}) rotate(-90)" {txt}>{fmt(Y)}</text>']
    cap = 'font-family="Helvetica,Arial,sans-serif" font-size="14" font-weight="700" fill="#14202b" text-anchor="middle"'
    body += [f'<text x="{left:.1f}" y="34" {cap}>Front, cut through the middle</text>', f'<text x="{left:.1f}" y="{ty + th / 2 + 34:.1f}" {cap}>Top</text>',
             f'<text x="{icx:.1f}" y="34" {cap}>Isometric</text>',
             f'<path d="M{ox:.1f} {T - 14:.1f}V{fy + 14:.1f}M{ox:.1f} {ty - th / 2 - 12:.1f}V{ty + th / 2 + 12:.1f}M{L - 12:.1f} {tyy:.1f}H{R + 12:.1f}" stroke="#b3452e" stroke-width=".8" stroke-dasharray="14 4 3 4" fill="none"/>']
    if len(spots) > 1:
        body.append(balloons(spots, w=2 * left, h=fy + 40, r=13, x0=R + 52, x1=R + 52))
    by = h - 92
    small = 'font-family="Helvetica,Arial,sans-serif" font-size="12.5" fill="#14202b"'
    body.append(f'<path d="M{w - 430} {by}H{w - 12}M{w - 430} {by}V{h - 12}M{w - 430} {by + 34}H{w - 12}" stroke="#14202b" fill="none"/>'
                f'<text x="{w - 418}" y="{by + 22}" {small} font-weight="700">{esc(p.get("title", "")[:52])}</text>'
                f'<text x="{w - 418}" y="{by + 53}" {small}>Overall {fmt(X)} x {fmt(Y)} x {fmt(Z)} mm. All sizes in mm.</text>'
                f'<text x="{w - 418}" y="{by + 71}" {small}>Concept only. Not checked for construction.</text>')
    return (f'<svg viewBox="0 0 {w} {h:.0f}" width="{w}" style="max-width:100%;height:auto" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Drawing sheet of {esc(p.get("title", ""))}">'
            f'<defs>{"".join(defs)}</defs><rect width="{w}" height="{h:.0f}" fill="#fff"/><rect x="12" y="12" width="{w - 24}" height="{h - 24:.0f}" fill="none" stroke="#14202b"/>{"".join(body)}</svg>')
