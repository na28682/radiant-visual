"""Check that every evidence quote in a spec really appears in the parsed paper."""
import re

_TOK = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def tokens(s):
    return _TOK.findall(str(s).replace("\\n", " ").lower().replace("\u2013", "-").replace("\u2019", "'"))


def _trigrams(t):
    return {tuple(t[i:i + 3]) for i in range(len(t) - 2)}


class Grounder:
    def __init__(self, page_texts):
        self.pages = {p: tokens(t) for p, t in page_texts.items()}
        self.all = [w for p in sorted(self.pages) for w in self.pages[p]]
        self._joined = {p: " " + " ".join(t) + " " for p, t in self.pages.items()}
        self._all_joined = " " + " ".join(self.all) + " "

    def check(self, quote, page=None):
        tq = tokens(quote)
        if len(tq) < 2:
            return {"status": "missing", "score": 0.0}
        q = " " + " ".join(tq) + " "
        if page in self.pages and q in self._joined[page]:
            return {"status": "exact", "score": 1.0}
        if q in self._all_joined:
            return {"status": "exact" if page is None else "wrong_page", "score": 1.0}
        pool = self.pages.get(page) if page in self.pages else self.all
        tri_q = _trigrams(tq)
        if tri_q and pool:
            score = len(tri_q & _trigrams(pool)) / len(tri_q)
            if score >= 0.8 and len(tq) >= 5:
                return {"status": "close", "score": round(score, 2)}
            return {"status": "missing", "score": round(score, 2)}
        return {"status": "missing", "score": 0.0}

    def numbers_supported(self, numbers, quotes):
        """Which of `numbers` appear in none of the evidence quotes."""
        pool = set()
        for q in quotes:
            pool.update(tokens(q))
        return [n for n in numbers if str(n) not in pool]


def number_tokens(s):
    return re.findall(r"(?<![\w.])\d+(?:\.\d+)?", str(s))


def check_spec(spec, page_texts):
    """Annotate each evidence item with a status and return a summary."""
    g = Grounder(page_texts)
    summary = {"exact": 0, "close": 0, "wrong_page": 0, "missing": 0, "total": 0, "unsupported_numbers": []}

    def run(ev_list):
        for ev in ev_list or []:
            r = g.check(ev.get("quote", ""), ev.get("page"))
            ev["status"], ev["score"] = r["status"], r["score"]
            summary[r["status"]] += 1
            summary["total"] += 1
    run(spec.get("evidence"))
    for f in spec.get("key_facts", []):
        run(f.get("evidence"))
        bad = g.numbers_supported(number_tokens(f.get("value", "")),
                                  [e.get("quote", "") for e in f.get("evidence", [])])
        f["unsupported_numbers"] = bad
        summary["unsupported_numbers"] += [(f.get("label"), b) for b in bad]
    for p in spec.get("panels", []):
        run(p.get("evidence"))
        quotes = [e.get("quote", "") for e in p.get("evidence", [])]
        nums = []
        if p.get("type") == "bars":
            nums = [str(i["value"]).rstrip("0").rstrip(".") if "." in str(i["value"]) else str(i["value"])
                    for i in p.get("items", [])]
        elif p.get("type") == "table":
            for r in p.get("rows", []):
                for ci in p.get("numeric_cols", []):
                    if ci < len(r):
                        nums += number_tokens(r[ci])
        bad = g.numbers_supported(nums, quotes)
        p["unsupported_numbers"] = bad
        summary["unsupported_numbers"] += [(p.get("title"), b) for b in bad]
    ok = summary["exact"] + summary["close"]
    summary["matched"] = ok
    return summary


class Checker:
    """Checks evidence across many papers. Caches one Grounder per paper."""

    def __init__(self, kb):
        self.kb = kb
        self._cache = {}

    def grounder(self, source):
        if source not in self._cache:
            self._cache[source] = Grounder(self.kb.page_texts(source))
        return self._cache[source]

    def check_panels(self, panels, default_source=None):
        summary = {"exact": 0, "close": 0, "wrong_page": 0, "missing": 0, "total": 0, "unsupported_numbers": []}
        for p in panels:
            quotes = []
            for ev in p.get("evidence", []):
                src = ev.get("source") or default_source
                quotes.append(ev.get("quote", ""))
                if src not in self.kb.chunks and src not in self.kb.visuals:
                    ev["status"], ev["score"] = "missing", 0.0
                else:
                    r = self.grounder(src).check(ev.get("quote", ""), ev.get("page"))
                    ev["status"], ev["score"] = r["status"], r["score"]
                summary[ev["status"]] += 1
                summary["total"] += 1
            nums = []
            if p.get("type") == "bars":
                nums = [str(i["value"]) for i in p.get("items", [])]
            elif p.get("type") == "table":
                for r in p.get("rows", []):
                    for ci in p.get("numeric_cols", []):
                        cells = r["cells"] if isinstance(r, dict) else r
                        if ci < len(cells):
                            nums += number_tokens(cells[ci])
            bad = Grounder.numbers_supported(None, nums, quotes)
            p["unsupported_numbers"] = bad
            summary["unsupported_numbers"] += [(p.get("title"), b) for b in bad]
        summary["matched"] = summary["exact"] + summary["close"]
        return summary
