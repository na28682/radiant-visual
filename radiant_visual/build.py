"""A request in, a real model out: a CAD assembly (cad.py) or a reactor lattice (core.py), with every dimension traced or marked as assumed.

The language model proposes numbers, the app builds and measures them, and the faults it finds go back for repair, as in
AutoSAM (arXiv 2603.24736), where an agent writes solver input and corrects it from what the checks report.
"""
import hashlib
import json
import os
import re

from . import answer as ans, brief, cad, core, imagine, spec as S
from .extract import parse_json

SYSTEM = (
    "You are a senior mechanical and nuclear design engineer who models from research papers. You turn a request and passages into one "
    "dimensioned model that a program builds exactly as you describe it. You place parts carefully and check in your head that they fit. "
    "You keep the papers' numbers apart from your own assumptions. You output only valid JSON."
)

DOC = f"""\
Return ONE JSON object: {{"title": str (under 10 words), "answer": str (1 to 3 plain sentences: what the model shows and what it is based on),
 "panels": [exactly 1 panel], "followups": [str, str] (two short models to try next)}}
Choose the panel type that fits. "lattice": every slice, cross-section or layout of fuel pins, rods, elements or channels in a core or assembly. "cad": everything else.

{cad.DOC}

{core.DOC}

"evidence" is a list of 1 to 6 {{"source": "<file name from the passage label>", "quote": str, "page": int}}. Each quote is word for word from the
passages (6 to 30 words). Quote the lines that give dimensions and materials: a number counts as the papers' only when it is in a quote."""


SLICE = re.compile(r"\b(?:slices?|cross[- ]sections?|lattices?|layouts?|core maps?|arrangements?)\b", re.I)
PINS = re.compile(r"\b(?:cores?|assembly|assemblies|rods?|pins?|fuel elements?)\b", re.I)


def make(lib, llm, idea, models_dir, history=None, sources=None, provider="", model="", index=None, details=None):
    """Same kind of result as answer.ask. Raises ValueError when no model could be built."""
    if not llm:
        raise ValueError("Building a model needs a language model. Choose one under the question box.")
    hits = imagine._hits(index or lib.index, brief.search_text(idea, details or []) + " dimensions diameter height thickness", sources)
    if not hits:
        raise ValueError("No passage in the chosen papers matches these words. Use terms from the papers, or tick more papers under Sources.")
    prompt = ans.build_prompt(brief.full_request(idea, details), hits, history, doc=DOC, ask="MODEL WANTED")
    types = ("lattice",) if SLICE.search(idea) and PINS.search(idea) else ("cad", "lattice")
    if len(types) == 1:
        prompt += '\n\nThis request is for a slice: use panel type "lattice".'
    raw, best, log = llm(SYSTEM, prompt), None, []
    for attempt in range(4):
        spec, panel, problems = None, None, []
        try:
            spec = parse_json(raw)
            errs = S.validate_answer(spec, types=types)
            if not errs and not spec["panels"]:
                errs = ["panels is empty"]
        except ValueError as e:
            errs = [f"the reply was not valid JSON: {e}"]
        if not errs:
            panel = spec["panels"][0]
            kind = cad if panel["type"] == "cad" else core
            if kind is cad and not cad.installed():
                raise ValueError("3D models need CadQuery. Install it with: pip install 'radiant-visual[cad]'")
            errs = kind.validate(panel)
        if not errs:
            lib.checker.check_panels([panel], default_source=hits[0]["source"])
            if panel["type"] == "cad":
                panel["model"], problems = cad.build(panel, models_dir)
            else:
                panel["model"] = {"kind": "lattice", "key": _save_lattice(panel, models_dir)}
            problems += kind.check_dims(panel) if panel["model"] else []
            problems += [f'quote not found on page {e["page"]} of {e.get("source")}: "{e["quote"][:80]}"'
                         for e in panel.get("evidence", []) if e.get("status") in ("missing", "wrong_page")]
            if panel["model"] and (best is None or len(problems) < best[0]):
                best = (len(problems), spec, panel, problems)
        log.append({"attempt": attempt + 1, "problems": errs + problems})
        if not errs + problems or attempt == 3:
            break
        raw = llm(SYSTEM, prompt + "\n\nYour model was built and checked. Fix these problems and return the full corrected JSON only.\n- "
                  + "\n- ".join((errs + problems)[:20]) + (f"\n\nYour previous JSON:\n{json.dumps(_plain(spec))}" if isinstance(spec, dict) else ""))
    if not best:
        raise ValueError("No model could be built. The last problem was: " + (log[-1]["problems"] or ["unknown"])[0])
    _, spec, panel, _ = best
    if panel["type"] == "cad":
        if panel["model"]["clash"]:
            panel["model"], _ = cad.cut_holes(panel, panel["model"], models_dir)
            cad.check_dims(panel)        # the sizes are measured again
        panel["sheet"] = cad.sheet(panel)
        panel["model"].pop("drawing", None)
    summ = lib.checker.check_panels([panel], default_source=hits[0]["source"])
    follow = [f for f in spec.get("followups") or [] if isinstance(f, str)][:3]
    return ans._finish(idea, spec["answer"], spec.get("title") or "Model", [panel], summ, follow, hits, log, provider, model)


def _plain(spec):
    """The reply without what the app added to it."""
    drop = ("model", "sheet", "color", "basis", "built", "fits", "status", "unsupported_numbers")
    if isinstance(spec, dict):
        return {k: _plain(v) for k, v in spec.items() if k not in drop}
    return [_plain(x) for x in spec] if isinstance(spec, list) else spec


def _save_lattice(p, models_dir):
    text = core.openmc_script(p)
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    os.makedirs(os.path.join(models_dir, key), exist_ok=True)
    with open(os.path.join(models_dir, key, "openmc_model.py"), "w", encoding="utf-8") as f:
        f.write(text)
    return key
