"""Question in, visual answer out. Always returns at least one visual panel."""
import json
import re
import time
import uuid

from . import brief, grounding, spec as S
from .extract import parse_json
from .render import page

SYSTEM = (
    "You answer questions about nuclear-engineering research papers by drawing, not by writing essays. "
    "You are given passages from the papers. You reply with one JSON object that follows the format you are given. "
    "Use only facts that appear in the passages, and back every panel with word-for-word quotes."
)


def build_prompt(question, hits, history, doc=S.ANSWER_DOC, ask="QUESTION"):
    ctx = "\n\n".join(f"[source: {h['source']} | PDF page {h['page']} | {h['kind']}]\n{h['text'][:1800]}" for h in hits)
    hist = ""
    if history:
        hist = "EARLIER IN THIS CONVERSATION\n" + "\n".join(
            f"Q: {h.get('q', '')}\nA: {h.get('a', '')}" for h in history[-2:]) + "\n\n"
    return f"{hist}{ask}: {question}\n\nFORMAT\n{doc}\n\nPASSAGES\n{ctx}"


def _snippet(text, n=26):
    words = re.sub(r"\s+", " ", re.sub(r"[#*`]", " ", text)).strip().split(" ")
    return " ".join(words[:n])


def fallback_panel(hits, why):
    """A visual answer that is grounded by construction: the closest passages, as a table."""
    rows, ev = [], []
    for h in hits[:6]:
        snip = _snippet(h["text"])
        rows.append([h["source"], f"p.{h['page']}", snip])
        ev.append({"source": h["source"], "page": h["page"], "quote": snip})
    return {"id": "closest", "type": "table", "title": "Closest passages in the papers", "caption": why,
            "columns": ["Paper", "Page", "Passage"], "rows": rows, "evidence": ev}


def best_panel(panels):
    """The one panel to show, since every picture costs credits: a matched quote first, then the fewest problems, then the model's order."""
    def rank(p):
        st = [e.get("status") for e in p.get("evidence", [])]
        return (not any(x in ("exact", "close") for x in st),
                sum(x in ("missing", "wrong_page") for x in st) + len(p.get("unsupported_numbers", [])))
    return sorted(panels, key=rank)[:1]


def ask(kb, index, checker, llm, question, history=None, sources=None, k=14, provider="", model="", details=None):
    """Run the pipeline. Returns a dict for the chat page.
    `drawable` is False when the panels are only a passage list or a "nothing found" note, which FLUX should not draw.
    `details`: the user's answers to the questions from brief.plan."""
    hits = index.search(brief.search_text(question, details or []), k=k, sources=sources, per_source=8)
    log = []
    if not hits:
        panel = {"id": "none", "type": "steps", "title": "Nothing found",
                 "caption": "No passage in the selected papers matches these words.",
                 "items": [{"title": "Try", "text": "Use the exact terms from the paper, or select all papers."}],
                 "evidence": []}
        return _finish(question, "No matching passage was found.", "No match", [panel], None, [], [], log, provider, model)
    prompt = build_prompt(brief.full_request(question, details), hits, history)
    raw = llm(SYSTEM, prompt)
    spec = None
    for attempt in range(2):
        errs = []
        try:
            spec = parse_json(raw)
        except ValueError as e:
            errs = [f"the reply was not valid JSON: {e}"]
        else:
            errs = S.validate_answer(spec)
            if not errs:
                checker.check_panels(spec["panels"], default_source=hits[0]["source"])
                spec["panels"] = best_panel(spec["panels"])
                for p in spec["panels"]:
                    for e in p.get("evidence", []):
                        if e.get("status") in ("missing", "wrong_page"):
                            errs.append(f'panel "{p["id"]}": quote not found on page {e["page"]} of {e.get("source")}: "{e["quote"][:80]}"')
                    for n in p.get("unsupported_numbers", []):
                        errs.append(f'panel "{p["id"]}": the number {n} is not in its quotes')
        log.append({"attempt": attempt + 1, "problems": errs})
        if not errs or attempt == 1:
            break
        raw = llm(SYSTEM, prompt + "\n\nYour JSON had these problems. Fix them and return the full corrected JSON only.\n- "
                  + "\n- ".join(errs[:20]) + (f"\n\nYour previous JSON:\n{json.dumps(spec)}" if isinstance(spec, dict) else ""))
    answer = (spec or {}).get("answer", "") if isinstance(spec, dict) else ""
    title = (spec or {}).get("title", "") if isinstance(spec, dict) else ""
    follow = [f for f in (spec or {}).get("followups", []) if isinstance(f, str)][:3] if isinstance(spec, dict) else []
    panels = []
    if isinstance(spec, dict) and isinstance(spec.get("panels"), list) and not S.validate_panels(spec["panels"], True):
        checker.check_panels(spec["panels"], default_source=hits[0]["source"])
        for p in best_panel(spec["panels"]):
            if any(e.get("status") in ("exact", "close") for e in p.get("evidence", [])):
                panels.append(p)
            else:
                log.append({"dropped_panel": p.get("id")})
    drawable = bool(panels)
    if not panels:
        why = ("No diagram could be backed by the text, so these are the closest passages." if spec is not None
               else "The model reply could not be used, so these are the closest passages.")
        panels = [fallback_panel(hits, why)]
        answer = answer or why
    summ = checker.check_panels(panels, default_source=hits[0]["source"])
    out = _finish(question, answer or "See the picture below.", title or "Answer", panels, summ, follow, hits, log, provider, model)
    out["drawable"] = drawable
    return out


def _finish(question, answer, title, panels, summ, follow, hits, log, provider, model):
    stamp = uuid.uuid4().hex[:8]
    rendered = [page.render_panel(p, f"a{stamp}p{i}") for i, p in enumerate(panels)]
    srcs = sorted({e.get("source") for p in panels for e in p.get("evidence", []) if e.get("source")})
    return {"id": stamp, "question": question, "title": title, "answer": answer, "panels_html": rendered,
            "panels": panels, "drawable": False, "created": time.time(),
            "grounding": summ, "sources": srcs, "followups": follow, "log": log,
            "provider": provider, "model": model, "retrieved": len(hits)}
