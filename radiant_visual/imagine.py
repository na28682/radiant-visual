"""An idea in, concept designs out: FLUX pictures and parts lists that start from passages and figures in the chosen papers.

A concept is not evidence. Each one lists the checked passages it starts from, and what was added by imagination.
With no language model, the idea and the closest passages go straight to FLUX, so only a BFL key is needed.
"""
import json
import re

from . import answer as ans, brief, grounding, looks, spec as S
from .extract import parse_json
from .library import subject

SYSTEM = (
    "You are a senior mechanical design engineer in the nuclear industry. You turn an idea and passages from research papers "
    "into concepts that an image model can draw in a given visual style. You think in assemblies, parts, materials, interfaces, "
    "load paths, flow paths, thermal growth, sealing, shielding, inspection and maintenance. You keep what the papers establish "
    "separate from your own engineering assumptions. You output only valid JSON."
)

DOC = """\
Return ONE JSON object:
{
 "title": str (under 10 words),
 "answer": str (1 to 3 plain sentences: what the design does and how it develops the idea from the papers),
 "panels": [ exactly 1 concept: the one design that fits the idea best, shown whole ],
 "followups": [str, str]   (two short design ideas to try next)
}
Each concept: {"id": short slug, "type": "concept", "title": str, "caption": str (one sentence on what to look at),
 "scene": str (60 to 140 words describing what is seen, suited to the visual style: overall form, basic geometry of the main parts, how they
          stack and join, supports, flow or load path, viewpoint. Only what can be seen. No lettering.),
 "parts": [{"name": str, "function": str (under 12 words), "material": str, "size": str (with units), "connects_to": str (another part's name)}]
          (4 to 10 parts, or [] when the idea is not about hardware. Use "" for a material or size you cannot justify),
 "imagined": [str] (1 to 4 short points: the engineering assumptions NOT established by the passages, and why they are reasonable),
 "evidence": [{"source": "<file name from the passage label>", "quote": str, "page": int}] (1 to 6 items)}
Rules:
 1. Build the design on specific hardware, conditions and requirements in the passages, not on generic nuclear imagery.
 2. Each quote is word for word from the passages (6 to 30 words), with its page. Quote the lines that give materials and dimensions.
 3. Make it mechanically plausible: everything is supported, pipes connect at both ends, parts can be assembled, inspected and removed.
 4. List every assumption under "imagined". Never present one as a finding.
 5. Return one concept only, and keep it to what the idea asks for.
"""

_COMMON = {"the", "and", "for", "with", "from", "system", "assembly", "unit", "main", "part", "outer", "inner", "upper", "lower"}


def check_parts(panel):
    """Mark each part "paper" or "assumed" by looking it up in the concept's matched quotes. The model's word is not used.
    "paper" needs all words of the name, all material words and all size numbers to be in the quotes."""
    pool = set()
    for e in panel.get("evidence", []):
        if e.get("status") in ("exact", "close"):
            pool.update(grounding.tokens(e.get("quote", "")))
    clean = []
    for x in panel.get("parts", [])[:12]:
        p = {k: " ".join(str(x.get(k) or "").split())[:120] for k in ("name", "function", "material", "size", "connects_to")}
        name = [t for t in grounding.tokens(p["name"]) if len(t) > 2 and t not in _COMMON]
        ok = (bool(name) and all(t in pool for t in name) and all(t in pool for t in grounding.tokens(p["material"]) if len(t) > 2)
              and all(n in pool for n in grounding.number_tokens(p["size"])))
        p["basis"] = "paper" if ok else "assumed"
        clean.append(p)
    panel["parts"] = clean


def _hits(index, idea, sources):
    """Passages, always with some figure descriptions: those say what things look like."""
    hits = index.search(idea, k=10, sources=sources, per_source=4)
    have = {(h["source"], h["page"], h["text"]) for h in hits}
    figs = index.search(idea, k=4, sources=sources, per_source=2, kind="FIGURE")
    return hits + [h for h in figs if (h["source"], h["page"], h["text"]) not in have][:3]


def _plain(text):
    return " ".join(re.sub(r"[*#`|&\\]", " ", str(text).replace("\\n", " ")).split())


def _quote(h, n=26):
    return {"source": h["source"], "page": h["page"], "quote": " ".join(_plain(h["text"]).split(" ")[:n])}


def direct_concept(idea, hits, style="", details=None):
    """A concept without a language model."""
    figs = [h for h in hits if h["kind"] == "FIGURE"][:2]
    base = [h for h in hits if h["kind"] != "FIGURE"][:3] + figs
    facts = " ".join(f"({i + 1}) {' '.join(_plain(h['text']).split(' ')[:60])}" for i, h in enumerate(base))
    return {"id": "concept", "type": "concept", "title": idea[:90], "style": "",
            "caption": "FLUX combined your idea with the closest passages in the chosen papers.",
            "scene": f"{idea}{', as a mechanical assembly' if style in looks.HARDWARE else ''}. {''.join(d['q'] + ' ' + d['a'] + '. ' for d in details or [])}Base its elements and layout on these research notes, without writing any of them out: {facts}",
            "parts": [],
            "imagined": ["The geometry, proportions and materials shown. Choose a language model to get a parts list checked against the papers."],
            "evidence": [_quote(h) for h in base]}


def imagine(lib, llm, idea, history=None, sources=None, style="", provider="", model="", index=None, details=None):
    """Same kind of result as answer.ask. `llm` may be None."""
    hits = _hits(index or lib.index, brief.search_text(idea, details or []), sources)
    if not hits:
        panel = {"id": "none", "type": "steps", "title": "Nothing to build on",
                 "caption": "No passage in the chosen papers matches these words.",
                 "items": [{"title": "Try", "text": "Use terms from the papers, or tick more papers under Sources."}],
                 "evidence": []}
        return ans._finish(idea, "No matching passage was found.", "No match", [panel], None, [], [], [], provider, model)
    log, spec, panels = [], None, []
    if llm:
        look = looks.get(style)
        prompt = ans.build_prompt(brief.full_request(idea, details), hits, history, doc=f"{DOC}\nVISUAL STYLE: {look['name']}. {look['scene']}", ask="IDEA")
        raw = llm(SYSTEM, prompt)
        for attempt in range(2):
            try:
                spec = parse_json(raw)
                errs = S.validate_answer(spec, types=("concept",))
            except ValueError as e:
                spec, errs = None, [f"the reply was not valid JSON: {e}"]
            if not errs:
                lib.checker.check_panels(spec["panels"], default_source=hits[0]["source"])
                spec["panels"] = ans.best_panel(spec["panels"])
                errs = [f'concept "{p["id"]}": quote not found on page {e["page"]} of {e.get("source")}: "{e["quote"][:80]}"'
                        for p in spec["panels"] for e in p["evidence"] if e["status"] in ("missing", "wrong_page")]
                panels = [p for p in spec["panels"] if any(e["status"] in ("exact", "close") for e in p["evidence"])]
            log.append({"attempt": attempt + 1, "problems": errs})
            if not errs or attempt == 1:
                break
            raw = llm(SYSTEM, prompt + "\n\nYour JSON had these problems. Return the full corrected JSON only.\n- "
                      + "\n- ".join(errs[:20]) + (f"\n\nYour previous JSON:\n{json.dumps(spec)}" if spec else ""))
    if panels:
        title, text = spec.get("title") or "Concepts", spec["answer"]
        follow = [f for f in spec.get("followups") or [] if isinstance(f, str)][:3]
    else:
        panels, follow = [direct_concept(idea, hits, style, details)], []
        title = "Concept"
        text = ("The model reply could not be used, so your idea and the closest passages went straight to FLUX." if llm
                else "Your idea and the closest passages went straight to FLUX, with no language model in between.")
    for p in panels:
        p["style"] = style
    summ = lib.checker.check_panels(panels, default_source=hits[0]["source"])
    for p in panels:
        check_parts(p)
    out = ans._finish(idea, text, title, panels, summ, follow, hits, log, provider, model)
    out["drawable"] = True
    return out


def redraw_figure(lib, source, i, style=""):
    """A figure from a paper, drawn again by FLUX from its parsed description."""
    figs = lib.kb.visuals.get(source, [])
    if type(i) is not int or not 0 <= i < len(figs):
        raise ValueError("That figure is not in this database.")
    r = figs[i]
    name, page = subject(r["description"]), r.get("page", 0)
    panel = {"id": "figure", "type": "concept", "redraw": True, "title": name, "style": style,
             "caption": f"Redrawn from the description of a figure on page {page} of {source}.",
             "scene": _plain(r["description"])[:2600],
             "imagined": ["Anything the description leaves out. FLUX has not seen the original figure."],
             "evidence": [_quote({"source": source, "page": page, "text": r["description"]})]}
    summ = lib.checker.check_panels([panel], default_source=source)
    out = ans._finish(f"Redraw: {name}", f"Compare it with page {page} of {source} before using it.", "Figure from the paper",
                      [panel], summ, [], [], [], "flux", "")
    out["drawable"] = True
    return out
