"""Questions to ask before anything is drawn, so that one picture is enough.

The language model reads the request and the closest passages, and asks about what is still open. It also judges from the
wording whether the user wants a FLUX picture or an exact, free drawing of the data. The user sees both and can change them.
"""
import re

from .extract import parse_json

SYSTEM = (
    "You take the brief for one technical illustration based on nuclear-engineering papers. Each picture costs money and is made "
    "once, so you find out what the user really wants to see before it is drawn. You do not answer the request. "
    "You output only valid JSON."
)

DOC = """\
Return ONE JSON object:
{
 "restate": str (one plain sentence, under 25 words, saying what will be drawn as you understand it so far),
 "questions": [{"ask": str (under 14 words), "options": [str, str, str] (2 to 4, each under 9 words)}],
 "output": "exact" or "flux"
}
Questions:
 1. Ask 2 to 4 questions when the request is short or could be drawn in different ways. Ask none only when it already says what
    system, which part or aspect, and what the picture must make clear.
 2. Ask only what would change the picture: which design or system, which part, which step or condition, which numbers,
    what to compare, how much of it to show, what the viewer should take away. Put the question that matters most first.
 3. Take the options from the passages, with their real names of systems, parts and quantities. Never offer something
    the passages say nothing about. Options must differ clearly from each other.
 4. Do not repeat what the request or the conversation already settles. Do not ask about style, colours, size, cost or file type.
 5. If the request names nothing that can be drawn, ask what to show and offer topics from the passages.
"output": "exact" when the user mainly wants values, a chart, a table or a precise comparison they can rely on;
"flux" when they want to see an object, a scene, a mechanism or an eye-catching picture. The user's own words decide.
"""

# Without a language model, or when its reply cannot be used.
GENERAL = {
    "imagine": [("What should the picture show?", ["The whole assembly", "The inside", "How the parts join", "How heat or fluid moves"]),
                ("Where does it stand?", ["On its own", "In its building", "During maintenance"]),
                ("Who is it for?", ["Engineers", "Students", "A general audience"])],
    "build": [("How much should the model include?", ["The main vessel or housing", "The whole assembly", "One component in detail"]),
              ("What must it get right?", ["The papers' dimensions", "How the parts fit together", "The internal layout"]),
              ("How detailed should it be?", ["Simple main shapes", "With bolts, ports and supports"])],
    "explain": [("What should the picture make clear?", ["How it works, step by step", "How options compare", "The key numbers", "How ideas overlap"]),
                ("How much should it cover?", ["Only the main point", "The main point and its parts"]),
                ("Who is it for?", ["Engineers", "Students", "A general audience"])]}

_EXACT = re.compile(r"\b(?:exact|precise|accurate|actual|real)\s+(?:\w+\s+)?(?:values?|numbers?|figures|data|chart|graph|plot|table|diagram|version)\b"
                    r"|\b(?:no|without|not)\s+flux\b|\b(?:bar chart|bar graph|table|plot|spreadsheet)\b", re.I)
_FLUX = re.compile(r"(?<!no )(?<!not )(?<!without )(?<!with no )\bflux (?:picture|image|drawing|version)\b|\b(?:with|using|by|in) flux\b|\b(?:poster|illustration|artwork|photo|photorealistic|eye-catching)\b", re.I)


_STYLE = {"cad": r"cad", "exploded": r"exploded", "cutaway": r"cut-?away|cross[- ]section|section view", "drawing": r"engineering drawing|orthographic",
          "blueprint": r"blueprint", "schematic": r"schematic|p&id", "wireframe": r"wireframe|mesh", "sketch": r"sketch|hand-?drawn",
          "infographic": r"infographic|poster", "photo": r"photo\w*|realistic", "diagram": r"diagram|flow ?chart"}


def named_look(text):
    """The style that the user's words name, or "": a guess must not replace the style they picked."""
    return next((k for k, p in _STYLE.items() if re.search(rf"\b(?:{p})\b", text, re.I)), "")


def wording(text):
    """What the user's words ask for outright: "exact", "flux" or ""."""
    if re.search(r"\b(?:no|without|not)\s+(?:\w+\s+)?flux\b", text, re.I):
        return "exact"
    if _FLUX.search(text):
        return "flux"
    return "exact" if _EXACT.search(text) else ""


def _clip(x, n):
    return " ".join(str(x).split())[:n] if isinstance(x, (str, int, float)) else ""


def _general(mode):
    return [{"ask": q, "options": list(o)} for q, o in GENERAL[mode]]


def _questions(raw):
    out = []
    for x in raw if isinstance(raw, list) else []:
        ask = _clip(x.get("ask"), 140) if isinstance(x, dict) else ""
        opts = x.get("options") if ask else None
        opts = list(dict.fromkeys(o for o in (_clip(o, 90) for o in (opts if isinstance(opts, list) else [])) if o))[:4]
        if len(opts) > 1:
            out.append({"ask": ask, "options": opts})
    return out[:4]


def plan(llm, text, hits, mode="explain", history=None):
    """{"restate", "questions", "output", "look", "note"}. `llm` may be None. A model failure is never fatal: the general questions are used."""
    mode = mode if mode in GENERAL else "explain"
    out = {"restate": "", "questions": _general(mode), "output": "flux", "look": named_look(text), "note": ""}
    if llm:
        ctx = "\n\n".join(f"[{h['source']} | page {h['page']}]\n{h['text'][:900]}" for h in hits) or "(no passage matched)"
        hist = "".join(f"Q: {h.get('q', '')}\nA: {h.get('a', '')}\n" for h in (history or [])[-2:])
        kind = {"imagine": "a new design concept based on the papers", "explain": "an explanation of what the papers say",
                "build": "a dimensioned 3D CAD model or a to-scale reactor lattice built from the papers. Ask about design, extent, "
                         "dimensions and detail, and offer the papers' numbers with units"}[mode]
        try:
            r = parse_json(llm(SYSTEM, (f"EARLIER IN THIS CONVERSATION\n{hist}\n" if hist else "") +
                               f"REQUEST ({kind}): {text}\n\nFORMAT\n{DOC}\nPASSAGES\n{ctx}"))
            if not isinstance(r, dict) or not isinstance(r.get("questions"), list):
                raise ValueError("no questions list")
            qs = _questions(r["questions"])
            if r["questions"] and not qs:
                raise ValueError("no usable question")
            out.update(restate=_clip(r.get("restate"), 260), questions=qs,
                       output="exact" if r.get("output") == "exact" else "flux")
        except Exception as e:
            out["note"] = f"The language model could not suggest questions ({_clip(e, 160)}), so these are general ones."
    out["output"] = "flux" if mode == "imagine" else "exact" if mode == "build" else wording(text) or out["output"]
    return out


def clean_details(raw):
    """The user's answers as sent by the window: [{"q", "a"}]."""
    out = []
    for x in raw if isinstance(raw, list) else []:
        if isinstance(x, dict) and _clip(x.get("a"), 200):
            out.append({"q": _clip(x.get("q"), 140), "a": _clip(x["a"], 200)})
    return out[:6]


def full_request(text, details):
    """The request with the answers, for the language model."""
    return text + ("\nThe user was asked, and wants exactly this:\n" + "\n".join(f"- {d['q']} {d['a']}" for d in details) if details else "")


def search_text(text, details):
    return " ".join([text] + [d["a"] for d in details])
