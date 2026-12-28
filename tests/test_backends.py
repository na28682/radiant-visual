import base64
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from radiant_visual import bfl, env, illustrate, llm, store
from radiant_visual.render import page

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


class Fake(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(data)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        Fake.seen.append((self.path, dict(self.headers), body))
        base = f"http://127.0.0.1:{self.server.server_port}"
        if self.path.startswith("/v1/flux"):
            if self.headers.get("x-key") != "k":
                return self._send(403, {"detail": "bad key"})
            return self._send(200, {"id": "i1", "polling_url": base + "/poll/i1"})
        if self.path.endswith("/chat/completions"):
            return self._send(200, {"choices": [{"message": {"content": '{"ok": true}'}}]})
        self._send(404, {})

    def do_GET(self):
        base = f"http://127.0.0.1:{self.server.server_port}"
        if self.path == "/poll/i1":
            Fake.polls = getattr(Fake, "polls", 0) + 1
            if Fake.polls < 2:
                return self._send(200, {"status": "Pending"})
            return self._send(200, {"status": "Ready", "result": {"sample": base + "/img.png"}})
        if self.path == "/img.png":
            return self._send(200, PNG, "image/png")
        self._send(404, {})


class Backends(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()

    def test_page_script_parses(self):
        import re
        import shutil
        import subprocess
        from radiant_visual.chat_ui import UI
        from radiant_visual.viewer import VIEWER
        if not shutil.which("node"):
            self.skipTest("needs node")
        js = "\n".join(re.findall(r"<script>(.*?)</script>", UI.replace("__VIEWER__", VIEWER).replace("__CONFIG__", "{}"), re.S))
        r = subprocess.run(["node", "--check", "-"], input=js, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:500])

    def test_model_lists(self):
        from unittest import mock
        with mock.patch.object(llm, "_openai_route", lambda: {"key": "list-test", "base": "http://x/v1", "prefix": "@s/"}), \
             mock.patch.object(llm, "_get", lambda *a, **k: {"data": [{"id": "@s/" + i} for i in (
                 "gpt-4o", "gpt-5", "gpt-5.4", "gpt-5.4-2026-03-05", "gpt-6.2-sol", "gpt-6-sol", "gpt-image-2", "gpt-5.4-pro", "o1", "dall-e-3")] + [{"id": "@other/gpt-9"}]}):
            self.assertEqual([m["id"] for m in llm.list_models("openai")], ["gpt-5.4", "gpt-6.2-sol", "gpt-6-sol", "gpt-4o"])
        tags = {"models": [{"name": "text:1", "capabilities": ["completion"]}, {"name": "eyes:1", "capabilities": ["completion", "vision"]},
                           {"name": "embed:1", "capabilities": ["embedding"]}]}
        with mock.patch.object(llm, "ollama_base_url", lambda: "http://x/v1"), mock.patch.object(llm, "_get", lambda *a, **k: tags):
            self.assertEqual([(m["id"], m["note"]) for m in llm.list_models("ollama")], [("eyes:1", ""), ("text:1", "no picture check")])
            self.assertEqual(llm.default_model("ollama"), "eyes:1")
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}), self.assertRaises(llm.LLMError):
            llm.list_models("gemini")

    def setUp(self):
        Fake.seen.clear(); Fake.polls = 0
        self._env = dict(os.environ)

    def tearDown(self):
        os.environ.clear(); os.environ.update(self._env)

    def test_bfl_generate_submits_polls_and_downloads(self):
        os.environ.update(BFL_API_KEY="k", BFL_API_BASE=self.base)
        png, info = bfl.generate("a test", poll_every=0.01)
        self.assertEqual(png, PNG)
        path, headers, body = Fake.seen[0]
        self.assertEqual(path, "/v1/flux-2-pro")
        self.assertEqual(body["prompt"], "a test")
        self.assertEqual(body["output_format"], "png")
        self.assertIs(body["disable_pup"], True)        # otherwise the pro model rewrites the labels
        self.assertEqual(info["model"], "flux-2-pro")

    def test_bfl_needs_key_and_reports_http_errors(self):
        os.environ.pop("BFL_API_KEY", None)
        with self.assertRaises(bfl.BFLError):
            bfl.generate("x")
        os.environ.update(BFL_API_KEY="wrong", BFL_API_BASE=self.base)
        with self.assertRaises(bfl.BFLError) as c:
            bfl.generate("x")
        self.assertIn("403", str(c.exception))

    def test_flux_3_payloads_only_use_accepted_fields(self):
        os.environ.update(BFL_API_KEY="k", BFL_API_BASE=self.base)
        for model, fields in (("flux-3-image", {"prompt", "width", "height", "grounding"}),
                              ("flux-3.1-image", {"prompt", "width", "height", "output_format"})):
            Fake.seen.clear()
            bfl.generate("x", model=model, seed=1, poll_every=0.01)
            self.assertEqual(set(Fake.seen[0][2]), fields)

    def test_every_sample_panel_prompt_carries_its_labels(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "examples", "1167010.spec.json"), encoding="utf-8-sig") as f:
            spec = json.load(f)
        for p in spec["panels"]:
            pr = illustrate.build_prompt(p)
            for it in p.get("nodes", []) + p.get("sets", []) + p.get("items", []):
                self.assertIn(it.get("label") or it.get("title"), pr)
            for r in p.get("rows", []):
                for c in (r["cells"] if isinstance(r, dict) else r):
                    self.assertIn(c, pr)

    def test_prompt_has_labels_and_arrows(self):
        p = {"type": "flow", "title": "Workflow", "caption": "How it works",
             "nodes": [{"id": "a", "label": "Fuel cask"}, {"id": "b", "label": "Monitor"}],
             "edges": [{"from": "a", "to": "b", "label": "scan"}]}
        pr = illustrate.build_prompt(p)
        self.assertIn('One arrow goes from "Fuel cask" to "Monitor", labelled "scan".', pr)
        self.assertTrue(pr.startswith("A flowchart of exactly 2 boxes"))      # FLUX.2 weighs the first words most
        self.assertNotRegex(pr, r"(?i)\b(?:no|not|without|don't)\b")          # and it has no negative prompts
        self.assertIn("Fuel cask", pr)

    def test_attach_and_render_marks_image_as_unchecked(self):
        os.environ.update(BFL_API_KEY="k", BFL_API_BASE=self.base)
        spec = {"panels": [{"id": "p1", "type": "steps", "title": "T", "items": [{"title": "s", "text": "t"}],
                            "evidence": []}]}
        errors = []
        self.assertEqual(illustrate.attach(spec, on_error=lambda i, e: errors.append(e)), 1)
        self.assertFalse(errors)
        html = page.render_panel(spec["panels"][0], "p1")
        self.assertIn("data:image/png;base64,", html)
        self.assertIn("not proof of what the paper says", html)
        self.assertLess(html.index("<img"), html.index('class="exact"'))

    def test_attach_skips_failures(self):
        os.environ.update(BFL_API_KEY="wrong", BFL_API_BASE=self.base)
        spec = {"panels": [{"id": "p1", "type": "steps", "title": "T", "items": [], "evidence": []}]}
        errors = []
        self.assertEqual(illustrate.attach(spec, on_error=lambda i, e: errors.append(i)), 0)
        self.assertEqual(errors, ["p1"])
        self.assertNotIn("illustration", spec["panels"][0])

    def test_cache_pays_once_and_fresh_redraws(self):
        os.environ.update(BFL_API_KEY="k", BFL_API_BASE=self.base)
        p = {"id": "p", "type": "steps", "title": "T", "items": [{"title": "a"}]}
        d = tempfile.mkdtemp()
        posts = lambda: sum(x[0].startswith("/v1/flux") for x in Fake.seen)
        self.assertFalse(illustrate.draw_panel(p, cache_dir=d)["cached"])
        again = illustrate.draw_panel(p, cache_dir=d)
        self.assertTrue(again["cached"])
        self.assertEqual((again["cost"], posts()), (0, 1))
        illustrate.draw_panel(p, cache_dir=d, fresh=True)
        illustrate.draw_panel(p, cache_dir=d, note="bigger text")
        self.assertEqual(posts(), 3)
        self.assertIn("bigger text", Fake.seen[-1][2]["prompt"])

    def test_store_keeps_every_picture_drawn_at_once(self):
        d = tempfile.mkdtemp()
        st = store.Store(d)
        n = 6
        st.save({"id": "0123abcd", "question": "q", "title": "t", "answer": "a", "drawable": True, "panels": [
            {"id": f"p{i}", "type": "steps", "title": "T", "items": [{"title": "s"}], "evidence": []} for i in range(n)]})
        ts = [threading.Thread(target=st.set_illustration, args=("0123abcd", i, {"data_uri": "data:image/png;base64,AA=="})) for i in range(n)]
        [x.start() for x in ts]; [x.join() for x in ts]
        self.assertEqual(st.public(store.Store(d).load("0123abcd"))["drawn"], [True] * n)
        self.assertEqual([h["id"] for h in st.recent()], ["0123abcd"])
        for bad in ("../../etc", "", None, "ffffffff"):
            with self.assertRaises(KeyError):
                st.load(bad)

    def test_ollama_and_vllm_use_openai_compatible_route(self):
        os.environ["OLLAMA_BASE_URL"] = self.base + "/v1"
        self.assertEqual(llm.make_llm("ollama")("sys", "user"), '{"ok": true}')
        os.environ.update(VLLM_BASE_URL=self.base + "/v1", VLLM_API_KEY="vk")
        self.assertEqual(llm.make_llm("vllm", "gemma")("sys", "user"), '{"ok": true}')
        path, headers, body = Fake.seen[-1]
        self.assertEqual(headers.get("Authorization"), "Bearer vk")
        self.assertEqual(body["model"], "gemma")
        with self.assertRaises(llm.LLMError):
            llm.make_llm("vllm")

    def test_env_changes_are_picked_up_without_a_restart(self):
        f = os.path.join(tempfile.mkdtemp(), ".env")
        os.environ.update(RADIANT_VISUAL_ENV_FILE=f, RV_MINE="shell")
        for i, (text, want) in enumerate((("RV_N=1\nRV_MINE=x", "1"), ("RV_N=2", "2"), ("RV_N=", None))):
            with open(f, "w") as h:
                h.write(text)
            os.utime(f, ns=(i + 1, i + 1))
            env.refresh()
            self.assertEqual((os.environ.get("RV_N"), os.environ["RV_MINE"]), (want, "shell"))

    def test_env_file_parsing_and_no_override(self):
        d = tempfile.mkdtemp()
        f = os.path.join(d, ".env")
        open(f, "w").write('# c\nRV_A=1\nexport RV_B="two words"\nRV_C=x # note\nRV_D=\nRV_E=keep\n')
        os.environ["RV_E"] = "already"
        os.environ.pop("RV_A", None)
        self.assertEqual(env.load(f), f)
        self.assertEqual((os.environ["RV_A"], os.environ["RV_B"], os.environ["RV_C"]), ("1", "two words", "x"))
        self.assertEqual(os.environ["RV_E"], "already")
        self.assertNotIn("RV_D", os.environ)
        for k in ("RV_A", "RV_B", "RV_C"):
            os.environ.pop(k, None)


if __name__ == "__main__":
    unittest.main()
