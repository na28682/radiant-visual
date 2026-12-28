"""FLUX draws the main picture of every panel, labels included.

An image model can misspell a word or change a number. So the prompt is built only from the quote-checked spec, review.py
reads the finished picture back and lists what differs, and the exact drawing made from the same spec stays one click below it.
"""
import base64
import hashlib
import os
import uuid
from concurrent.futures import ThreadPoolExecutor

from . import bfl, looks

WIDTH, HEIGHT = 1152, 864       # just under 1 megapixel: BFL bills by the megapixel, rounded up

# FLUX.2 has no negative prompts and weighs the first words most (docs.bfl.ai/guides/prompting_guide_flux2), so every prompt
# starts with the subject and says what to draw, never what to leave out. Only short labels are asked for: long and small
# text is what image models garble. The notes stay in the exact version.
LETTERING = ("Large crisp sans-serif lettering in color #1B2A41, generous spacing, wide empty margin. The quoted labels are the only lettering, "
             "each spelled exactly as written and placed once.")
ENGINEERING = ("The assembly must be mechanically plausible: every part supported, joints and flanges aligned, pipes connected at both ends, "
               "consistent scale, room to assemble and maintain it.")


def enabled():
    """FLUX is used wherever a key is configured."""
    return bool(os.environ.get("BFL_API_KEY", "").strip())


def _q(x):
    return '"' + " ".join(str(x).split()).replace('"', "'") + '"'


def _join(xs):
    return ", ".join(_q(x) for x in xs if str(x).strip())


def _flow(p):
    nodes = p.get("nodes", [])
    ids = [n.get("id") for n in nodes]
    total, seen, name = {}, {}, {}
    for n in nodes:
        total[n.get("label", "")] = total.get(n.get("label", ""), 0) + 1
    for n in nodes:         # two boxes may share a label (one per branch)
        lab = n.get("label", "")
        seen[lab] = seen.get(lab, 0) + 1
        nth = ("the first " if seen[lab] == 1 else "the second " if seen[lab] == 2 else "the last ") if total[lab] > 1 else ""
        name[n.get("id")] = nth + _q(lab)
    out = [f"A flowchart of exactly {len(nodes)} boxes, read from top to bottom. The boxes in order:"]
    out.append("; ".join(f"{'a diamond' if n.get('kind') == 'decision' else 'a box'}{' in ' + n['color'] if n.get('color') else ''} labelled {_q(n.get('label', ''))}"
                         for n in nodes) + ".")
    for e in p.get("edges", []):
        if e.get("from") in ids and e.get("to") in ids:
            lab = f", labelled {_q(e['label'])}" if e.get("label") else ""
            a, b = name[e["from"]], name[e["to"]]
            out.append(f"A plain line joins {a} and {b}{lab}." if e.get("style") == "link" else f"One arrow goes from {a} to {b}{lab}.")
    for g in p.get("groups", []):
        members = ", ".join(name[i] for i in g.get("nodes", []) if i in name)
        out.append(f"A dashed outline labelled {_q(g.get('label', ''))} surrounds {members}.")
    return " ".join(out)


def _venn(p):
    sets = p.get("sets", [])
    names = [s.get("label", "") for s in sets] + ["", "", ""]
    reg = p.get("regions", {})
    out = ["A Venn diagram of three overlapping translucent circles."]
    for pos, s in zip(("Top", "Bottom left", "Bottom right"), sets):
        color = f" ({s['color']})" if s.get("color") else ""
        out.append(f"{pos} circle{color}: {_q(s.get('label', ''))}.")
    for key, where in (("center", "Center, where all three overlap"),
                       ("top_left", f"Overlap of {names[0]} and {names[1]}"),
                       ("top_right", f"Overlap of {names[0]} and {names[2]}"),
                       ("bottom", f"Overlap of {names[1]} and {names[2]}")):
        if reg.get(key):
            out.append(f"{where}: {_join(reg[key])}.")
    return " ".join(out)


def _bars(p):
    unit = p.get("unit", "")
    sep = "" if unit == "%" else " "
    scale = "logarithmic" if p.get("scale") == "log" else "linear, starting at zero"
    bars = "; ".join(f"{_q(i.get('label', ''))} with value {_q((str(i.get('value')) + sep + unit).strip())}"
                     for i in p.get("items", []))
    return f"A horizontal bar chart, {scale} scale, bar lengths proportional to the values. Bars in order: {bars}."


def _steps(p):
    items = "; ".join(f"step {i + 1} {_q(s.get('title', ''))}" + ""
                      for i, s in enumerate(p.get("items", [])))
    return f"An ordered row of numbered cards, each with a simple icon, joined by arrows: {items}."


def _table(p):
    rows = " ".join(f"Row {i + 1}: {_join(r['cells'] if isinstance(r, dict) else r)}." for i, r in enumerate(p.get("rows", [])))
    return f"A neat comparison table with a header row: {_join(p.get('columns', []))}. {rows}"


def _concept(p, stress=""):
    look = looks.get(p.get("style"))
    if p.get("redraw"):
        return (f"A clear redrawing of this research figure: {p.get('scene', '')} {stress} It keeps the structure described, with the labels and "
                f"values spelled exactly as given. {look['sheet']}")
    parts = "; ".join(
        x["name"] + (f", {x['material']}" if x.get("material") else "") + (f", size {x['size']}" if x.get("size") else "")
        + (f", joined to {x['connects_to']}" if x.get("connects_to") else "") for x in p.get("parts", []))
    rules = ENGINEERING + " " if p.get("style") in looks.HARDWARE else ""
    return (f"{p.get('title', '')}: {p.get('scene', '')}" + (f" Parts, all visible and in true proportion: {parts}." if parts else "")
            + (f" {stress}" if stress else "") + f" {look['scene']} {rules}Every surface, screen and nameplate is plain, blank and unmarked.")


BUILDERS = {"flow": _flow, "venn3": _venn, "bars": _bars, "steps": _steps, "table": _table}


def build_prompt(panel, stress=""):
    """`stress`: what the last picture got wrong, from review.corrections."""
    if panel.get("type") == "concept":
        return _concept(panel, stress)
    body = BUILDERS.get(panel.get("type"), _steps)(panel)
    return f"{body} The heading across the top reads {_q(panel.get('title', ''))}. {stress + ' ' if stress else ''}{looks.get(panel.get('style'))['sheet']} {LETTERING}"


def _mime(data):
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


def draw_panel(panel, model=None, cache_dir=None, fresh=False, note="", stress=""):
    """Draw one panel and return its illustration dict. The same prompt and model reuse the picture in `cache_dir`,
    so it is paid for once; `fresh` asks for a new one. `note` is a style request from the user. Raises BFLError."""
    prompt = build_prompt(panel, stress)
    if note:
        keep = "" if panel.get("type") == "concept" and not panel.get("redraw") else " Keep every label and number exactly as given above."
        prompt += f" Style request: {note}.{keep}"
    model = model or os.environ.get("BFL_MODEL", "").strip() or bfl.DEFAULT_MODEL
    path = data = None
    cost = 0
    if cache_dir:
        key = hashlib.sha256(f"{model}|{WIDTH}x{HEIGHT}|{prompt}".encode("utf-8")).hexdigest()[:32]
        path = os.path.join(cache_dir, key + ".img")
        if not fresh and os.path.isfile(path):
            with open(path, "rb") as f:
                data = f.read()
    cached = bool(data)
    if not data:
        data, info = bfl.generate(prompt, width=WIDTH, height=HEIGHT, model=model)
        cost = info.get("cost")
        if path:
            try:
                os.makedirs(cache_dir, exist_ok=True)
                tmp = f"{path}.{uuid.uuid4().hex[:8]}.tmp"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, path)
            except OSError:
                pass        # a paid picture is still shown when it cannot be cached
    return {"data_uri": f"data:{_mime(data)};base64," + base64.b64encode(data).decode("ascii"),
            "model": model, "prompt": prompt, "cost": cost, "cached": cached}


def attach(spec, model=None, only=None, on_error=None, cache_dir=None):
    """Add panel['illustration'] (see draw_panel) to panels (all, or the ids in `only`).
    Returns the number made. A failure on one panel is reported through on_error and skipped."""
    panels = [p for p in spec.get("panels", []) if not only or p.get("id") in only]
    if not panels:
        return 0

    def draw(p):
        try:
            p["illustration"] = draw_panel(p, model, cache_dir)
        except (bfl.BFLError, OSError, ValueError) as e:
            return e
        return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(draw, panels))
    for p, err in zip(panels, results):
        if err is not None and on_error:
            on_error(p.get("id"), err)
    return sum(r is None for r in results)
