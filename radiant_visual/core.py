"""Reactor lattices: fuel pins on a square or hexagonal grid, drawn to scale from their numbers and exported as an OpenMC model.

OpenMC (docs.openmc.org) draws slices of the geometry it simulates. This draws the same slice without needing OpenMC, and
writes the script that makes it there. Lengths are cm, as in OpenMC.
"""
import json
import math
import re

from . import grounding
from .render.svgkit import esc

# key: (name, g/cm3, colour, composition). Compositions are (element or nuclide, amount, "ao" or "wo").
# Typical handbook values, for a starting point only: the exported script says so too.
MATERIALS = {
    "uo2": ("UO2 fuel", 10.4, "#d9534a", None), "uzrh": ("U-ZrH fuel (TRIGA type, 8.5 wt% U)", 6.0, "#c9603a", None),
    "umetal": ("Uranium metal", 19.0, "#a8453c", None), "triso": ("TRISO compact, smeared", 1.95, "#b4572f", None),
    "fuel_salt": ("LiF-BeF2-ZrF4-UF4 fuel salt", 2.3, "#8fbf4d", None),
    "flibe": ("FLiBe salt", 1.94, "#9fd3a8", [("Li7", 2, "ao"), ("Be9", 1, "ao"), ("F19", 4, "ao")]),
    "zircaloy": ("Zircaloy-4", 6.56, "#8b97a3", [("Zr", 0.982, "wo"), ("Sn", 0.0145, "wo"), ("Fe", 0.0021, "wo"), ("Cr", 0.001, "wo")]),
    "ss304": ("Stainless steel 304", 7.94, "#6d7b88", [("Fe", 0.695, "wo"), ("Cr", 0.19, "wo"), ("Ni", 0.095, "wo"), ("Mn", 0.02, "wo")]),
    "hastelloy": ("Hastelloy N", 8.86, "#75706b", [("Ni", 0.71, "wo"), ("Mo", 0.16, "wo"), ("Cr", 0.07, "wo"), ("Fe", 0.05, "wo")]),
    "aluminum": ("Aluminium", 2.7, "#b8c2cc", [("Al", 1, "ao")]),
    "water": ("Water, about 20 C", 0.998, "#bfe3f7", [("H", 2, "ao"), ("O", 1, "ao")]),
    "hot_water": ("Water, PWR conditions", 0.74, "#9fd0ee", [("H", 2, "ao"), ("O", 1, "ao")]),
    "sodium": ("Sodium, liquid", 0.86, "#f3d98b", [("Na", 1, "ao")]), "lead": ("Lead", 10.5, "#8a86a0", [("Pb", 1, "ao")]),
    "helium": ("Helium", 0.00018, "#fdf3d4", [("He", 1, "ao")]), "air": ("Air", 0.0012, "#f5f8fa", [("N", 0.79, "ao"), ("O", 0.21, "ao")]),
    "graphite": ("Graphite", 1.7, "#4b5560", [("C", 1, "ao")]), "beryllium": ("Beryllium", 1.85, "#a3b88c", [("Be9", 1, "ao")]),
    "b4c": ("Boron carbide", 2.5, "#2f3440", [("B", 4, "ao"), ("C", 1, "ao")]),
}
WITH_URANIUM = ("uo2", "uzrh", "umetal", "triso", "fuel_salt")

# The usual Westinghouse 17 by 17 map: 264 fuel rods, 24 guide tubes, 1 instrument tube. OpenMC's own PWR assembly example uses the same positions.
_A, _B, _C, _D = "F" * 17, "FFFFFGFFGFFGFFFFF", "FFFGFFFFFFFFFGFFF", "FFGFFGFFGFFGFFGFF"
STANDARD_17 = [_A, _A, _B, _C, _A, _D, _A, _A, "FFGFFGFFIFFGFFGFF", _A, _A, _D, _A, _C, _B, _A, _A]
_NOTE_17 = "Guide tube positions follow the standard Westinghouse 17 by 17 map, not the papers."

DOC = '''Type "lattice", a horizontal slice through a reactor core or fuel assembly, exact and to scale:
{"id": slug, "type": "lattice", "title": str, "caption": str, "shape": "square" | "hex", "pitch": number (cm, centre to centre),
 "pins": {"F": {"name": str, "count": number of these the papers state for the whole map, or null, "layers": [{"material": key, "r": outer radius in cm}, ...] (from the centre outwards)}, ...}   (1 to 8 kinds, one-letter keys),
 "rows": ["FFGFF", ...] (square only: the map row by row from the top, one letter per position, all rows equally long, "." for no pin; for a standard
   17 by 17 PWR assembly write "standard 17x17" instead and define exactly the pins F fuel rod, G guide tube and I instrument tube: the app knows the positions),
 "rings": ["C", "FFFFFF", "FFGFFFFFFFFF", ...] (hex only: from the centre outwards. Ring n after the centre has exactly 6n letters, clockwise from the top),
 "coolant": key (fills the space between pins), "enrichment": number (weight % U-235) or null,
 "vessel": {"shape": "circle" | "square", "size": inner diameter or width in cm, "wall": cm, "material": key} or null,
 "key_dims": [{"name": str, "as_written": str (number and unit as in the quote)}], "imagined": [str], "evidence": [...]}
Material keys: ''' + ", ".join(MATERIALS) + '''.
The app counts the pins in the map and compares them with "count". Never change a stated count to fit the map: correct the map.
Liquid inside a tube is the same material as the coolant unless the papers say otherwise.
Pins must not overlap: the largest diameter is at most the pitch. At most 25 rows or 13 rings. Use the papers' numbers; list the others under "imagined".'''


def validate(p):
    errs = []
    num = lambda v, hi=1e4: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= hi
    if p.get("shape") not in ("square", "hex"):
        errs.append('shape must be "square" or "hex"')
    if not num(p.get("pitch")):
        errs.append("pitch must be a positive number of cm")
    pins = p.get("pins")
    if not isinstance(pins, dict) or not 1 <= len(pins) <= 8:
        return errs + ["pins must be an object with 1 to 8 kinds"]
    for k, pin in pins.items():
        if len(k) != 1 or k == ".":
            errs.append(f'pin key "{k}" must be one letter')
        last = 0
        layers = pin.get("layers") if isinstance(pin, dict) else None
        if not isinstance(layers, list) or not layers:
            errs.append(f'pin "{k}": layers are missing')
            continue
        pin["name"] = str(pin.get("name") or k)[:60]
        n = pin.get("count")
        if n is not None and not (isinstance(n, int) and not isinstance(n, bool) and n >= 0):
            errs.append(f'pin "{k}": count must be a whole number or null')
        for la in layers:
            if not isinstance(la, dict) or la.get("material") not in MATERIALS or not num(la.get("r")):
                errs.append(f'pin "{k}": each layer needs a known material key and a radius')
            elif la["r"] <= last:
                errs.append(f'pin "{k}": radii must grow from the centre outwards')
            else:
                last = la["r"]
        if num(p.get("pitch")) and 2 * last > p["pitch"] + 1e-9:
            errs.append(f'pin "{k}" is {2 * last:g} cm across, wider than the pitch of {p["pitch"]:g} cm')
    if p.get("coolant") not in MATERIALS:
        errs.append("coolant must be a known material key")
    if p.get("shape") == "square" and "standard" in str(p.get("rows")).lower():
        if set(pins) != {"F", "G", "I"}:
            return errs + ["the standard 17x17 map needs exactly the pins F, G and I"]
        p["rows"] = list(STANDARD_17)
        p["imagined"] = [_NOTE_17] + [x for x in p.get("imagined") or [] if x != _NOTE_17]
    rows = p.get("rows" if p.get("shape") == "square" else "rings")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, str) and r for r in rows):
        return errs + ["the map (rows or rings) is missing"]
    if len(rows) > 25 or max(map(len, rows)) > 78:
        errs.append("the map is too large")
    for i, r in enumerate(rows):
        want = len(rows[0]) if p.get("shape") == "square" else max(1, 6 * i)
        if len(r) != want:
            errs.append(f"{'row' if p.get('shape') == 'square' else 'ring'} {i + (p.get('shape') == 'square')} has {len(r)} letters, not {want}")
        bad = set(r) - set(pins) - {"."}
        if bad:
            errs.append(f"the map uses unknown pins: {', '.join(sorted(bad))}")
    if p.get("enrichment") is not None and not num(p["enrichment"], 100):
        p["enrichment"] = None
    v = p.get("vessel")
    if v is not None and not (isinstance(v, dict) and v.get("shape") in ("circle", "square") and num(v.get("size")) and num(v.get("wall")) and v.get("material") in MATERIALS):
        errs.append("vessel needs shape, size, wall and a known material, or must be null")
    if not errs and v:
        for x, y, k in positions(p):
            r = pins[k]["layers"][-1]["r"]
            if (math.hypot(x, y) + r if v["shape"] == "circle" else max(abs(x), abs(y)) + r) > v["size"] / 2 + 1e-9:
                errs.append(f"the pins do not fit inside the vessel of {v['size']:g} cm")
                break
    p["key_dims"] = [d for d in p.get("key_dims") or [] if isinstance(d, dict) and d.get("name") and d.get("as_written")][:10]
    p["imagined"] = [str(x)[:300] for x in p.get("imagined") or []][:6]
    return errs


def positions(p):
    """(x, y, key) of every pin, in cm from the centre."""
    a, out = p["pitch"], []
    if p["shape"] == "square":
        rows, n = p["rows"], len(p["rows"][0])
        return [((i - (n - 1) / 2) * a, ((len(rows) - 1) / 2 - j) * a, k) for j, r in enumerate(rows) for i, k in enumerate(r) if k != "."]
    for n, ring in enumerate(p["rings"]):
        for i, k in enumerate(ring):
            if k == ".":
                continue
            if n == 0:
                out.append((0.0, 0.0, k))
                continue
            side, step = divmod(i, n)
            c = [(n * a * math.sin(math.radians(60 * s)), n * a * math.cos(math.radians(60 * s))) for s in (side, side + 1)]
            f = step / n
            out.append((c[0][0] + f * (c[1][0] - c[0][0]), c[0][1] + f * (c[1][1] - c[0][1]), k))
    return out


_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_SPELLED = re.compile(r"\b(?:(" + "|".join(_TENS) + r")(?:[- ](" + "|".join(list(_WORDS)[1:10]) + r"))?|(" + "|".join(_WORDS) + r"))\b", re.I)


def _numbers(text):
    """Numbers in a text, with spelled-out ones ("twenty-four") as digits."""
    return grounding.number_tokens(text) + [str(_WORDS[m[3].lower()] if m[3] else _TENS[m[1].lower()] + _WORDS.get((m[2] or "").lower(), 0))
                                            for m in _SPELLED.finditer(str(text))]


def counts(p):
    """[{name, drawn, stated}] for every kind of pin. "stated" is None when no count was given."""
    keys = [k for _, _, k in positions(p)]
    return [{"name": pin["name"], "drawn": keys.count(k), "stated": pin.get("count")} for k, pin in p["pins"].items()]


def check_dims(p):
    """Mark where each dimension comes from, and return the pin counts that do not match the drawn map."""
    pool = set()
    for e in p.get("evidence", []):
        if e.get("status") in ("exact", "close"):
            pool.update(_numbers(e.get("quote", "")))
    for d in p.get("key_dims", []):
        nums = _numbers(d["as_written"])
        d["basis"] = "paper" if nums and all(n in pool for n in nums) else "assumed"
    return [f'{c["name"]}: the map has {c["drawn"]}, but the stated count is {c["stated"]}. Correct the map' for c in counts(p) if c["stated"] not in (None, c["drawn"])]


def half_width(p):
    v = p.get("vessel")
    if v:
        return v["size"] / 2 + v["wall"]
    return max((max(abs(x), abs(y)) for x, y, _ in positions(p)), default=0) + p["pitch"] / 2


def render(p, w=1100):
    """The slice and an enlarged pin of each kind, both to scale, with a legend."""
    H, pins, v = half_width(p), p["pins"], p.get("vessel")
    s, cx, cy = 560 / (2 * H), 310, 320
    col = lambda k: MATERIALS[k][2]
    out = []
    if v:
        for size, k in ((v["size"] / 2 + v["wall"], v["material"]), (v["size"] / 2, p["coolant"])):
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{s * size:.2f}" fill="{col(k)}" stroke="#14202b" stroke-width=".8"/>' if v["shape"] == "circle" else
                       f'<rect x="{cx - s * size:.2f}" y="{cy - s * size:.2f}" width="{2 * s * size:.2f}" height="{2 * s * size:.2f}" fill="{col(k)}" stroke="#14202b" stroke-width=".8"/>')
    else:
        out.append(f'<rect x="{cx - 280}" y="{cy - 280}" width="560" height="560" fill="{col(p["coolant"])}" stroke="#14202b" stroke-width=".8"/>')
    for x, y, k in positions(p):
        for la in reversed(pins[k]["layers"]):
            out.append(f'<circle cx="{cx + s * x:.2f}" cy="{cy - s * y:.2f}" r="{s * la["r"]:.2f}" fill="{col(la["material"])}"/>')
    t = 'font-family="Helvetica,Arial,sans-serif" fill="#14202b"'
    out += [f'<text x="{cx}" y="26" {t} font-size="14" font-weight="700" text-anchor="middle">Slice, to scale</text>',
            f'<path d="M{cx - s * H:.1f} 612v14M{cx + s * H:.1f} 612v14M{cx - s * H:.1f} 620H{cx + s * H:.1f}" stroke="#0b6fa4" fill="none"/>',
            f'<text x="{cx}" y="642" {t} font-size="13" text-anchor="middle">{2 * H:.4g} cm across, pitch {p["pitch"]:g} cm, {len(positions(p))} pins</text>',
            f'<text x="850" y="26" {t} font-size="14" font-weight="700" text-anchor="middle">Pins, enlarged</text>']
    R = max(pin["layers"][-1]["r"] for pin in pins.values())
    n = len(pins)
    cols = 2 if n > 1 else 1
    size = min(62 if n > 4 else 88, 100)
    for i, (k, pin) in enumerate(pins.items()):
        px, py = (740 + 220 * (i % cols)) if cols > 1 else 850, 52 + size + (i // cols) * (2 * size + 46)
        for la in reversed(pin["layers"]):
            out.append(f'<circle cx="{px}" cy="{py}" r="{size * la["r"] / R:.2f}" fill="{col(la["material"])}" stroke="#14202b" stroke-width=".7"/>')
        count = sum(1 for q in positions(p) if q[2] == k)
        out.append(f'<text x="{px}" y="{py + size + 19}" {t} font-size="13" font-weight="700" text-anchor="middle">{esc(pin["name"][:32])}</text>'
                   f'<text x="{px}" y="{py + size + 35}" {t} font-size="12" text-anchor="middle">{count} pins, {2 * pin["layers"][-1]["r"]:.4g} cm outside diameter</text>')
    used = list(dict.fromkeys([la["material"] for pin in pins.values() for la in pin["layers"]] + [p["coolant"]] + ([v["material"]] if v else [])))
    y0 = 52 + ((n + cols - 1) // cols) * (2 * size + 46) + 26
    for i, k in enumerate(used):
        y = y0 + 23 * i
        extra = f', {p["enrichment"]:g}% enriched' if k in WITH_URANIUM and p.get("enrichment") else ""
        out.append(f'<rect x="640" y="{y - 12}" width="17" height="17" fill="{col(k)}" stroke="#14202b" stroke-width=".7"/><text x="666" y="{y + 2}" {t} font-size="13">{esc(MATERIALS[k][0] + extra)}</text>')
    h = max(660, y0 + 23 * len(used) + 8)
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" style="max-width:100%;height:auto" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(p.get("title", "Lattice"))}">'
            f'<rect width="{w}" height="{h}" fill="#fff"/>{"".join(out)}</svg>')


def openmc_script(p):
    """A standalone OpenMC model of the slice. Materials are typical values and must be replaced before any calculation."""
    enr, H, v = p.get("enrichment") or 5.0, half_width(p), p.get("vessel")
    used = list(dict.fromkeys([la["material"] for pin in p["pins"].values() for la in pin["layers"]] + [p["coolant"]] + ([v["material"]] if v else [])))
    L = ['"""OpenMC model exported by RADIANT-Visual: ' + str(p.get("title", "")).replace('"', "'").replace("\\", " ") + ".",
         "The geometry is the drawn slice. Densities and compositions are TYPICAL VALUES, not from the papers: replace them before any calculation.",
         "    python openmc_model.py        writes the model and draws the slice (needs OpenMC, docs.openmc.org)",
         '"""', "import openmc", "", "m = {}"]
    for k in used:
        name, rho, _, comp = MATERIALS[k]
        L += [f'm["{k}"] = openmc.Material(name={name!r})', f'm["{k}"].set_density("g/cm3", {rho})']
        if k == "uo2":
            L += [f'm["{k}"].add_element("U", 1.0, enrichment={enr})', f'm["{k}"].add_element("O", 2.0)']
        elif k == "umetal":
            L += [f'm["{k}"].add_element("U", 1.0, enrichment={enr})']
        elif k == "uzrh":
            L += [f'm["{k}"].add_element("U", 0.085, "wo", enrichment={enr})', f'm["{k}"].add_element("Zr", 0.899, "wo")', f'm["{k}"].add_element("H", 0.016, "wo")']
        elif k == "triso":
            L += [f'm["{k}"].add_element("U", 0.05, "wo", enrichment={enr})', f'm["{k}"].add_element("C", 0.88, "wo")', f'm["{k}"].add_element("Si", 0.06, "wo")',
                  f'm["{k}"].add_element("O", 0.01, "wo")']
        elif k == "fuel_salt":
            L += [f'm["{k}"].add_nuclide("Li7", 65.0)', f'm["{k}"].add_nuclide("Be9", 29.1)', f'm["{k}"].add_element("Zr", 5.0)',
                  f'm["{k}"].add_element("U", 0.9, enrichment={enr})', f'm["{k}"].add_nuclide("F19", {65.0 + 2 * 29.1 + 4 * 5.0 + 4 * 0.9:.1f})']
        for el, amt, kind in comp or []:
            L.append(f'm["{k}"].add_{"nuclide" if el[-1].isdigit() else "element"}("{el}", {amt}, "{kind}")')
    for k in [k for k in ("water", "hot_water") if k in used]:
        L.append(f'm["{k}"].add_s_alpha_beta("c_H_in_H2O")')
    if "graphite" in used:
        L.append('m["graphite"].add_s_alpha_beta("c_Graphite")')
    L += ["", "", "def pin(layers):", '    """Universe of nested cylinders, coolant outside."""', "    cells, inner = [], None", "    for mat, r in layers:",
          "        s = openmc.ZCylinder(r=r)", "        cells.append(openmc.Cell(fill=m[mat], region=-s if inner is None else +inner & -s))", "        inner = s",
          f'    cells.append(openmc.Cell(fill=m["{p["coolant"]}"], region=+inner))', "    return openmc.Universe(cells=cells)", "", "",
          "pins = {"] + [f"    {k!r}: pin({[(la['material'], la['r']) for la in pin['layers']]!r}),   # {pin['name'].replace(chr(10), ' ')}" for k, pin in p["pins"].items()] + [
          f'    ".": openmc.Universe(cells=[openmc.Cell(fill=m["{p["coolant"]}"])]),', "}"]
    if p["shape"] == "square":
        n, r = len(p["rows"][0]), len(p["rows"])
        L += [f"rows = {json.dumps(p['rows'])}", "lattice = openmc.RectLattice()", f"lattice.lower_left = ({-n * p['pitch'] / 2:.6g}, {-r * p['pitch'] / 2:.6g})",
              f"lattice.pitch = ({p['pitch']}, {p['pitch']})", "lattice.universes = [[pins[c] for c in row] for row in rows]"]
    else:
        L += [f"rings = {json.dumps(p['rings'])}      # from the centre outwards, clockwise from the top", "lattice = openmc.HexLattice()", "lattice.center = (0.0, 0.0)",
              f"lattice.pitch = ({p['pitch']},)", 'lattice.orientation = "y"', "lattice.universes = [[pins[c] for c in ring] for ring in reversed(rings)]"]
    L += ['lattice.outer = pins["."]', ""]
    if v and v["shape"] == "circle":
        L += [f"inside = openmc.ZCylinder(r={v['size'] / 2:.6g})", f'edge = openmc.ZCylinder(r={H:.6g}, boundary_type="vacuum")',
              "root = openmc.Universe(cells=[openmc.Cell(fill=lattice, region=-inside), openmc.Cell(fill=m[" + f'"{v["material"]}"' + "], region=+inside & -edge)])"]
    elif v:
        L += [f"inside = openmc.model.RectangularPrism({v['size']}, {v['size']})", f'edge = openmc.model.RectangularPrism({2 * H:.6g}, {2 * H:.6g}, boundary_type="vacuum")',
              "root = openmc.Universe(cells=[openmc.Cell(fill=lattice, region=-inside), openmc.Cell(fill=m[" + f'"{v["material"]}"' + "], region=+inside & -edge)])"]
    else:
        L += [f'edge = openmc.model.RectangularPrism({2 * H:.6g}, {2 * H:.6g}, boundary_type="reflective")', "root = openmc.Universe(cells=[openmc.Cell(fill=lattice, region=-edge)])"]
    rgb = {k: tuple(int(MATERIALS[k][2][i:i + 2], 16) for i in (1, 3, 5)) for k in used}
    L += ["", "model = openmc.Model(geometry=openmc.Geometry(root), materials=openmc.Materials(m.values()))",
          "plot = openmc.Plot()", 'plot.filename, plot.basis, plot.color_by = "slice", "xy", "material"', f"plot.origin, plot.width, plot.pixels = (0, 0, 0), ({2 * H:.6g}, {2 * H:.6g}), (1000, 1000)",
          f"plot.colors = {{m[k]: c for k, c in {rgb!r}.items()}}", "model.plots = openmc.Plots([plot])", "",
          'if __name__ == "__main__":', "    model.plot_geometry()", ""]
    return "\n".join(L)
