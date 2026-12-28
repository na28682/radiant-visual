"""The paper database behind the chat window. It can be switched while the app runs, like RADIANT-LLM's local folder."""
import json
import os
import re
import threading

from . import grounding, rag
from .kb import KB
from .pages import Pages
from .retrieve import Index, toks

CHUNKS = "01_chunks_kb.jsonl"


def is_database(path):
    return os.path.isfile(os.path.join(path, CHUNKS))


def subject(description):
    """A short title for a parsed figure."""
    m = re.search(r"\*\*Subject:\*\*\s*(.+)", description)
    text = m.group(1) if m else description
    return " ".join(re.sub(r"[*#`]", "", text).split())[:160]


class Library:
    """One loaded database. Never changed after loading, so a request can keep using it while another one is loaded."""

    def __init__(self, dirs, cache_dir=None):
        """`cache_dir`: where copies of vector stores go. Without it, LangChain is not used."""
        self.dirs = [os.path.abspath(os.path.expanduser(d)) for d in dirs]
        self.kb = KB(self.dirs)
        self.index = Index(self.kb)
        self.checker = grounding.Checker(self.kb)
        self.papers = self.kb.papers()
        self.known = {p["source"] for p in self.papers}
        self.pipeline, self.note = None, ""
        if cache_dir and self.papers:
            if not rag.installed():
                self.note = "LangChain is not installed in this Python, so the built-in keyword search is used."
            else:
                try:
                    self.pipeline = rag.Pipeline(self.index, self.dirs, cache_dir)
                    self.note = self.pipeline.note
                except Exception as e:      # a broken store or a model that cannot be downloaded must not stop the app
                    self.note = f"LangChain could not start ({type(e).__name__}: {str(e)[:200]}). The built-in search is used."

    def searcher(self, engine="langchain"):
        """The LangChain pipeline when it is wanted and available, else the built-in index."""
        return self.pipeline if engine == "langchain" and self.pipeline else self.index

    def pick(self, sources):
        """The chosen papers as a set, or None for all of them. Raises ValueError for an unknown or empty choice."""
        if sources is None:
            return None
        chosen = {str(s) for s in sources} if isinstance(sources, list) else set()
        if not chosen:
            raise ValueError("Tick at least one paper under Sources.")
        if chosen - self.known:
            raise ValueError("Some ticked papers are not in this database. Reload the page.")
        return None if chosen == self.known else chosen

    def figures(self, source):
        return [{"page": r.get("page", 0), "index": i, "title": subject(r["description"])}
                for i, r in enumerate(self.kb.visuals.get(source, []))]

    def find_figures(self, query, sources=None, engine="langchain", k=8):
        """Figures whose parsed description fits the words, best first: [{source, page, index, title}]."""
        out, seen = [], set()
        for h in self.searcher(engine).search(query, k=k * 2, sources=sources, per_source=3, kind="FIGURE"):
            figs = self.kb.visuals.get(h["source"], [])
            here = [i for i, r in enumerate(figs) if str(r.get("page", 0)) == str(h["page"])]
            if not here:
                continue
            words = set(toks(h["text"]))        # the vector store cuts long descriptions, so match by shared words
            i = max(here, key=lambda n: len(words & set(toks(figs[n]["description"]))))
            if (h["source"], i) not in seen:
                seen.add((h["source"], i))
                out.append({"source": h["source"], "page": int(h["page"]), "index": i, "title": subject(figs[i]["description"])})
        return out[:k]


class Shelf:
    """The current library plus the folders used before, remembered in the output folder."""

    def __init__(self, dirs, out_dir):
        self.file = os.path.join(out_dir, "databases.json")
        self.cache = os.path.join(out_dir, "vector_cache")
        self.lock = threading.Lock()
        self.page_cache = os.path.join(out_dir, "pages")
        pdfs = []
        try:
            with open(self.file, encoding="utf-8") as f:
                saved = json.load(f)
            self.recent = [d for d in saved["recent"] if isinstance(d, str)]
            pdfs = [d for d in saved.get("pdfs", []) if isinstance(d, str) and os.path.isdir(d)]
        except (OSError, ValueError, KeyError, TypeError):
            self.recent = []
        if not dirs:
            dirs = [d for d in self.recent if is_database(d)][:1]
        self.pages = Pages(pdfs, self.page_cache)
        self.current = Library(dirs, self.cache)
        self._remember(self.current.dirs)

    def _remember(self, dirs):
        self.recent = list(dict.fromkeys(list(dirs) + self.recent))[:12]
        try:
            with open(self.file, "w", encoding="utf-8") as f:
                json.dump({"recent": self.recent, "pdfs": self.pages.dirs}, f, indent=1)
        except OSError:
            pass        # only a convenience

    def suggestions(self):
        """Folders used before, and databases next to them."""
        found = [d for d in self.recent if is_database(d)]
        for parent in dict.fromkeys(os.path.dirname(d) for d in list(found)):
            try:
                names = sorted(os.listdir(parent))[:300]
            except OSError:
                continue
            found += [os.path.join(parent, n) for n in names if is_database(os.path.join(parent, n))]
        return list(dict.fromkeys(found))[:30]

    def open(self, path):
        path = str(path or "").strip()
        if not path:
            raise ValueError("Enter the folder that holds your parsed papers.")
        path = os.path.abspath(os.path.expanduser(path))
        if not is_database(path):
            raise ValueError(f"No {CHUNKS} in {path}. Choose a folder made by Visual-Parser.")
        with self.lock:
            lib = Library([path], self.cache)
            if not lib.papers:
                raise ValueError(f"No papers could be read from {path}.")
            self.current = lib
            self._remember([path])
        return lib

    def set_pdfs(self, text):
        """Folders with the original PDFs, separated by ";". Empty means none."""
        dirs = [os.path.abspath(os.path.expanduser(d.strip())) for d in str(text or "").split(";") if d.strip()]
        for d in dirs:
            if not os.path.isdir(d):
                raise ValueError(f"There is no folder {d}.")
        self.pages = Pages(dirs, self.page_cache)
        self._remember([])

    def describe(self):
        lib = self.current
        return {"path": " + ".join(lib.dirs), "databases": self.suggestions(), "note": lib.note,
                "pdfs": "; ".join(self.pages.dirs), "pdf_count": sum(self.pages.has(s) for s in lib.known),
                "langchain": bool(lib.pipeline), "hybrid": bool(lib.pipeline and lib.pipeline.hybrid),
                "papers": [{k: p[k] for k in ("source", "title", "figures")} for p in lib.papers]}
