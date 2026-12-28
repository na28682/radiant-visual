"""RADIANT-Visual chat: ask a question, get a visual answer. Standard library only."""
import base64
import json
import os
import re
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import answer as ans, bfl, brief, build, cad, companion, demo as demomod, env, illustrate, imagine, llm as llmmod, looks, rag, review
from .chat_ui import UI
from .viewer import VIEWER
from .library import Shelf
from .render import page
from .store import Store

FLUX_MODELS = ["flux-2-pro", "flux-2-flex", "flux-3-image", "flux-3.1-image"]


def serve(dirs, port, out_dir, host="127.0.0.1"):
    """`dirs`: Visual-Parser output folders. Empty means the last one used; it can be changed in the window."""
    os.makedirs(out_dir, exist_ok=True)
    print("Indexing the papers (about 10 seconds)...")
    shelf = Shelf(dirs, out_dir)
    print(f"{len(shelf.current.papers)} papers loaded.")
    demo_path = demomod.default_spec_path()
    cache_dir = os.path.join(out_dir, "flux_cache")
    store = Store(out_dir)
    models_dir, pictures = os.path.join(out_dir, "models"), os.path.join(out_dir, "pictures")
    if not illustrate.enabled():
        print("BFL_API_KEY is not set, so FLUX is off and the exact drawings are shown.")

    def flux_models():
        """The default first. Read each time, because .env can change while the app runs."""
        return list(dict.fromkeys([os.environ.get("BFL_MODEL", "").strip() or bfl.DEFAULT_MODEL] + FLUX_MODELS))

    def ui():
        env.refresh()
        models = flux_models()
        has_llm = any(os.environ.get(k, "").strip() for k in ("OPENAI_API_KEY", "PORTKEY_API_KEY"))
        config = json.dumps({"flux": illustrate.enabled(), "model": models[0], "models": models, "price": bfl.PRICE, "cad": cad.installed(),
                             "provider": "openai" if has_llm else "gemini" if os.environ.get("GEMINI_API_KEY", "").strip() else "demo",
                             "looks": [[k, v["name"], v["group"], v["hint"]] for k, v in looks.LOOKS.items()]}).replace("<", "\\u003c")
        return UI.replace("__VIEWER__", VIEWER).replace("__CSS__", page.CSS).replace("__ICON__", page.FAVICON).replace("__CONFIG__", config)

    def get_llm(provider, model, langchain=False):
        if provider == "demo":
            if not demo_path:
                raise llmmod.LLMError("Demo mode needs examples/1167010.spec.json next to the package.")
            return demomod.make_demo_llm(demo_path)
        return (rag if langchain else llmmod).make_llm(provider, model or None)

    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def _json(self, code, obj):
            self._send(code, json.dumps(obj), "application/json")

        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            if path == "/":
                return self._send(200, ui())
            if path == "/api/sources":
                return self._json(200, shelf.describe())
            if path == "/api/figures":
                src = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("source", [""])[0]
                return self._json(200, shelf.current.figures(src))
            if path == "/api/companion":
                env.refresh()
                return self._json(200, companion.describe())
            if path == "/api/models":
                env.refresh()
                try:
                    return self._json(200, llmmod.list_models(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("provider", [""])[0]))
                except llmmod.LLMError as e:
                    return self._json(200, {"error": str(e)})
            if path == "/api/history":
                return self._json(200, store.recent())
            if path.startswith("/api/answer/"):
                try:
                    return self._json(200, store.public(store.load(path.rsplit("/", 1)[1])))
                except KeyError:
                    return self._json(404, {"error": "That answer is no longer saved."})
            m = re.fullmatch(r"/models/([0-9a-f]{16})/([\w.]+)", path)
            if m and m.group(2) in cad.FILES and os.path.isfile(os.path.join(models_dir, *m.groups())):
                with open(os.path.join(models_dir, *m.groups()), "rb") as f:
                    return self._send(200, f.read(), cad.FILES[m.group(2)])
            if path == "/page":
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                try:
                    return self._send(200, shelf.pages.png(q["source"][0], int(q["page"][0]), 320 if q.get("small") else 1200), "image/png")
                except (KeyError, ValueError):
                    return self._send(404, "Not found")
                except Exception:       # a damaged PDF
                    return self._send(404, "This page could not be read")
            if path.startswith("/out/"):
                fp = os.path.join(out_dir, os.path.basename(path))
                if os.path.isfile(fp):
                    return self._send(200, open(fp, "rb").read())
            self._send(404, "Not found")

        def do_POST(self):
            route = {"/api/ask": self._ask, "/api/plan": self._plan, "/api/draw": self._draw, "/api/review": self._review, "/api/findfigures": self._find, "/api/figure": self._figure,
                     "/api/sources": self._sources}.get(self.path)
            if not route:
                return self._send(404, "Not found")
            # Other websites cannot send this type without permission, so they cannot spend credits through the browser.
            if self.headers.get_content_type() != "application/json":
                return self._json(415, {"error": "Send JSON."})
            env.refresh()
            try:
                n = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("The request must be a JSON object.")
                code, out = route(body)
            except (llmmod.LLMError, bfl.BFLError, ValueError) as e:
                code, out = 500, {"error": str(e)}
            except Exception as e:  # never include keys; show the message only
                code, out = 500, {"error": f"{type(e).__name__}: {e}"}
            self._json(code, out)

        def _request(self, body):
            """The fields that a plan and an answer share. Raises ValueError with a message for the user."""
            question = str(body.get("question", "")).strip()[:1000]
            provider = body.get("provider", "demo")
            lib = shelf.current
            sources = lib.pick(body.get("sources"))
            if not question:
                raise ValueError("Please type a question.")
            if provider != "demo" and provider not in llmmod.PROVIDERS:
                raise ValueError("Unknown provider.")
            if not lib.papers:
                raise ValueError("Choose a paper database under Sources first.")
            hist = [{"q": str(h.get("q", ""))[:300], "a": str(h.get("a", ""))[:600]} for h in body.get("history", [])[-3:]]
            if body.get("radiant"):         # continue an answer from RADIANT-LLM: its text is the context, and its papers are searched first
                t = companion.turn(body["radiant"])
                own = set(t["cited"]) & lib.known
                sources = (own if sources is None else own & sources) or sources
                hist = [{"q": t["q"][:600], "a": t["a"][:3500]}]
            return question, provider, str(body.get("model") or "")[:80], lib, sources, hist, lib.searcher(body.get("engine", "langchain"))

        def _plan(self, body):
            """What to ask the user before drawing. Uses the language model, never FLUX."""
            question, provider, model, lib, sources, hist, index = self._request(body)
            mode = body.get("mode")
            if provider == "demo" and mode != "imagine":    # the prepared questions are already specific
                return 200, {"restate": "", "questions": [], "output": brief.wording(question) or "flux", "look": brief.named_look(question), "note": ""}
            fn = None if provider == "demo" else companion.guided(get_llm(provider, model, index is not lib.index), question, self._skills(body))[0]
            hits = index.search(question, k=8, sources=sources, per_source=3) if fn else []
            return 200, brief.plan(fn, question, hits, mode, hist)

        def _ask(self, body):
            question, provider, model, lib, sources, hist, index = self._request(body)
            langchain = index is not lib.index
            details = brief.clean_details(body.get("details"))
            guide = []
            def model_fn():
                fn, names = companion.guided(get_llm(provider, model, langchain), question, self._skills(body))
                guide.extend(names)
                return fn
            if body.get("mode") == "build":
                fn = None if provider == "demo" else model_fn()
                out = build.make(lib, fn, question, models_dir, hist, sources=sources, provider=provider, model=model, index=index, details=details)
            elif body.get("mode") == "imagine":
                fn = None if provider == "demo" else model_fn()
                out = imagine.imagine(lib, fn, question, hist, sources=sources, style=self._look(body), provider=provider, model=model,
                                      index=index, details=details)
            else:
                out = ans.ask(lib.kb, index, lib.checker, get_llm(provider, model) if provider == "demo" else model_fn(), question, hist,
                              sources=sources, provider=provider, model=model, details=details)
            for p in out["panels"]:
                p["style"] = self._look(body)
            out["engine"] = "langchain" if langchain else "builtin"
            out["details"] = details
            out["skills"] = guide
            if body.get("radiant"):
                out["radiant"] = {"q": hist[0]["q"], "cited": sorted(set(companion.turn(body["radiant"])["cited"]) & lib.known)}
            return self._saved(out)

        @staticmethod
        def _skills(body):
            return [str(x) for x in body["skills"]] if isinstance(body.get("skills"), list) else None

        @staticmethod
        def _look(body):
            return body.get("look") if body.get("look") in looks.LOOKS else looks.DEFAULT

        def _find(self, body):
            """Figures in the papers that fit the words, with the original page where its PDF is at hand."""
            lib = shelf.current
            figs = lib.find_figures(str(body.get("question", ""))[:600], lib.pick(body.get("sources")), body.get("engine", "langchain"))
            return 200, [{**f, "paper": next((p["title"] for p in lib.papers if p["source"] == f["source"]), f["source"]),
                          "seen": shelf.pages.has(f["source"])} for f in figs]

        def _sources(self, body):
            if "pdfs" in body:
                shelf.set_pdfs(body["pdfs"])
            else:
                shelf.open(body.get("path"))
            return 200, shelf.describe()

        def _figure(self, body):
            return self._saved(imagine.redraw_figure(shelf.current, str(body.get("source", "")), body.get("index"), self._look(body)))

        def _saved(self, out):
            out.pop("panels_html")      # always rendered from the saved panels
            store.save(out)
            return 200, store.public(out)

        def _draw(self, body):
            """Draw one panel of a saved answer. The window calls this once per panel, so pictures arrive one by one."""
            if not illustrate.enabled():
                return 400, {"error": "BFL_API_KEY is not set."}
            models = flux_models()
            model = body.get("model") or models[0]
            if model not in models:
                return 400, {"error": "Unknown FLUX model."}
            try:
                rec = store.load(body.get("id"))
            except KeyError:
                return 404, {"error": "That answer is no longer saved."}
            i = body.get("panel")
            if type(i) is not int or not 0 <= i < len(rec["panels"]) or not rec.get("drawable"):
                return 400, {"error": "This panel cannot be drawn."}
            note = " ".join(str(body.get("note") or "").split())[:300]
            panel = dict(rec["panels"][i])
            if body.get("look") in looks.LOOKS:
                panel["style"] = body["look"]
            old = (panel.get("illustration") or {}).get("review")
            fix = bool(body.get("fix")) and bool(old)
            ill = illustrate.draw_panel(panel, model, cache_dir, fresh=bool(body.get("fresh")) or fix, note=note,
                                        stress=review.corrections(panel, old) if fix else "")
            rec = store.set_illustration(rec["id"], i, ill, panel.get("style"), keep=fix)
            try:
                os.makedirs(pictures, exist_ok=True)
                slug = lambda t, n: re.sub(r"[^A-Za-z0-9]+", "-", str(t))[:n].strip("-")
                name = f"{slug(rec['question'], 50)}__{rec['id']}-{i + 1}-{slug(panel.get('style'), 14)}-{time.strftime('%H%M%S')}.png"
                with open(os.path.join(pictures, name), "wb") as f:
                    f.write(base64.b64decode(ill["data_uri"].split(",", 1)[1]))
            except OSError:
                pass        # the picture is still in the answer
            return 200, {"html": store.panel_html(rec, i), "cost": ill["cost"], "cached": ill["cached"]}

        def _review(self, body):
            """Read a finished picture back and compare it with what was asked for. Uses the language model, never FLUX."""
            try:
                rec = store.load(body.get("id"))
                i = body.get("panel")
                panel = rec["panels"][i] if type(i) is int and i >= 0 else {}
                head, data = panel["illustration"]["data_uri"].split(",", 1)
            except (KeyError, IndexError, TypeError):
                return 404, {"error": "There is no picture to check."}
            reader = llmmod.make_reader(body.get("provider"), str(body.get("model") or "")[:80] or None)
            try:
                res = review.review(panel, reader, base64.b64decode(data), head[5:].split(";")[0])
            except (llmmod.LLMError, ValueError) as e:
                store.set_review(rec["id"], i, None)
                return 500, {"error": f"The picture could not be checked: {str(e)[:200]}"}
            before = (panel.get("before") or {}).get("review") or {}
            worse = bool(before) and res["score"] < before.get("score", 0)
            rec = store.set_review(rec["id"], i, res, keep_old=worse)
            return 200, {"html": store.panel_html(rec, i), "score": res["score"], "kept_old": worse}

        def log_message(self, *a):
            pass

    print(f"RADIANT-Visual chat running at http://{host}:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((host, port), H).serve_forever()
