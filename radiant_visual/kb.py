"""Read the Visual Parser output (01_chunks_kb.jsonl, 02_visuals_kb.jsonl, 03_metadata_kb.jsonl)."""
import json
import os
from collections import defaultdict


def _read(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


class KB:
    """One or more parser output folders merged together (later folders win per paper)."""

    def __init__(self, dirs):
        self.dirs = [dirs] if isinstance(dirs, str) else list(dirs)
        self.chunks = defaultdict(list)
        self.visuals = defaultdict(list)
        self.meta = {}
        for d in self.dirs:
            c, v, m = defaultdict(list), defaultdict(list), {}
            for r in _read(os.path.join(d, "01_chunks_kb.jsonl")):
                c[r["source"]].append(r)
            for r in _read(os.path.join(d, "02_visuals_kb.jsonl")):
                v[r["source"]].append(r)
            for r in _read(os.path.join(d, "03_metadata_kb.jsonl")):
                m[r["source"]] = r
            for s in set(c) | set(v) | set(m):
                if s in c:
                    self.chunks[s] = sorted(c[s], key=lambda r: (r.get("page", 0), r.get("chunk_index", 0)))
                if s in v:
                    self.visuals[s] = sorted(v[s], key=lambda r: (r.get("page", 0), r.get("figure_index", 0)))
                if s in m:
                    self.meta[s] = m[s]

    def papers(self):
        out = []
        for s in sorted(set(self.chunks) | set(self.meta)):
            m = self.meta.get(s, {})
            out.append({"source": s, "title": m.get("title") or s,
                        "authors": m.get("authors", []), "chunks": len(self.chunks.get(s, [])),
                        "figures": len(self.visuals.get(s, []))})
        return out

    def page_texts(self, source):
        """page -> text (chunk text plus figure descriptions on that page)."""
        pages = defaultdict(list)
        for r in self.chunks.get(source, []):
            pages[r.get("page", 0)].append(r["content"])
        for r in self.visuals.get(source, []):
            pages[r.get("page", 0)].append(r["description"])
        return {p: "\n".join(t) for p, t in pages.items()}

    def context(self, source, max_chars=120000, focus=None):
        """Text handed to the LLM, labelled by page. Long papers are trimmed by relevance to `focus`."""
        pages_c = defaultdict(list)
        for r in self.chunks.get(source, []):
            pages_c[r.get("page", 0)].append(r["content"])
        figs = defaultdict(list)
        for r in self.visuals.get(source, []):
            figs[r.get("page", 0)].append(r["description"])
        blocks = []
        for p in sorted(set(pages_c) | set(figs)):
            if p in pages_c:
                blocks.append((p, "TEXT", " ".join(pages_c[p])))
            for d in figs.get(p, []):
                blocks.append((p, "FIGURE", d))
        total = sum(len(b[2]) for b in blocks)
        if total > max_chars:
            terms = [t for t in (focus or "").lower().split() if len(t) > 3]
            def score(b):
                s = 0.0
                if b[1] == "FIGURE":
                    s += 3
                low = b[2].lower()
                s += sum(low.count(t) for t in terms)
                if b[0] <= 8:
                    s += 1
                return -s
            keep, used = [], 0
            for b in sorted(blocks, key=score):
                if used + len(b[2]) > max_chars:
                    continue
                keep.append(b)
                used += len(b[2])
            blocks = sorted(keep, key=lambda b: (b[0], b[1] != "TEXT"))
        return "\n\n".join(f"[PDF page {p} | {kind}]\n{txt}" for p, kind, txt in blocks)
