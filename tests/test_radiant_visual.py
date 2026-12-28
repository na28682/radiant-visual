import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from radiant_visual import answer, brief, demo, extract, grounding, illustrate, imagine, looks, spec as S
from radiant_visual.library import Library, Shelf
from radiant_visual.retrieve import Index
from radiant_visual.kb import KB
from radiant_visual.render import flow, page, svgkit

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(os.path.dirname(HERE), "examples", "1167010.spec.json")


def make_kb():
    d = tempfile.mkdtemp()
    rows = [{"source": "t.pdf", "page": 3, "content": "The detector must find 5 grams of material at a 95% confidence limit. "
             "The false alarm rate should be less than 2%.", "chunk_index": 0},
            {"source": "t.pdf", "page": 4, "content": "Step one is design. Step two is review.", "chunk_index": 0}]
    with open(os.path.join(d, "01_chunks_kb.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))
    with open(os.path.join(d, "02_visuals_kb.jsonl"), "w") as f:
        f.write(json.dumps({"source": "t.pdf", "page": 4, "figure_index": 0, "description": "Flowchart with boxes Design and Review"}))
    with open(os.path.join(d, "03_metadata_kb.jsonl"), "w") as f:
        f.write(json.dumps({"source": "t.pdf", "title": "Test Paper", "authors": ["A, B"], "publication_date": "2020-01-01"}))
    return KB(d)


def good_spec():
    return {"paper": {"title": "x"}, "summary": "s", "panels": [
        {"id": "a", "type": "bars", "title": "T", "unit": "%", "items": [{"label": "L", "value": 95}, {"label": "M", "value": 2}],
         "evidence": [{"quote": "at a 95% confidence limit", "page": 3}, {"quote": "less than 2%", "page": 3}]},
        {"id": "b", "type": "flow", "title": "F", "nodes": [{"id": "d", "label": "Design"}, {"id": "r", "label": "Review"}],
         "edges": [{"from": "d", "to": "r"}], "evidence": [{"quote": "Step one is design. Step two is review.", "page": 4}]}]}


class Grounding(unittest.TestCase):
    def test_exact_and_missing(self):
        kb = make_kb()
        g = grounding.Grounder(kb.page_texts("t.pdf"))
        self.assertEqual(g.check("the false alarm rate should be less than 2%", 3)["status"], "exact")
        self.assertEqual(g.check("the false alarm rate should be less than 2%", 4)["status"], "wrong_page")
        self.assertEqual(g.check("the monitor detects ten kilograms of plutonium", 3)["status"], "missing")

    def test_literal_backslash_n_is_ignored(self):
        g = grounding.Grounder({1: "Access Control, Detection,\\nMonitoring, Alarms"})
        self.assertEqual(g.check("Access Control, Detection, Monitoring, Alarms", 1)["status"], "exact")

    def test_unsupported_number_is_flagged(self):
        kb = make_kb()
        s = good_spec()
        s["panels"][0]["items"][1]["value"] = 7
        summ = grounding.check_spec(s, kb.page_texts("t.pdf"))
        self.assertIn(("T", "7"), summ["unsupported_numbers"])


class Spec(unittest.TestCase):
    def test_sample_spec_is_valid(self):
        self.assertEqual(S.validate(json.load(open(SAMPLE, encoding="utf-8-sig"))), [])

    def test_bad_edge_is_reported(self):
        s = good_spec()
        s["panels"][1]["edges"].append({"from": "d", "to": "zzz"})
        self.assertTrue(any("unknown node" in e for e in S.validate(s)))

    def test_data_nested_under_the_type_name_is_accepted(self):
        spec = good_spec()
        for p, keys in zip(spec["panels"], (("items", "unit"), ("nodes", "edges"))):
            p[p["type"]] = {k: p.pop(k) for k in keys}
        self.assertEqual(S.validate(spec), [])
        self.assertEqual(len(spec["panels"][1]["nodes"]), 2)
        steps = [{"type": "steps", "title": "T", "steps": [{"title": "a"}], "evidence": [{"quote": "q", "page": 1}]}]
        self.assertEqual(S.validate_panels(steps), [])

    def test_missing_evidence_is_reported(self):
        s = good_spec()
        s["panels"][0]["evidence"] = []
        self.assertTrue(any("no evidence" in e for e in S.validate(s)))


class Render(unittest.TestCase):
    def test_sample_flows_do_not_overlap(self):
        spec = json.load(open(SAMPLE, encoding="utf-8-sig"))
        for p in spec["panels"]:
            if p["type"] == "flow":
                self.assertEqual(flow.overlaps(p), [], p["id"])

    def test_page_renders_every_panel(self):
        spec = json.load(open(SAMPLE, encoding="utf-8-sig"))
        html = page.render_page(spec, None)
        for p in spec["panels"]:
            self.assertIn(f'id="{p["id"]}"', html)
        self.assertEqual(html.count("<svg "), sum(p["type"] in ("flow", "venn3", "bars") for p in spec["panels"]))

    def test_text_is_escaped(self):
        s = good_spec()
        s["summary"] = "<script>alert(1)</script>"
        self.assertNotIn("<script>alert", page.render_page(s, None))

    def test_wrap_keeps_all_words(self):
        t = "alpha beta gamma delta epsilon zeta eta theta"
        self.assertEqual(" ".join(svgkit.wrap(t, 90, 12)).split(), t.split())

    def test_cycle_becomes_loop(self):
        p = {"nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
             "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "a"}]}
        self.assertIn("<path", flow.render(p, "t"))


class Pipeline(unittest.TestCase):
    def test_repair_loop_fixes_a_made_up_quote(self):
        kb = make_kb()
        bad = good_spec()
        bad["panels"][0]["evidence"][0]["quote"] = "at a 99% confidence limit for ten kilograms"
        replies = ["```json\n" + json.dumps(bad) + "\n```", json.dumps(good_spec())]
        calls = []
        def fake(system, user):
            calls.append(user)
            return replies[len(calls) - 1]
        spec, summ, log = extract.build_spec(kb, "t.pdf", fake)
        self.assertEqual(len(calls), 2)
        self.assertIn("quote not found", calls[1])
        self.assertEqual(summ["missing"], 0)
        self.assertEqual(spec["paper"]["title"], "Test Paper")       # taken from metadata, not the model
        self.assertEqual(spec["paper"]["year"], "2020")

    def test_strict_drops_ungrounded_panels(self):
        kb = make_kb()
        bad = good_spec()
        bad["panels"][0]["evidence"] = [{"quote": "something the paper never says at all", "page": 3}]
        spec, summ, log = extract.build_spec(kb, "t.pdf", lambda s, u: json.dumps(bad), retries=0, strict=True)
        self.assertEqual([p["id"] for p in spec["panels"]], ["b"])

    def test_unknown_paper_raises(self):
        with self.assertRaises(ValueError):
            extract.build_spec(make_kb(), "nope.pdf", lambda s, u: "{}")


def two_paper_kb():
    d = tempfile.mkdtemp()
    rows = [{"source": "a.pdf", "page": 2, "content": "The pump must deliver 40 liters per minute at 3 bar of pressure.", "chunk_index": 0},
            {"source": "a.pdf", "page": 5, "content": "Cooling water enters the heat exchanger and leaves the condenser.", "chunk_index": 0},
            {"source": "b.pdf", "page": 1, "content": "The doorway monitor must detect 0.5 gram of plutonium behind brass shielding.", "chunk_index": 0}]
    with open(os.path.join(d, "01_chunks_kb.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))
    return KB(d)


class Retrieval(unittest.TestCase):
    def test_finds_the_right_paper_and_page(self):
        ix = Index(two_paper_kb())
        top = ix.search("how much plutonium must the doorway monitor detect", k=3)[0]
        self.assertEqual((top["source"], top["page"]), ("b.pdf", 1))

    def test_source_filter(self):
        ix = Index(two_paper_kb())
        self.assertTrue(all(h["source"] == "a.pdf" for h in ix.search("water pump pressure", sources={"a.pdf"})))


class Brief(unittest.TestCase):
    HITS = [{"source": "a.pdf", "page": 2, "kind": "TEXT", "text": "The pump must deliver 40 liters per minute."}]

    def plan(self, reply, text="show me the pump", mode="explain"):
        return brief.plan(lambda s, u: reply if isinstance(reply, str) else json.dumps(reply), text, self.HITS, mode)

    def test_questions_are_cleaned(self):
        p = self.plan({"restate": "The pump.", "output": "flux", "look": "nonsense", "questions": [
            {"ask": "Which pump?", "options": ["Main", "Main", "Backup", None]}, {"ask": "One option?", "options": ["a"]}, "junk"]})
        self.assertEqual(p["questions"], [{"ask": "Which pump?", "options": ["Main", "Backup"]}])
        self.assertEqual((p["look"], p["note"]), ("", ""))

    def test_specific_request_needs_no_question(self):
        self.assertEqual(self.plan({"restate": "x", "questions": [], "output": "exact"})["questions"], [])

    def test_bad_reply_falls_back_to_general_questions(self):
        def broken(s, u):
            raise RuntimeError("down")
        for p in (self.plan("not json"), self.plan([1]), brief.plan(broken, "pump", self.HITS), brief.plan(None, "pump", [], "imagine")):
            self.assertGreaterEqual(len(p["questions"]), 2)

    def test_the_users_words_choose_the_output(self):
        flux, exact = {"questions": [], "output": "flux"}, {"questions": [], "output": "exact"}
        self.assertEqual(self.plan(flux, "bar chart of the false alarm rates")["output"], "exact")
        self.assertEqual(self.plan(flux, "show the exact values for each detector")["output"], "exact")
        self.assertEqual(self.plan(exact, "a poster of the false alarm rates")["output"], "flux")
        self.assertEqual(self.plan(exact, "draw the bar chart with FLUX")["output"], "flux")
        self.assertEqual(self.plan(flux, "alarm rates without FLUX")["output"], "exact")
        self.assertEqual(self.plan(exact, "alarm rates")["output"], "exact")
        self.assertEqual(self.plan(flux, "alarm rates")["output"], "flux")
        self.assertEqual(self.plan(exact, "pump", "imagine")["output"], "flux")

    def test_only_a_named_style_changes_the_style(self):
        guess = {"questions": [], "output": "flux", "look": "schematic"}
        self.assertEqual(self.plan(guess, "a control rod drive")["look"], "")
        self.assertEqual(self.plan(guess, "Blueprint of a control rod drive")["look"], "blueprint")
        self.assertEqual(self.plan(guess, "cutaway of a cask")["look"], "cutaway")
        self.assertTrue(set(brief._STYLE) <= set(looks.LOOKS))

    def test_answers_reach_the_search_and_the_model(self):
        details = brief.clean_details([{"q": "Which part?", "a": "the impeller"}, {"q": "Skip", "a": ""}, 5])
        self.assertEqual(details, [{"q": "Which part?", "a": "the impeller"}])
        seen, kb = [], two_paper_kb()
        def fake(s, u):
            seen.append(u)
            return "{}"
        out = answer.ask(kb, Index(kb), grounding.Checker(kb), fake, "water pump", details=details)
        self.assertIn("Which part? the impeller", seen[0])
        self.assertEqual(out["question"], "water pump")


class Answer(unittest.TestCase):
    def setUp(self):
        self.kb = two_paper_kb()
        self.ix = Index(self.kb)
        self.ck = grounding.Checker(self.kb)

    def reply(self, quote="The pump must deliver 40 liters per minute at 3 bar of pressure", value=40):
        return json.dumps({"title": "Pump", "answer": "The pump delivers 40 L/min.", "followups": ["next?"],
                           "panels": [{"id": "x", "type": "bars", "title": "Flow", "unit": "L/min", "items": [{"label": "Pump", "value": value}],
                                       "evidence": [{"source": "a.pdf", "quote": quote, "page": 2}]}]})

    def test_good_reply_gives_a_grounded_panel(self):
        out = answer.ask(self.kb, self.ix, self.ck, lambda s, u: self.reply(), "how much water does the pump deliver")
        self.assertEqual(out["grounding"]["matched"], out["grounding"]["total"])
        self.assertEqual(out["sources"], ["a.pdf"])
        self.assertIn("<svg", out["panels_html"][0])

    def test_one_visual_per_answer_and_the_best_one(self):
        good, bad = json.loads(self.reply()), json.loads(self.reply(quote="a sentence the paper never contains anywhere at all"))
        for i, p in enumerate((bad["panels"][0], good["panels"][0], good["panels"][0])):
            p = dict(p, id=f"n{i}")
            good.setdefault("all", []).append(p)
        good["panels"] = good.pop("all")
        calls = []
        def fake(s, u):
            calls.append(u)
            return json.dumps(good)
        out = answer.ask(self.kb, self.ix, self.ck, fake, "how much water does the pump deliver")
        self.assertEqual([p["id"] for p in out["panels"]], ["n1"])
        self.assertEqual(len(out["panels_html"]), 1)
        self.assertEqual(len(calls), 1)         # a discarded panel does not cost a repair

    def test_only_real_answers_are_drawable(self):
        ask = lambda reply, q: answer.ask(self.kb, self.ix, self.ck, lambda s, u: reply, q)["drawable"]
        self.assertTrue(ask(self.reply(), "how much water does the pump deliver"))
        self.assertFalse(ask("nope", "pump pressure"))
        self.assertFalse(ask("{}", "zzzz qqqq"))

    def test_made_up_quote_triggers_repair(self):
        replies = [self.reply(quote="The pump must deliver forty thousand liters per second"), self.reply()]
        calls = []
        def fake(s, u):
            calls.append(u)
            return replies[len(calls) - 1]
        out = answer.ask(self.kb, self.ix, self.ck, fake, "how much water does the pump deliver")
        self.assertEqual(len(calls), 2)
        self.assertIn("quote not found", calls[1])
        self.assertIn("<svg", out["panels_html"][0])

    def test_unusable_reply_still_returns_a_visual(self):
        out = answer.ask(self.kb, self.ix, self.ck, lambda s, u: "I cannot help with that.", "pump pressure")
        self.assertIn("Closest passages", out["panels_html"][0])
        self.assertEqual(out["grounding"]["matched"], out["grounding"]["total"])

    def test_ungrounded_panel_is_dropped_not_shown(self):
        bad = self.reply(quote="a sentence the paper never contains anywhere at all", value=99)
        out = answer.ask(self.kb, self.ix, self.ck, lambda s, u: bad, "pump pressure")
        self.assertNotIn("99", "".join(out["panels_html"]).replace("39", ""))
        self.assertIn("Closest passages", out["panels_html"][0])

    def test_no_match_returns_a_visual(self):
        out = answer.ask(self.kb, self.ix, self.ck, lambda s, u: "{}", "zzzz qqqq")
        self.assertTrue(out["panels_html"])


class Imagine(unittest.TestCase):
    def setUp(self):
        self.lib = Library(two_paper_kb().dirs)

    def reply(self, quote="The pump must deliver 40 liters per minute at 3 bar of pressure", **kw):
        return json.dumps({"title": "Pump", "answer": "A pump.", "panels": [
            {"id": "c", "type": "concept", "title": "Pump hall", "scene": "A pump in a hall", "imagined": ["the hall"],
             "evidence": [{"source": "a.pdf", "page": 2, "quote": quote}], **kw}]})

    def test_concept_keeps_sources_and_marks_what_is_imagined(self):
        out = imagine.imagine(self.lib, lambda s, u: self.reply(), "a quiet pump hall", style="photo")
        self.assertTrue(out["drawable"])
        self.assertIn("not from the papers", out["panels_html"][0])
        self.assertEqual(out["grounding"]["matched"], 1)
        pr = illustrate.build_prompt(out["panels"][0])
        self.assertIn("A pump in a hall", pr)
        self.assertIn("Photorealistic", pr)
        out["panels"][0]["style"] = ""
        self.assertIn(looks.LOOKS["general"]["scene"], illustrate.build_prompt(out["panels"][0]))

    def test_every_look_reaches_flux_and_keeps_labels(self):
        chart = {"type": "bars", "title": "T", "items": [{"label": "Pump", "value": 40}]}
        redraw = {"type": "concept", "redraw": True, "title": "F", "scene": "Boxes Design and Review"}
        for k, v in looks.LOOKS.items():
            pr = illustrate.build_prompt({**chart, "style": k})
            self.assertIn(v["sheet"], pr)
            self.assertIn('"Pump"', pr)
            self.assertIn("Boxes Design and Review", illustrate.build_prompt({**redraw, "style": k}))
            free = illustrate.build_prompt({"type": "concept", "title": "c", "scene": "A pump", "style": k})
            self.assertIn(v["scene"], free)
            self.assertEqual("mechanically plausible" in free, k in looks.HARDWARE)

    def test_parts_are_checked_not_trusted(self):
        parts = [{"name": "Pump", "function": "moves water", "material": "", "size": "40 liters per minute", "connects_to": "Tank", "basis": "assumed"},
                 {"name": "Pump casing", "material": "316 stainless steel", "basis": "paper"},
                 {"name": "Pump shaft", "size": "90 mm", "basis": "paper"}, {"name": "Tank", "basis": "paper"}, {"name": "Pump flange", "basis": "paper"}]
        out = imagine.imagine(self.lib, lambda s, u: self.reply(parts=parts), "a pump")
        self.assertEqual([p["basis"] for p in out["panels"][0]["parts"]], ["paper"] + ["assumed"] * 4)
        self.assertIn("Parts list", out["panels_html"][0])
        self.assertIn("316 stainless steel", illustrate.build_prompt(out["panels"][0]))
        bad = imagine.imagine(self.lib, lambda s, u: self.reply(parts=["pump"]), "pump pressure")
        self.assertEqual(bad["panels"][0]["parts"], [])

    def test_works_without_a_model_and_after_bad_replies(self):
        for llm in (None, lambda s, u: "no", lambda s, u: self.reply(quote="words that are in no paper at all here"), lambda s, u: self.reply(scene="")):
            out = imagine.imagine(self.lib, llm, "pump pressure")
            self.assertIn("pump pressure", out["panels"][0]["scene"])
            self.assertEqual(out["grounding"]["matched"], out["grounding"]["total"])

    def test_only_chosen_papers_are_used(self):
        out = imagine.imagine(self.lib, None, "water pump pressure", sources={"a.pdf"})
        self.assertEqual(out["sources"], ["a.pdf"])
        self.assertFalse(imagine.imagine(self.lib, None, "zzzz qqqq")["drawable"])

    def test_figure_redraw(self):
        lib = Library(make_kb().dirs)
        self.assertEqual(lib.figures("t.pdf")[0]["page"], 4)
        out = imagine.redraw_figure(lib, "t.pdf", 0)
        self.assertNotIn("<details class=\"exact\"", out["panels_html"][0])
        ideas = imagine.imagine(lib, None, "design review detector")
        self.assertIn("Flowchart with boxes", ideas["panels"][0]["scene"])
        self.assertIn("boxes Design and Review", illustrate.build_prompt(out["panels"][0]))
        self.assertEqual(out["grounding"]["matched"], 1)
        for bad in (5, -1, None, True):
            with self.assertRaises(ValueError):
                imagine.redraw_figure(lib, "t.pdf", bad)

    def test_picking_and_switching_databases(self):
        self.assertIsNone(self.lib.pick(None))
        self.assertIsNone(self.lib.pick(sorted(self.lib.known)))
        self.assertEqual(self.lib.pick(["a.pdf"]), {"a.pdf"})
        for bad in ([], ["nope.pdf"], "a.pdf"):
            with self.assertRaises(ValueError):
                self.lib.pick(bad)
        out = tempfile.mkdtemp()
        shelf = Shelf([], out)
        self.assertEqual(shelf.describe()["papers"], [])
        with self.assertRaises(ValueError):
            shelf.open(out)
        shelf.open(self.lib.dirs[0])
        self.assertEqual(Shelf([], out).current.known, self.lib.known)


class Demo(unittest.TestCase):
    def test_demo_routes_by_keywords(self):
        path = demo.default_spec_path()
        self.assertTrue(path)
        llm = demo.make_demo_llm(path)
        out = json.loads(llm("", "QUESTION: What false alarm rates are allowed?\n\nFORMAT\n"))
        self.assertEqual([p["id"] for p in out["panels"]], ["falsealarm"])
        self.assertEqual(out["panels"][0]["evidence"][0]["source"], "1167010.pdf")


class Stress(unittest.TestCase):
    def test_random_graphs_render_without_overlap(self):
        import random
        rnd = random.Random(11)
        for _ in range(300):
            n = rnd.randint(1, 14)
            nodes = [{"id": f"n{i}", "label": " ".join(rnd.choice(["Design", "Review", "Safeguards", "Assessment"]) for _ in range(rnd.randint(1, 6))),
                      "kind": rnd.choice(["process", "decision", "input", "output", "start"]),
                      **({"layer": rnd.randint(0, 5)} if rnd.random() < .2 else {})} for i in range(n)]
            edges = []
            for _ in range(rnd.randint(0, 20) if n > 1 else 0):
                a, b = rnd.sample(range(n), 2)
                e = {"from": f"n{a}", "to": f"n{b}"}
                if rnd.random() < .1:
                    e["style"] = rnd.choice(["dashed", "loop", "link"])
                edges.append(e)
            p = {"nodes": nodes, "edges": edges}
            flow.render(p, "t")
            self.assertEqual(flow.overlaps(p), [])


if __name__ == "__main__":
    unittest.main()
