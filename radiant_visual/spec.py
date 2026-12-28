"""Visual spec: structure, validation and a prompt-ready description of the format."""

PANEL_TYPES = ("venn3", "flow", "bars", "table", "steps")

SPEC_DOC = """\
Return ONE JSON object with this shape:
{
 "paper": {"title": str, "authors": [str], "year": str, "report_number": str},
 "summary": str (2-3 sentences, plain language),
 "key_facts": [ {"label": str, "value": str, "note": str,
                 "evidence": [{"quote": str, "page": int}]} ]   (3-5 items),
 "panels": [ ... 5 to 9 panels, see types below ... ]
}
Every panel has: "id" (short slug), "type", "title", "caption" (1-2 sentences saying what to look at),
"width" ("full" or "half", optional) and "evidence": [{"quote": str, "page": int, "figure": str?}].
Panel types:
   (The fields after each type go directly in the panel object, beside "id" and "title". Example:
   {"id": "p", "type": "steps", "title": "...", "caption": "...", "items": [...], "evidence": [...]})
 - "venn3": {"sets": [top, left, right] each {"label","note"}, "regions": {"center":[str], "top_left":[str],
            "top_right":[str], "bottom":[str]}}      overlaps between three concepts
 - "flow":  {"nodes": [{"id","label","sub"?,"kind": "process|input|output|decision|start","color"?,"layer"?,"order"?}],
            "edges": [{"from","to","label"?,"style": "solid|dashed|loop|link"?,"side": "left|right"?}],
            "groups": [{"label","nodes":[ids]}]?}      processes, workflows, causal or regulatory chains
 - "bars":  {"scale": "linear|log", "unit": str, "items": [{"label","value": number,"note"?,"group"?}]}
 - "table": {"columns": [str], "rows": [[str] or {"cells":[str],"diff":true}], "numeric_cols": [int]}
 - "steps": {"items": [{"title","text"}]}                ordered methods or procedures
Rules:
 1. Use ONLY facts in the provided paper text. Do not add outside knowledge.
 2. Each "quote" must be copied word for word from the provided text (6 to 30 words) and "page" must be the
    PDF page label it came from. Quote the lines that support the panel.
 3. Every number you draw (bars values, table cells, key facts) must appear in that panel's evidence quotes.
 4. Prefer a diagram when the paper describes a process, a chart or table when it gives numbers, a Venn when it
    compares overlapping concepts. Keep labels short (under 8 words). No images, no markdown.
"""


def _flatten(p):
    """Models sometimes nest the data under the type name, {"type": "flow", "flow": {"nodes": ...}}. Lift it up."""
    t = p.get("type")
    for key in (t, "data", "content"):
        inner = p.get(key) if isinstance(key, str) else None
        if isinstance(inner, dict):
            del p[key]
            for k, v in inner.items():
                p.setdefault(k, v)
        elif isinstance(inner, list) and t in ("steps", "bars") and "items" not in p:
            p["items"] = p.pop(key)


def validate_panels(panels, require_source=False, types=PANEL_TYPES):
    """Check a list of panels. Fills in missing ids. Returns a list of problems."""
    errs = []
    seen = set()
    for i, p in enumerate(panels):
        where = f"panel {i + 1}"
        if not isinstance(p, dict):
            errs.append(f"{where}: not an object")
            continue
        _flatten(p)
        p.setdefault("id", f"p{i + 1}")
        if p["id"] in seen:
            errs.append(f"{where}: duplicate id {p['id']}")
        seen.add(p["id"])
        t = p.get("type")
        if t not in types:
            errs.append(f"{where}: unknown type {t!r}")
            continue
        if not p.get("title"):
            errs.append(f"{where}: title is missing")
        ev = p.get("evidence")
        if not ev:
            errs.append(f"{where}: no evidence quotes")
        else:
            for e in ev:
                if not e.get("quote") or not isinstance(e.get("page"), int):
                    errs.append(f"{where}: each evidence item needs a quote and an integer page")
                    break
                if require_source and not e.get("source"):
                    errs.append(f"{where}: each evidence item needs a source file name")
                    break
        if t == "flow":
            ids = [n.get("id") for n in p.get("nodes", [])]
            if not ids or len(set(ids)) != len(ids):
                errs.append(f"{where}: node ids missing or duplicated")
            for e in p.get("edges", []):
                if e.get("from") not in ids or e.get("to") not in ids:
                    errs.append(f"{where}: edge {e.get('from')}->{e.get('to')} uses an unknown node")
            for n in p.get("nodes", []):
                if not n.get("label"):
                    errs.append(f"{where}: node {n.get('id')} has no label")
        elif t == "bars":
            for it in p.get("items", []):
                try:
                    float(it["value"])
                except (KeyError, TypeError, ValueError):
                    errs.append(f"{where}: bar {it.get('label')!r} has no numeric value")
            if not p.get("items"):
                errs.append(f"{where}: no bar items")
        elif t == "table":
            cols = p.get("columns", [])
            for r in p.get("rows", []):
                cells = r["cells"] if isinstance(r, dict) else r
                if len(cells) != len(cols):
                    errs.append(f"{where}: a row has {len(cells)} cells for {len(cols)} columns")
                    break
        elif t == "steps":
            if not p.get("items"):
                errs.append(f"{where}: no steps")
        elif t == "concept":
            if not isinstance(p.get("scene"), str) or not p["scene"].strip():
                errs.append(f"{where}: scene is missing")
            parts = p.setdefault("parts", [])
            if not isinstance(parts, list) or not all(isinstance(x, dict) and str(x.get("name") or "").strip() for x in parts):
                errs.append(f"{where}: parts must be a list of objects that each have a name")
            if not isinstance(p.setdefault("imagined", []), list):
                errs.append(f"{where}: imagined must be a list")
        elif t == "venn3":
            if len(p.get("sets", [])) != 3:
                errs.append(f"{where}: venn3 needs exactly 3 sets")
    return errs


def validate(spec):
    """Validate a whole-paper spec. Returns a list of problems (empty means usable)."""
    if not isinstance(spec, dict):
        return ["spec is not a JSON object"]
    errs = []
    if not (spec.get("paper") or {}).get("title"):
        errs.append("paper.title is missing")
    if not spec.get("summary"):
        errs.append("summary is missing")
    panels = spec.get("panels")
    if not isinstance(panels, list) or not panels:
        return errs + ["panels must be a non-empty list"]
    return errs + validate_panels(panels)


ANSWER_DOC = """\
Return ONE JSON object:
{
 "title": str (under 10 words),
 "answer": str (1 to 3 plain sentences that answer the question),
 "panels": [ exactly 1 panel: the one visual that answers the question most directly ],
 "followups": [str, str]   (two short follow-up questions the passages could answer)
}
Each panel is as described below, but every evidence item is {"source": "<file name from the passage label>",
"quote": str, "page": int}. Quotes must be word for word from the passages (6 to 30 words).
Every panel has: "id" (short slug), "type", "title", "caption" (one sentence on what to look at),
"width" ("full" or "half", optional) and "evidence": [{"source","quote","page","figure"?}].
Panel types:""" + SPEC_DOC.split("Panel types:")[1].replace("Rules:", "Rules (apply to every panel):") + """
5. Choose the visual that fits the question: a flowchart for a process, a Venn for overlaps, bars or a table for numbers,
   steps for a procedure. If the passages do not contain the answer, say so in "answer" and return one table panel
   that lists what the passages do say, with quotes.
6. An image model may letter this, and it garbles long or many labels. Use at most 9 boxes, bars or steps, and labels of 1 to 4 words.
   Put explanations in "sub", "note", "text" or "caption" instead: those are shown only in the exact version.
7. Return one panel only. Show exactly what was asked, with no side topics: every box, label and number must help answer the question.
"""


def validate_answer(spec, types=PANEL_TYPES):
    if not isinstance(spec, dict):
        return ["the reply is not a JSON object"]
    errs = []
    if not isinstance(spec.get("answer"), str) or not spec["answer"].strip():
        errs.append("answer is missing")
    panels = spec.get("panels")
    if not isinstance(panels, list):
        return errs + ["panels must be a list"]
    return errs + validate_panels(panels, require_source=True, types=types)
