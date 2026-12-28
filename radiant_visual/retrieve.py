"""Search across every parsed paper (BM25, standard library only)."""
import math
import re
from collections import defaultdict

_TOK = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
_STOP = set("a an and are as at be by for from has have in is it its of on or that the this to was were which with what how "
            "does do did into than then their there these those who whom why when where can could should would may might "
            "shown show describe described discussion within between about".split())
FIG_WORDS = {"figure", "diagram", "schematic", "chart", "flowchart", "graph", "plot", "illustrate", "illustrated"}


def toks(s):
    return [t for t in _TOK.findall(str(s).replace("\\n", " ").lower()) if t not in _STOP]


class Index:
    """BM25 over text chunks and figure descriptions. Each document is one passage with a source and a page."""

    def __init__(self, kb, k1=1.4, b=0.75):
        self.k1, self.b = k1, b
        self.docs = []              # (source, page, kind, text)
        self.post = defaultdict(list)
        self.len = []
        for src in sorted(set(kb.chunks) | set(kb.visuals)):
            for r in kb.chunks.get(src, []):
                self._add(src, r.get("page", 0), "TEXT", r["content"])
            for r in kb.visuals.get(src, []):
                self._add(src, r.get("page", 0), "FIGURE", r["description"])
        n = len(self.docs)
        self.avg = (sum(self.len) / n) if n else 1.0
        self.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.post.items()}

    def _add(self, src, page, kind, text):
        ts = toks(text)
        i = len(self.docs)
        self.docs.append((src, page, kind, text))
        self.len.append(len(ts) or 1)
        tf = defaultdict(int)
        for t in ts:
            tf[t] += 1
        for t, c in tf.items():
            self.post[t].append((i, c))

    def search(self, query, k=12, sources=None, per_source=None, kind=None):
        q = toks(query)
        want_fig = any(w in q for w in FIG_WORDS)
        scores = defaultdict(float)
        for t in set(q):
            idf = self.idf.get(t)
            if not idf:
                continue
            for i, c in self.post[t]:
                if sources and self.docs[i][0] not in sources:
                    continue
                dl = self.len[i]
                scores[i] += idf * c * (self.k1 + 1) / (c + self.k1 * (1 - self.b + self.b * dl / self.avg))
        if want_fig:
            for i in scores:
                if self.docs[i][2] == "FIGURE":
                    scores[i] *= 1.25
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        out, seen = [], defaultdict(int)
        for i, sc in ranked:
            src, page, dkind, text = self.docs[i]
            if kind and dkind != kind:
                continue
            if per_source and seen[src] >= per_source:
                continue
            seen[src] += 1
            out.append({"source": src, "page": page, "kind": dkind, "text": text, "score": round(sc, 2)})
            if len(out) >= k:
                break
        return out
