"""A small local web app: pick a paper, pick a model, get a visual page. Standard library only."""
import html
import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import extract, illustrate, llm as llmmod
from .render import page

FORM = """<!doctype html><meta charset="utf-8"><title>RADIANT-Visual</title>{icon}
<style>body{{font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:860px;margin:30px auto;padding:0 18px;color:#0f172a}}
h1{{margin-bottom:2px}}label{{display:block;margin:14px 0 4px;font-weight:600}}select,input{{width:100%;padding:8px;font-size:15px}}
button{{margin-top:18px;padding:10px 18px;font-size:15px;background:#2563eb;color:#fff;border:0;border-radius:8px;cursor:pointer}}
.note{{color:#64748b;font-size:13.5px}}li{{margin:3px 0}}</style>
<h1>RADIANT-Visual</h1><p class="note">Pick a parsed paper and get a page of diagrams, charts and tables. Every panel lists the passages it came from.</p>
<form method="post" action="/generate">
<label>Paper</label><select name="paper">{papers}</select>
<label>Model provider</label><select name="provider"><option>openai</option><option>gemini</option><option>ollama</option><option>vllm</option></select>
<label>Model (optional)</label><input name="model" placeholder="leave empty for the default">
<label>Focus (optional)</label><input name="focus" placeholder="for example: the design workflow and its requirements">
<button>Generate</button></form>
<p class="note">Generating takes a minute or two. Keys are read from the environment (OPENAI_API_KEY, or PORTKEY_API_KEY and
PORTKEY_OPENAI_PROVIDER_SLUG, or GEMINI_API_KEY) and are never shown here.
When BFL_API_KEY is set, FLUX draws every panel, which costs BFL credits.</p>
<h3>Earlier pages</h3><ul>{old}</ul>"""


def serve(kb, port, out_dir, host="127.0.0.1"):
    os.makedirs(out_dir, exist_ok=True)

    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            if path == "/":
                opts = "".join(f'<option value="{html.escape(p["source"])}">{html.escape(p["source"])} — '
                               f'{html.escape(p["title"][:80])}</option>' for p in kb.papers())
                old = "".join(f'<li><a href="/out/{html.escape(f)}">{html.escape(f)}</a></li>'
                              for f in sorted(os.listdir(out_dir)) if f.endswith(".html"))
                return self._send(200, FORM.format(icon=page.FAVICON, papers=opts, old=old or "<li>none yet</li>"))
            if path.startswith("/out/"):
                name = os.path.basename(path)
                fp = os.path.join(out_dir, name)
                if os.path.isfile(fp):
                    return self._send(200, open(fp, "rb").read())
            self._send(404, "Not found")

        def do_POST(self):
            if self.path != "/generate":
                return self._send(404, "Not found")
            n = int(self.headers.get("Content-Length", 0))
            f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}
            paper = f.get("paper", "")
            if paper not in {p["source"] for p in kb.papers()}:
                return self._send(400, "Unknown paper")
            try:
                prov = f.get("provider", "openai")
                fn = llmmod.make_llm(prov, f.get("model") or None)
                spec, summ, _ = extract.build_spec(kb, paper, fn, focus=f.get("focus") or None, provider=prov,
                                                   model=f.get("model") or llmmod.DEFAULT_MODELS.get(prov, ""))
            except Exception as e:  # shown to the user, never includes keys
                return self._send(500, f"<p>Could not build the page: {html.escape(str(e))}</p><p><a href='/'>Back</a></p>")
            stem = os.path.splitext(paper)[0]
            name = f"{stem}-{prov}.html"
            with open(os.path.join(out_dir, f"{stem}-{prov}.spec.json"), "w", encoding="utf-8") as fh:
                json.dump(spec, fh, indent=1, ensure_ascii=False)
            if illustrate.enabled():      # after the spec is saved, so the images are not stored in it
                illustrate.attach(spec, cache_dir=os.path.join(out_dir, "flux_cache"), on_error=lambda pid, e: print(f"  FLUX skipped panel {pid}: {e}"))
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
                fh.write(page.render_page(spec, summ))
            self.send_response(303)
            self.send_header("Location", f"/out/{name}")
            self.end_headers()

        def log_message(self, *a):
            pass

    print(f"RADIANT-Visual running at http://{host}:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((host, port), H).serve_forever()
