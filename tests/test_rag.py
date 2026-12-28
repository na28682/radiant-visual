"""LangChain pipeline. Skipped when the optional packages are missing."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from radiant_visual import answer, rag
from radiant_visual.library import Library
from test_radiant_visual import two_paper_kb


@unittest.skipUnless(rag.installed() and rag.installed(rag.NEEDS_VECTORS), "LangChain is not installed")
class Rag(unittest.TestCase):
    def setUp(self):
        from langchain_chroma import Chroma
        from langchain_core.embeddings import Embeddings

        class Toy(Embeddings):
            """Puts "coolant mover" next to the pump passage, which shares no word with it."""
            def embed_documents(self, texts):
                return [self.embed_query(t) for t in texts]

            def embed_query(self, t):
                return [1.0, 0.0] if "pump" in t.lower() or "coolant mover" in t.lower() else [0.0, 1.0]
        self.old = rag.embeddings
        rag.embeddings = Toy
        self.dir = two_paper_kb().dirs[0]
        lib = Library([self.dir])
        docs = lib.index.docs
        Chroma.from_texts([d[3] for d in docs], Toy(), collection_name=rag.COLLECTION,
                          metadatas=[{"source": d[0], "page": d[1], "doc_type": "figure" if d[2] == "FIGURE" else "text"} for d in docs],
                          persist_directory=os.path.join(self.dir, rag.STORE))
        self.cache = tempfile.mkdtemp()
        self.lib = Library([self.dir], self.cache)

    def tearDown(self):
        rag.embeddings = self.old

    def test_finds_by_meaning_what_keywords_miss(self):
        self.assertTrue(self.lib.pipeline.hybrid, self.lib.note)
        self.assertEqual(self.lib.index.search("coolant mover"), [])
        hit = self.lib.searcher().search("coolant mover", k=1)[0]
        self.assertEqual((hit["source"], hit["page"], hit["kind"]), ("a.pdf", 2, "TEXT"))

    def test_respects_ticked_papers_and_kind(self):
        s = self.lib.searcher()
        other = next(iter(self.lib.known - {"a.pdf"}))
        self.assertEqual({h["source"] for h in s.search("coolant mover pump", sources={other})}, {other})
        self.assertTrue(all(h["kind"] == "FIGURE" for h in s.search("pump", kind="FIGURE")))

    def test_answer_through_the_chain(self):
        from langchain_core.language_models.fake_chat_models import FakeListChatModel
        import langchain_openai
        reply = json.dumps({"title": "Pump", "answer": "40 L/min.", "panels": [
            {"id": "x", "type": "bars", "title": "Flow", "items": [{"label": "Pump", "value": 40}],
             "evidence": [{"source": "a.pdf", "page": 2, "quote": "The pump must deliver 40 liters per minute at 3 bar of pressure"}]}]})
        real, langchain_openai.ChatOpenAI = langchain_openai.ChatOpenAI, lambda **kw: FakeListChatModel(responses=[reply])
        os.environ["OPENAI_API_KEY"] = "k"
        try:
            out = answer.ask(self.lib.kb, self.lib.searcher(), self.lib.checker, rag.make_llm("openai"), "coolant mover {braces}")
        finally:
            langchain_openai.ChatOpenAI = real
            del os.environ["OPENAI_API_KEY"]
        self.assertTrue(out["drawable"])
        self.assertEqual(out["grounding"]["matched"], 1)

    def test_original_store_is_not_opened(self):
        self.assertTrue(os.listdir(self.cache))
        before = os.stat(os.path.join(self.dir, rag.STORE, "chroma.sqlite3")).st_mtime_ns
        self.lib.searcher().search("pump")
        self.assertEqual(os.stat(os.path.join(self.dir, rag.STORE, "chroma.sqlite3")).st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
