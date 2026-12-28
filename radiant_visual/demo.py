"""Demo mode: answers a few questions about paper 1167010 from the sample spec. No model is called.
Lets you try the chat window without any key. Anything it cannot match falls back to the closest-passages table."""
import json
import os
import re

KEYS = {
    "framework": ["framework", "five steps", "integration steps", "steps", "integrate"],
    "venn": ["overlap", "venn", "interface", "shared", "common", "three domains", "safety security"],
    "regs": ["regulation", "regulatory", "cfr", "rule", "guide", "exit", "entry", "access control"],
    "fig4": ["figure 4", "workflow", "performance assessment", "conceptual", "preliminary", "final design", "design stages"],
    "fig23": ["figure 2", "figure 3", "certification", "col application", "design loop"],
    "fig23t": ["figure 2", "figure 3", "differ", "compare", "side by side"],
    "snm": ["doorway", "snm", "plutonium", "uranium", "pu-239", "u-233", "u-235", "monitor"],
    "detect": ["detection rate", "explosive", "firearm", "metal detector", "effectiveness", "confidence"],
    "falsealarm": ["false alarm"],
}


def _question(prompt):
    m = re.search(r"QUESTION:\s*(.+?)\n\nFORMAT", prompt, re.S)
    return (m.group(1) if m else "").lower()


def make_demo_llm(spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    panels = {p["id"]: p for p in spec["panels"]}

    def llm(system, prompt):
        q = _question(prompt)
        scored = sorted(((sum(k in q for k in ks), pid) for pid, ks in KEYS.items() if pid in panels), reverse=True)
        chosen = [pid for sc, pid in scored if sc > 0][:2]
        out = []
        for pid in chosen:
            p = json.loads(json.dumps(panels[pid]))
            for e in p["evidence"]:
                e["source"] = spec["paper"]["source"]
            p.pop("width", None)
            out.append(p)
        answer = " ".join(panels[pid].get("caption", "") for pid in chosen) or "The demo has no canned answer for that question."
        return json.dumps({"title": (panels[chosen[0]]["title"] if chosen else "No canned answer"), "answer": answer,
                           "panels": out, "followups": ["What does the Figure 4 workflow show?", "What must an SNM doorway monitor detect?"]})
    return llm


def default_spec_path():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = os.path.join(here, "examples", "1167010.spec.json")
    return p if os.path.exists(p) else None
