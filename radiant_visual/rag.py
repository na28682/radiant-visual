"""The LangChain RAG pipeline. Optional: pip install ".[langchain]". Without it the app uses its own keyword search.

    question -> EnsembleRetriever( keyword BM25 + Chroma vector search ) -> prompt | chat model | text -> quote check -> FLUX

Vector search uses the `kb_vector_store` folder that RADIANT-LLM builds next to the parsed papers. It must be queried with
the model that built it: BAAI/bge-base-en-v1.5, which runs on this machine (RADIANT_LOCAL_EMBEDDING_MODEL to change).
The store is copied first and only the copy is opened, because a newer Chroma can upgrade files RADIANT-LLM relies on.
"""
import hashlib
import importlib.util
import os
import shutil
import threading

STORE = "kb_vector_store"
COLLECTION = "langchain"
MODEL = "BAAI/bge-base-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "      # what the BGE models expect on queries
# How the two result lists are merged. LangChain's default constant (60) let passages that rank mediocre in both lists beat the
# best passage of either one. These values were chosen on half of a 60-passage test and checked on the other half.
RRF_CONSTANT, VECTOR_WEIGHT = 1, 0.7
NEEDS = ("langchain_core", "langchain_classic", "langchain_openai")
NEEDS_VECTORS = ("langchain_chroma", "langchain_huggingface", "sentence_transformers")

_embed_lock = threading.Lock()
_embeddings = {}


def installed(names=NEEDS):
    return all(importlib.util.find_spec(n) for n in names)


def embeddings():
    """The embedding model, loaded once per process."""
    name = os.environ.get("RADIANT_LOCAL_EMBEDDING_MODEL", "").strip() or MODEL
    with _embed_lock:
        if name not in _embeddings:
            from langchain_huggingface import HuggingFaceEmbeddings
            query = {"normalize_embeddings": True}
            if "bge" in name.lower() and "-en" in name.lower():
                query["prompt"] = QUERY_PREFIX
            _embeddings[name] = HuggingFaceEmbeddings(
                model_name=name, model_kwargs={"device": os.environ.get("RADIANT_LOCAL_EMBEDDING_DEVICE", "").strip() or "cpu"},
                encode_kwargs={"normalize_embeddings": True}, query_encode_kwargs=query)
        return _embeddings[name]


def private_copy(store, cache_dir):
    """Copy a store into cache_dir unless an up-to-date copy is there. Returns the path of the copy."""
    st = os.stat(os.path.join(store, "chroma.sqlite3"))
    key = hashlib.sha256(f"{os.path.abspath(store)}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:16]
    dest = os.path.join(cache_dir, key)
    if not os.path.isdir(dest):
        os.makedirs(cache_dir, exist_ok=True)
        tmp = dest + ".tmp"
        shutil.rmtree(tmp, ignore_errors=True)      # left over from an interrupted copy
        shutil.copytree(store, tmp)
        os.replace(tmp, dest)
    return dest


def _document(hit):
    from langchain_core.documents import Document
    return Document(page_content=hit["text"], metadata={k: hit[k] for k in ("source", "page", "kind")})


class Pipeline:
    """LangChain retrieval over one library. `search` has the same shape as retrieve.Index.search."""

    def __init__(self, index, dirs, cache_dir):
        self.index = index
        self.stores = []
        self.note = ""
        folders = [os.path.join(d, STORE) for d in dirs if os.path.isfile(os.path.join(d, STORE, "chroma.sqlite3"))]
        if not folders:
            self.note = "This folder has no kb_vector_store, so only keyword search is used."
        elif not installed(NEEDS_VECTORS):
            self.note = "The vector search packages are not installed, so only keyword search is used."
        else:
            from langchain_chroma import Chroma
            for f in folders:
                self.stores.append(Chroma(collection_name=COLLECTION, persist_directory=private_copy(f, cache_dir),
                                          embedding_function=embeddings()))

    @property
    def hybrid(self):
        return bool(self.stores)

    def _keyword(self, sources, kind, n):
        from langchain_core.runnables import RunnableLambda
        return RunnableLambda(lambda q: [_document(h) for h in self.index.search(q, k=n, sources=sources, kind=kind)])

    def _vector(self, store, sources, kind, n):
        from langchain_core.runnables import RunnableLambda
        rules = []
        if sources:
            rules.append({"source": {"$in": sorted(sources)}})
        if kind:
            rules.append({"doc_type": "figure" if kind == "FIGURE" else "text"})
        search = {"k": n}
        if rules:
            search["filter"] = rules[0] if len(rules) == 1 else {"$and": rules}

        def same_shape(docs):
            for d in docs:
                m = d.metadata
                d.metadata = {"source": m.get("source"), "page": m.get("page", 0),
                              "kind": "FIGURE" if m.get("doc_type") == "figure" else "TEXT"}
            return docs
        return store.as_retriever(search_kwargs=search) | RunnableLambda(same_shape)

    def retriever(self, sources=None, kind=None, n=40):
        """Keyword and vector search merged by reciprocal rank fusion."""
        from langchain_classic.retrievers import EnsembleRetriever
        parts = [self._keyword(sources, kind, n)] + [self._vector(s, sources, kind, n) for s in self.stores]
        weights = [1 - VECTOR_WEIGHT] + [VECTOR_WEIGHT / len(self.stores)] * len(self.stores) if self.stores else [1.0]
        return EnsembleRetriever(retrievers=parts, weights=weights, c=RRF_CONSTANT)

    def search(self, query, k=12, sources=None, per_source=None, kind=None):
        out, count = [], {}
        for d in self.retriever(sources, kind, max(40, k * 3)).invoke(query):
            m = d.metadata
            if per_source and count.get(m["source"], 0) >= per_source:
                continue
            count[m["source"]] = count.get(m["source"], 0) + 1
            out.append({"source": m["source"], "page": m["page"], "kind": m["kind"], "text": d.page_content, "score": 0})
            if len(out) >= k:
                break
        return out


def make_llm(provider, model=None):
    """prompt | chat model | text, as a function (system, user) -> text like llm.make_llm."""
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
    from . import llm as base
    prompt = ChatPromptTemplate.from_messages([("system", "{system}"), ("human", "{user}")])
    if provider == "gemini":        # keeps the app's own Gemini call, so no extra package is needed
        from langchain_core.runnables import RunnableLambda
        call = base.make_llm(provider, model)
        chat = RunnableLambda(lambda p: call(p.to_messages()[0].content, p.to_messages()[1].content))
    else:
        from langchain_openai import ChatOpenAI
        name = model or base.default_model(provider)
        if provider == "openai":
            r = base._openai_route()
            url, key, name = r["base"], r["key"], r["prefix"] + name
        elif provider == "ollama":
            url, key = base.ollama_base_url(), "ollama"
        elif provider == "vllm":
            url, key = os.environ.get("VLLM_BASE_URL", "").strip().rstrip("/"), os.environ.get("VLLM_API_KEY", "").strip() or "none"
            if not url or not name:
                raise base.LLMError("vLLM needs VLLM_BASE_URL and a model name.")
        else:
            raise base.LLMError(f"Unknown provider {provider!r}.")
        chat = ChatOpenAI(model=name, base_url=url, api_key=key, timeout=600, max_retries=1,
                          use_responses_api=False).bind(response_format={"type": "json_object"})
    chain = prompt | chat | StrOutputParser()

    def run(system, user):
        try:
            return chain.invoke({"system": system, "user": user})
        except base.LLMError:
            raise
        except Exception as e:      # one error type for the app, whatever the client library raised
            raise base.LLMError(f"{type(e).__name__}: {e}") from None
    return run
