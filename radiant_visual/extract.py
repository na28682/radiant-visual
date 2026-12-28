"""Paper in, grounded visual spec out."""
import datetime
import json
import re

from . import grounding, spec as S

SYSTEM = (
    "You turn the text of a nuclear-engineering research paper into a visual explainer. "
    "You output only valid JSON that follows the format you are given. You never use facts that are not in the "
    "paper text you are shown, and every number you draw must be backed by a word-for-word quote from that text."
)


def build_prompt(meta, context, focus=None):
    head = (f"Paper: {meta.get('title', '')}\nAuthors: {', '.join(meta.get('authors', []))}\n"
            f"Report number: {meta.get('report_number', '')}\n")
    ask = ("Make a visual explainer for a reader who is new to this paper. "
           + (f"Focus on: {focus}. " if focus else "Cover the main idea, the key processes, and the key numbers. "))
    return f"{head}\n{ask}\n\nFORMAT\n{S.SPEC_DOC}\n\nPAPER TEXT (each block starts with its PDF page label)\n{context}"


def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        raise ValueError("no JSON object found in the model reply")
    return json.loads(t[i:j + 1])


def _problems(spec, page_texts):
    errs = S.validate(spec)
    if errs:
        return errs, None
    summ = grounding.check_spec(spec, page_texts)
    errs = []
    for p in spec["panels"]:
        for e in p.get("evidence", []):
            if e.get("status") in ("missing", "wrong_page"):
                errs.append(f'panel "{p["id"]}": quote not found on PDF page {e["page"]}: "{e["quote"][:80]}"')
        for n in p.get("unsupported_numbers", []):
            errs.append(f'panel "{p["id"]}": the number {n} is not in its evidence quotes')
    return errs, summ


def build_spec(kb, source, llm, focus=None, max_chars=120000, retries=1, strict=False, provider="", model=""):
    """Run the pipeline. `llm` is a function (system, user) -> text. Returns (spec, grounding_summary, log)."""
    meta = dict(kb.meta.get(source, {}))
    page_texts = kb.page_texts(source)
    if not page_texts:
        raise ValueError(f"{source} has no parsed text in the knowledge base.")
    context = kb.context(source, max_chars, focus)
    prompt = build_prompt(meta, context, focus)
    log = []
    raw = llm(SYSTEM, prompt)
    spec = None
    for attempt in range(retries + 1):
        try:
            spec = parse_json(raw)
        except ValueError as e:
            errs, summ = [f"the reply was not valid JSON: {e}"], None
        else:
            errs, summ = _problems(spec, page_texts)
        log.append({"attempt": attempt + 1, "problems": errs})
        if not errs or attempt == retries:
            break
        fix = ("Your JSON had these problems. Fix them and return the full corrected JSON only.\n- "
               + "\n- ".join(errs[:25]) + (f"\n\nYour previous JSON:\n{json.dumps(spec)}" if spec else ""))
        raw = llm(SYSTEM, prompt + "\n\n" + fix)
    if spec is None:
        raise ValueError("The model did not return usable JSON: " + "; ".join(log[-1]["problems"]))
    finish(spec, meta, source, provider, model)
    summ = grounding.check_spec(spec, page_texts)
    if strict:
        dropped = prune(spec)
        if dropped:
            log.append({"dropped_panels": dropped})
            summ = grounding.check_spec(spec, page_texts)
    return spec, summ, log


def finish(spec, meta, source, provider="", model=""):
    """Take bibliographic facts from the parsed metadata, never from the model."""
    paper = spec.setdefault("paper", {})
    paper["source"] = source
    if meta.get("title"):
        paper["title"] = meta["title"]
    if meta.get("authors"):
        paper["authors"] = meta["authors"]
    if meta.get("report_number"):
        paper["report_number"] = meta["report_number"]
    if meta.get("publication_date"):
        paper["year"] = str(meta["publication_date"])[:4]
    if meta.get("keywords"):
        paper["keywords"] = meta["keywords"]
    spec["generated_by"] = {"provider": provider, "model": model, "date": datetime.date.today().isoformat()}


def prune(spec):
    """Drop panels none of whose quotes were found. Returns the dropped ids."""
    keep, dropped = [], []
    for p in spec["panels"]:
        ok = [e for e in p.get("evidence", []) if e.get("status") in ("exact", "close")]
        (keep if ok else dropped).append(p if ok else p["id"])
    spec["panels"] = keep
    return dropped
