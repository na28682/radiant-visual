"""Picture checks, CAD models and reactor lattices. The CAD tests are skipped when CadQuery is not installed."""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from radiant_visual import build, cad, core, review
from radiant_visual.callouts import balloons
from radiant_visual.library import Library
from radiant_visual.render import page
from radiant_visual.store import Store

FLOW = {"id": "f", "type": "flow", "title": "Fuel path", "nodes": [{"id": "a", "label": "Extraction"}, {"id": "b", "label": "Storage"}, {"id": "c", "label": "Disposal"}],
        "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c"}]}
CASK = {"id": "cask", "type": "cad", "title": "Cask", "parts": [
    {"name": "Overpack", "material": "Concrete", "features": [{"op": "add", "shape": "tube", "d": 3000, "id": 2000, "h": 5000}, {"op": "add", "shape": "cylinder", "d": 2000, "h": 200}]},
    {"name": "Canister", "material": "Steel", "features": [{"op": "add", "shape": "cylinder", "d": 1700, "h": 4000, "at": [0, 0, 200]}]}],
    "key_dims": [{"name": "Overpack diameter", "as_written": "3 m", "part": "Overpack", "measure": "x"}], "evidence": []}
LATTICE = {"id": "l", "type": "lattice", "title": "Core", "shape": "hex", "pitch": 4.0, "coolant": "water", "enrichment": 19.7,
           "pins": {"F": {"name": "Fuel", "layers": [{"material": "uzrh", "r": 1.8}, {"material": "ss304", "r": 1.9}]}}, "rings": ["F", "FFFFFF"], "vessel": None, "evidence": []}


def reads(**reply):
    return lambda system, user, image, mime: json.dumps({"texts": [], "faults": [], **reply})


class Review(unittest.TestCase):
    def test_clean_diagram(self):
        r = review.review(FLOW, reads(texts=["Fuel path", "Extraction", "Storage", "Disposal"], arrows=[{"from": "Extraction", "to": "Storage"}, {"from": "Storage", "to": "Disposal"}]), b"")
        self.assertTrue(r["clean"])
        self.assertEqual(r["score"], 100)

    def test_misspelled_missing_extra_and_turned(self):
        r = review.review(FLOW, reads(texts=["Fuel path", "Extracton", "Storage", "Banana"], arrows=[{"from": "Storage", "to": "Extracton"}]), b"")
        self.assertEqual(r["wrong"], [{"want": "Extraction", "got": "Extracton"}])
        self.assertEqual((r["missing"], r["extra"]), (["Disposal"], ["Banana"]))
        self.assertEqual((r["arrows_turned"], r["arrows_missing"]), ([["Extraction", "Storage"]], [["Storage", "Disposal"]]))
        self.assertLess(r["score"], 60)
        fix = review.corrections(FLOW, r)
        self.assertIn('"Extraction" is large', fix)
        self.assertNotRegex(fix, r"(?i)\b(?:no|not|without)\b")

    def test_a_changed_number_is_never_a_small_slip(self):
        bars = {"type": "bars", "title": "Rates", "unit": "%", "items": [{"label": "Detector", "value": 0.1}, {"label": "Monitor", "value": 10}]}
        r = review.review(bars, reads(texts=["Rates", "Detector", "0.5%", "Monitor", "10%"], bars=[{"label": "Detector", "length": 60}, {"label": "Monitor", "length": 100}]), b"")
        self.assertEqual(r["missing"], ["0.1%"])
        self.assertEqual(r["bars_wrong"], ["Detector"])

    def test_joined_labels_and_ampersands_count(self):
        r = review.review(FLOW | {"nodes": FLOW["nodes"][:1] + [{"id": "b", "label": "Locks & Keys"}, {"id": "c", "label": "Vault"}]},
                          reads(texts=["Fuel path", "Extraction", "Locks Keys, Vault"]), b"")
        self.assertEqual((r["wrong"], r["missing"], r["extra"]), ([], [], []))

    def test_concept_points_and_stray_lettering(self):
        p = {"type": "concept", "title": "Pump", "scene": "", "imagined": [], "evidence": [], "parts": [{"name": "Impeller"}, {"name": "Casing"}],
             "illustration": {"data_uri": "data:image/png;base64,AA==", "model": "m"}}
        r = review.review(p, reads(texts=["ACME"], parts=[{"no": 1, "seen": True, "x": 500, "y": 400}, {"no": 2, "seen": False}, {"no": 9, "seen": True}]), b"")
        self.assertEqual((r["parts_missing"], r["extra"], list(r["points"])), (["Casing"], ["ACME"], ["1"]))
        p["illustration"]["review"] = r
        html = page.render_panel(p | {"id": "c"}, "c")
        self.assertIn('class="bal"', html)
        self.assertIn("1 of 2 parts visible", html)

    def test_dense_panels_are_held_back(self):
        self.assertFalse(review.too_dense(FLOW))
        self.assertTrue(review.too_dense({"type": "table", "title": "t", "columns": ["a", "b"], "rows": [["1", "2"]] * 10}))

    def test_a_worse_picture_does_not_replace_a_better_one(self):
        st = Store(tempfile.mkdtemp())
        st.save({"id": "0123abcd", "question": "q", "title": "t", "answer": "a", "drawable": True, "panels": [dict(FLOW, evidence=[])]})
        pic = lambda c: {"data_uri": f"data:image/png;base64,{c}", "model": "m"}
        st.set_illustration("0123abcd", 0, pic("AAAA") | {"review": {"score": 90}})
        st.set_illustration("0123abcd", 0, pic("BBBB"), keep=True)
        self.assertEqual(st.set_review("0123abcd", 0, {"score": 50}, keep_old=True)["panels"][0]["illustration"], pic("AAAA") | {"review": {"score": 90}})

    def test_balloons_stay_inside(self):
        import re
        svg = balloons({i: (500 + i, 740) for i in range(1, 13)})
        ys = [float(y) for y in re.findall(r'<circle cx="[\d.]+" cy="([\d.]+)" r="17"', svg)]
        self.assertEqual(len(ys), 12)
        self.assertTrue(all(17 <= y <= 733 for y in ys))


class Lattice(unittest.TestCase):
    def test_valid_and_drawn(self):
        p = copy.deepcopy(LATTICE)
        self.assertEqual(core.validate(p), [])
        pos = core.positions(p)
        self.assertEqual(len(pos), 7)
        self.assertAlmostEqual(min((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 for a in pos for b in pos if a != b) ** 0.5, 4.0)
        self.assertIn("7 pins", core.render(p))
        compile(core.openmc_script(p), "model", "exec")

    def test_pin_counts_are_checked(self):
        tube = lambda name, n: {"name": name, "count": n, "layers": [{"material": "zircaloy", "r": 0.6}]}
        p = {**copy.deepcopy(LATTICE), "shape": "square", "pitch": 1.26, "rows": "standard 17x17", "pins": {"F": tube("Fuel rod", 264), "G": tube("Guide tube", 24), "I": tube("Instrument tube", 1)},
             "key_dims": [{"name": "Guide tubes", "as_written": "Twenty-four"}], "evidence": [{"status": "exact", "quote": "24 guide tubes"}]}
        self.assertEqual(core.validate(p), [])
        self.assertEqual((core.check_dims(p), p["key_dims"][0]["basis"]), ([], "paper"))
        self.assertEqual([c["drawn"] for c in core.counts(p)], [264, 24, 1])
        self.assertEqual(p["rows"], ["".join(r) for r in zip(*p["rows"])])     # the same from every side
        self.assertEqual(p["rows"], p["rows"][::-1])
        self.assertIn("matches the stated counts", page._model({"id": "l", **p}))
        p["rows"][0] = "G" + p["rows"][0][1:]
        self.assertIn("Guide tube: the map has 25, but the stated count is 24", " ".join(core.check_dims(p)))
        self.assertIn("2 to look at", page._model({"id": "l", **p}))

    def test_impossible_lattices_are_refused(self):
        for change, word in (({"pitch": 3.0}, "wider than the pitch"), ({"rings": ["F", "FFFFF"]}, "not 6"), ({"coolant": "beer"}, "coolant"),
                             ({"vessel": {"shape": "circle", "size": 9, "wall": 1, "material": "ss304"}}, "do not fit")):
            self.assertIn(word, " ".join(core.validate(copy.deepcopy(LATTICE) | change)))


class Cad(unittest.TestCase):
    def test_bad_descriptions_are_explained(self):
        p = copy.deepcopy(CASK)
        p["parts"][0]["features"][0]["id"] = 4000
        p["parts"][1]["features"][0].update(shape="__import__('os')")
        errs = " ".join(cad.validate(p))
        self.assertIn("id must be smaller than d", errs)
        self.assertIn("unknown shape", errs)

    def test_units(self):
        for text, mm in (("68 in", 1727.2), ("3.3 m", 3300), ("1,200 mm", 1200), ("190-inch", 4826), ("12 ft", 3657.6), ("5 kg", None), ("10 m^3", None), ("950 ft-lbs", None), ("26 5/8 inches", 676.3)):
            self.assertEqual(cad.to_mm(text) and round(cad.to_mm(text), 1), mm)

    @unittest.skipUnless(cad.installed(), "CadQuery is not installed")
    def test_build_measures_the_solids(self):
        import math
        d, p = tempfile.mkdtemp(), copy.deepcopy(CASK)
        self.assertEqual(cad.validate(p), [])
        p["model"], problems = cad.build(p, d)
        self.assertEqual(problems, [])
        self.assertAlmostEqual(p["model"]["facts"][1]["volume"] / (math.pi * 850 ** 2 * 4000), 1, places=4)
        self.assertEqual(cad.check_dims(p), [])
        self.assertTrue(p["key_dims"][0]["fits"])
        self.assertIn("<svg", cad.sheet(p))
        for f in ("model.step", "model.stl", "model.py", "mesh.json"):
            self.assertTrue(os.path.getsize(os.path.join(d, p["model"]["key"], f)))

    @unittest.skipUnless(cad.installed(), "CadQuery is not installed")
    def test_overlap_and_floating_parts_are_found(self):
        p = copy.deepcopy(CASK)
        p["parts"][1]["features"][0]["d"] = 2100
        p["parts"].append({"name": "Loose", "features": [{"op": "add", "shape": "sphere", "d": 100, "at": [9000, 0, 0]}]})
        cad.validate(p)
        text = " ".join(cad.build(p, tempfile.mkdtemp())[1])
        self.assertIn('"Canister" (x -1050 to 1050', text)
        self.assertRegex(text, '"Loose" .*touches nothing')
        d = tempfile.mkdtemp()
        cut, left = cad.cut_holes(p, cad.build(p, d)[0], d)
        self.assertEqual((cut["clash"], cut["holes"]), ([], [["Overpack", "Canister"]]))


    @unittest.skipUnless(cad.installed(), "CadQuery is not installed")
    def test_patterns_are_centred_and_nozzles_point_outwards(self):
        p = {"title": "t", "parts": [
            {"name": "Bolts", "features": [{"op": "add", "shape": "cylinder", "d": 10, "h": 50, "at": [100, 0, 5], "pattern": {"kind": "circle", "n": 4, "d": 200}}]},
            {"name": "Grid", "features": [{"op": "add", "shape": "box", "x": 10, "y": 10, "z": 5, "at": [-15, -15, 0], "pattern": {"kind": "grid", "nx": 4, "ny": 4, "dx": 10.5, "dy": 10.5}}]},
            {"name": "Nozzles", "features": [{"op": "add", "shape": "cylinder", "d": 10, "h": 50, "axis": "x", "at": [0, 0, 80], "pattern": {"kind": "circle", "n": 4, "d": 200}}]}]}
        self.assertEqual(cad.validate(p), [])
        facts = cad.build(p, tempfile.mkdtemp())[0]["facts"]
        self.assertEqual([(f["min"][0], f["max"][0], f["min"][1], f["max"][1]) for f in facts], [(-105, 105, -105, 105), (-20.75, 20.75, -20.75, 20.75), (-150, 150, -150, 150)])


class Build(unittest.TestCase):
    def setUp(self):
        self.db = tempfile.mkdtemp()
        with open(os.path.join(self.db, "01_chunks_kb.jsonl"), "w") as f:
            f.write(json.dumps({"source": "a.pdf", "page": 2, "content": "The core uses a pitch of 4.0 cm between fuel elements in the reactor pool."}) + "\n")

    def test_faults_go_back_for_repair_and_numbers_are_traced(self):
        ev = [{"source": "a.pdf", "page": 2, "quote": "The core uses a pitch of 4.0 cm between fuel elements"}]
        good = copy.deepcopy(LATTICE) | {"evidence": ev, "key_dims": [{"name": "Pitch", "as_written": "4.0 cm"}, {"name": "Radius", "as_written": "1.9 cm"}]}
        replies, asked = [good | {"rings": ["F", "FF"]}, good], []

        def fake(system, user):
            asked.append(user)
            return json.dumps({"title": "Core", "answer": "A core.", "panels": [replies[len(asked) - 1]]})
        out = build.make(Library([self.db]), fake, "fuel elements core pitch", tempfile.mkdtemp())
        self.assertEqual(len(asked), 2)
        self.assertIn("ring 1 has 2 letters, not 6", asked[1])
        self.assertEqual([d["basis"] for d in out["panels"][0]["key_dims"]], ["paper", "assumed"])
        self.assertIn("openmc_model.py", out["panels_html"][0])

    def test_no_model_is_an_error_not_a_guess(self):
        with self.assertRaises(ValueError):
            build.make(Library([self.db]), lambda s, u: "sorry", "fuel elements core pitch", tempfile.mkdtemp())
        with self.assertRaises(ValueError):
            build.make(Library([self.db]), None, "fuel", tempfile.mkdtemp())


if __name__ == "__main__":
    unittest.main()
