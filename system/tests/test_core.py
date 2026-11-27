#!/usr/bin/env python3
"""Invariants of the screening app. Standard library only.

    python3 system/tests/test_core.py

What is pinned here is what the system promises the person:
  * agents cannot write a verdict or a call (schema + guard);
  * discover cuts only on enabled hard filters or mechanical reasons;
  * evaluate never cuts — filters are shown;
  * the page carries exactly the JSON it was rendered from;
  * the look-back has no hit rate.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import quote as urllib_quote
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)

import core  # noqa: E402
import schema  # noqa: E402
import narrate  # noqa: E402

THESIS = {
    "name": "t",
    "hard_filters": [
        {"id": "stage", "kind": "stage", "enabled": True, "allowed": ["Seed", "Series A"], "flag": ["Series B"]},
        {"id": "pre-cn", "kind": "precondition", "region": "China", "enabled": True},
        {"id": "pre-id", "kind": "precondition", "region": "Indonesia", "enabled": None},
        {"id": "pre-vn", "kind": "precondition", "region": "Vietnam", "enabled": False},
    ],
    "hunt": ["B1"],
    "criteria": [
        {"id": "B1", "coordinate": "B1", "label": "Tech", "evidence_for": "patents", "evidence_against": "OSS parity"},
        {"id": "C2", "coordinate": "C2", "label": "Data", "evidence_for": "loop", "evidence_against": "silos"},
    ],
    "_provenance": {"reviewed": ["hard_filters", "hunt", "criteria"]},
}
COMPANY = {"slug": "acme", "name": "Acme", "found_via": {"layer": "L4", "detail": "x"},
           "traction": [{"claim": "pilot", "kind": "pilot", "grade": "self-reported", "source": "u"}]}


def item(ref, grade="independent", **kw):
    d = {"ref": ref, "claim": "claim " + ref, "grade": grade, "source": "https://example.com/" + ref}
    d.update(kw)
    return d


def run_script(name, *args):
    env = dict(os.environ, DEALGATE_ROOT=core.PROJECT_ROOT)
    p = subprocess.run([sys.executable, os.path.join(SCRIPTS, name)] + list(args),
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        core.set_root(self.tmp)
        os.environ["DEALGATE_KEYS_FILE"] = os.path.join(self.tmp, "keys.json")
        os.makedirs(os.path.join(self.tmp, "theses"))
        core.write_json(os.path.join(self.tmp, "theses", "t.json"), THESIS)
        core.write_json(os.path.join(self.tmp, "config.json"), {"default_thesis": "t"})

    def tearDown(self):
        shutil.rmtree(self.tmp)
        core.set_root(ROOT)


class TestNoVerdicts(unittest.TestCase):
    def test_verdict_keys_refused_anywhere(self):
        for key in ("score", "rank", "fit", "verdict", "recommendation"):
            doc = {"companies": [dict(COMPANY, meta={key: 1})]}
            self.assertTrue(schema.errors(schema.validate_companies(doc)), key)

    def test_decider_in_evidence_refused(self):
        ev = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1")], "decider": "fit"}]}
        errs = schema.errors(schema.validate_evidence(ev, THESIS, {"companies": [COMPANY]}))
        self.assertTrue(any("decider" in e for e in errs))

    def test_item_needs_grade_source_and_own_ref(self):
        comps = {"companies": [COMPANY]}
        bad = [item("B1-1", grade="strong"), dict(item("B1-2"), source=""), item("C2-1"), item("B1-1")]
        for it in bad:
            ev = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1"), it] if it["ref"] == "B1-1" else [it]}]}
            self.assertTrue(schema.errors(schema.validate_evidence(ev, THESIS, comps)), it)

    def test_clean_evidence_passes_and_empty_cells_only_warn(self):
        ev = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1")],
                         "against": [item("B1-2", "self-reported")], "decider": None}],
              "filters": [{"company": "acme", "filter_id": "stage", "status": "unknown"}]}
        probs = schema.validate_evidence(ev, THESIS, {"companies": [COMPANY]})
        self.assertEqual(schema.errors(probs), [])
        self.assertTrue(any(l == "WARN" and "absent" in m for l, m in probs))

    def test_traction_kind_required(self):
        doc = {"companies": [dict(COMPANY, traction=[{"claim": "x", "grade": "independent", "source": "u"}])]}
        self.assertTrue(any("MOU" in e for e in schema.errors(schema.validate_companies(doc))))

    def test_conflict_must_say_what_each_measures(self):
        ev = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1")],
                         "conflicts": [{"a": "B1-1", "b": "B1-2", "what_each_measures": ""}]}]}
        self.assertTrue(schema.errors(schema.validate_evidence(ev, THESIS, {"companies": [COMPANY]})))


class TestPersonasAndDecisions(unittest.TestCase):
    EV = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1")], "against": [item("B1-2")]}]}

    def test_lens_must_cite_evidence_in_the_cell(self):
        ok = {"cells": [{"company": "acme", "criterion": "B1", "persona": "gurley", "lean": "unsure",
                         "why": "w", "refs": ["B1-2"]}]}
        self.assertEqual(schema.errors(schema.validate_personas(ok, self.EV)), [])
        for bad in ({"refs": ["B1-9"]}, {"lean": "strong-buy"}, {"persona": "buffett"}, {"why": ""},
                    {"criterion": "C2"}):
            doc = {"cells": [dict(ok["cells"][0], **bad)]}
            self.assertTrue(schema.errors(schema.validate_personas(doc, self.EV)), bad)

    def test_lenses_never_enter_evidence(self):
        ev = {"cells": [dict(self.EV["cells"][0], lenses=[{"persona": "gurley", "fit": "no"}])]}
        self.assertTrue(schema.errors(schema.validate_evidence(ev, THESIS, {"companies": [COMPANY]})))

    def test_decider_next_step_values(self):
        self.assertEqual(schema.errors(schema.validate_decider(
            {"cells": {}, "companies": {"acme": {"next": "dig"}}, "history": []})), [])
        self.assertTrue(schema.errors(schema.validate_decider(
            {"cells": {}, "companies": {"acme": {"next": "invest-now"}}})))

    def test_decider_malformed_values_are_refused_not_crashed(self):
        for dec in ({"cells": {"acme::B1": "fit"}}, {"cells": {}, "companies": ["acme"]}):
            self.assertTrue(schema.errors(schema.validate_decider(dec)), dec)


class TestDiscoverCuts(unittest.TestCase):
    def cut(self, fid):
        return schema.errors(schema.validate_coverage(
            {"seen": 3, "cuts": [{"name": "X", "filter_id": fid, "reason": "r"}]}, THESIS))

    def test_enabled_filter_and_mechanical_reasons_may_cut(self):
        for fid in ("stage", "pre-cn", "out-of-scope", "duplicate", "defunct"):
            self.assertEqual(self.cut(fid), [], fid)

    def test_judgement_undecided_and_off_filters_may_not_cut(self):
        for fid in ("weak-edge", "pre-id", "pre-vn", None):
            self.assertTrue(self.cut(fid), fid)


class TestThesis(Sandbox):
    def test_unwritten_sides_warn_not_error(self):
        th = dict(THESIS, criteria=[{"id": "B1", "coordinate": "B1", "label": "Tech"}])
        probs = schema.validate_thesis(th)
        self.assertEqual(schema.errors(probs), [])
        self.assertTrue(any("unwritten" in m for _, m in probs))

    def test_new_writes_blank_sides_and_marks_nothing_reviewed(self):
        rc, out = run_script("thesis.py", "new", "fresh", "--coords", "B1", "C2", "--base", "t")
        self.assertEqual(rc, 0, out)
        th = core.read_json(os.path.join(self.tmp, "theses", "fresh.json"))
        self.assertEqual(th["_provenance"]["reviewed"], [])
        self.assertTrue(all(c["evidence_for"] == "" and c["evidence_against"] == "" for c in th["criteria"]))
        self.assertTrue(all(c.get("killer_candidate") for c in th["criteria"]))

    def test_stage_presets_are_templates_not_theses(self):
        import thesis as T
        presets = T.load_presets()
        self.assertEqual([p["id"] for p in presets],
                         ["pre-seed", "seed", "series-a", "series-b", "series-c-plus"])
        base = core.read_json(os.path.join(self.tmp, "theses", "t.json"))
        for p in presets:
            self.assertTrue(p["title"]["ko"] and p["summary"]["ko"], p["id"])
            th = T.from_preset("x-" + p["id"], p, base)
            self.assertEqual(schema.errors(schema.validate_thesis(th)), [], p["id"])
            self.assertEqual(th["_provenance"]["reviewed"], [])
            self.assertEqual(th["hunt"], [])
            self.assertTrue(all(c["evidence_for"] == "" and c["evidence_against"] == ""
                                and c["look_for"] and c["killer_candidate"]
                                and c["where"] in ("public", "founder", "both") for c in th["criteria"]), p["id"])
            stage = [f for f in th["hard_filters"] if f["kind"] == "stage"]
            self.assertEqual(len(stage), 1)
            self.assertIsNone(stage[0]["enabled"], "a preset never switches a filter on")
            self.assertEqual(stage[0]["allowed"], p["stage"]["allowed"])
            kept = {f["id"]: f["enabled"] for f in th["hard_filters"] if f["kind"] != "stage"}
            self.assertEqual(kept, {"pre-cn": True, "pre-id": None, "pre-vn": False})

    def test_simple_screen_thesis_from_rounds(self):
        import thesis as T
        base = core.read_json(os.path.join(self.tmp, "theses", "t.json"))
        th = T.from_rounds("r", ["seed", "series-a"], base, "ko")
        self.assertEqual(schema.errors(schema.validate_thesis(th)), [])
        ids = [c["id"] for c in th["criteria"]]
        self.assertIn("D1", ids)
        self.assertIn("PMF", ids)
        self.assertNotIn("UE", ids, "only the checkpoints usual for the chosen rounds start ticked")
        self.assertTrue(all(c["evidence_for"] and c["evidence_against"] for c in th["criteria"]))
        self.assertFalse(th.get("stages"), "checkpoints are not tied to a round")
        self.assertEqual(th["_provenance"]["reviewed"], [], "defaults are not the person's until confirmed")
        sf = th["hard_filters"][0]
        self.assertEqual((sf["kind"], sf["enabled"]), ("stage", None))
        self.assertIn("Series A", sf["allowed"])
        self.assertEqual([f["id"] for f in th["hard_filters"][1:]], ["pre-cn", "pre-id", "pre-vn"])
        th["regions"] = {"CN": True, "KR": False, "JP": None}
        self.assertEqual(T.regions_in(th), ["China (confirmed USD structures only)"])
        th["regions"]["KR"] = "yes"
        self.assertTrue(schema.errors(schema.validate_thesis(th)))
        with self.assertRaises(ValueError):
            T.from_rounds("r", [], None)
        cat = T.load_catalog()
        self.assertEqual(len({c["id"] for c in cat["checkpoints"]}), len(cat["checkpoints"]))
        self.assertTrue(all(c["good"]["ko"] and c["worry"]["en"] for c in cat["checkpoints"]))
        menu = set(__import__("sourcing").load_menu()["geographies"])
        self.assertTrue(all(r["menu"] in menu for r in cat["regions"]), "regions come from the sourcing menu")

    def test_presets_in_korean(self):
        import thesis as T
        P = {p["id"]: p for p in T.load_presets()}
        th = T.from_presets("k", [P["seed"]], None, "ko")
        self.assertEqual(th["criteria"][0]["label"], "창업자-시장 적합")
        self.assertTrue(all(c["killer_candidate"] for c in th["criteria"]))
        self.assertEqual(schema.errors(schema.validate_thesis(th)), [])
        self.assertEqual(T.from_presets("e", [P["seed"]], None)["criteria"][0]["label"], "Founder-market fit")

    def test_new_from_preset_cli(self):
        rc, out = run_script("thesis.py", "new", "early", "--preset", "seed", "--base", "t")
        self.assertEqual(rc, 0, out)
        th = core.read_json(os.path.join(self.tmp, "theses", "early.json"))
        self.assertEqual(th["_provenance"]["presets"], ["seed"])
        self.assertIn("D3", [c["id"] for c in th["criteria"]])
        rc, out = run_script("thesis.py", "new", "nope", "--preset", "series-z")
        self.assertNotEqual(rc, 0)

    def test_one_thesis_many_stages(self):
        import thesis as T
        P = {p["id"]: p for p in T.load_presets()}
        th = T.from_presets("multi", [P["seed"], P["series-a"]], None)
        self.assertEqual([b["id"] for b in th["stages"]], ["seed", "series-a"])
        edge = [c for c in th["criteria"] if c["id"] == "EDGE"]
        self.assertEqual(len(edge), 1, "a criterion shared by two stages is one column")
        self.assertEqual(edge[0]["stages"], ["seed", "series-a"])
        self.assertEqual(set(edge[0]["look_for"]), {"seed", "series-a"})
        self.assertEqual(schema.errors(schema.validate_thesis(th)), [])
        # which stage a company is evaluated at
        self.assertEqual(T.stage_of(th, {"raising": "Series A"})[0], "series-a")
        self.assertEqual(T.stage_of(th, {"stage": "Seed"})[:3], ("series-a", "Series A", "next"))
        self.assertEqual(T.stage_of(th, {"stage": {"last_completed": "Pre-seed"}})[0], "seed")
        self.assertEqual(T.stage_of(th, {"stage": {"last_completed": "Seed", "raising": "Seed extension"}})[2], "outside")
        self.assertEqual(T.stage_of(th, {})[2], "unknown")
        a = T.applicable(th, [{"slug": "x", "raising": "Seed"}, {"slug": "y"}])
        self.assertNotIn("PMF", a["x"]["criteria"])
        self.assertIn("D3", a["x"]["criteria"])
        self.assertEqual(len(a["y"]["criteria"]), len(th["criteria"]), "unknown round: everything applies")
        # a round in two bundles, or a criterion naming a missing stage, is refused
        bad = json.loads(json.dumps(th)); bad["stages"][1]["rounds"].append("Seed")
        self.assertTrue(schema.errors(schema.validate_thesis(bad)))
        bad = json.loads(json.dumps(th)); bad["criteria"][0]["stages"] = ["series-q"]
        self.assertTrue(schema.errors(schema.validate_thesis(bad)))
        bad = json.loads(json.dumps(th)); bad["criteria"][0]["where"] = "somewhere"
        self.assertTrue(schema.errors(schema.validate_thesis(bad)))

    def test_add_stage_unmarks_review_and_refuses_a_hand_written_stage_filter(self):
        import thesis as T
        P = {p["id"]: p for p in T.load_presets()}
        with self.assertRaises(ValueError):
            T.add_preset(json.loads(json.dumps(THESIS)), P["seed"])
        th = T.from_presets("m", [P["seed"]], None)
        th["_provenance"]["reviewed"] = ["hard_filters", "hunt", "criteria"]
        T.add_preset(th, P["series-b"])
        self.assertEqual(th["_provenance"]["reviewed"], ["hunt"])
        self.assertIn("UE", [c["id"] for c in th["criteria"]])
        self.assertIn("Series B", th["hard_filters"][0]["allowed"])
        with self.assertRaises(ValueError):
            T.add_preset(th, P["seed"])

    def test_evidence_for_another_stage_only_warns_and_is_not_missing(self):
        import thesis as T
        P = {p["id"]: p for p in T.load_presets()}
        th = T.from_presets("m", [P["seed"], P["series-a"]], None)
        comps = {"companies": [{"slug": "acme", "name": "Acme", "raising": "Seed"}]}
        ev = {"cells": [{"company": "acme", "criterion": "PMF", "for": [item("PMF-1")], "decider": None}]}
        probs = schema.validate_evidence(ev, th, comps)
        self.assertEqual(schema.errors(probs), [])
        self.assertTrue(any("not part of the seed stage" in m for _, m in probs))
        missing = [m for _, m in probs if "absent" in m][0]
        self.assertNotIn("acme×UE", missing)
        self.assertNotIn("PMF", missing.split(":", 1)[1].replace("acme×PMF", ""))

    def test_gap_ask_is_text_and_neutral(self):
        ev = {"cells": [{"company": "acme", "criterion": "B1", "decider": None,
                         "gaps": [{"what": "margin", "why": "not published", "ask": "We recommend sharing margins?"}]}]}
        probs = schema.validate_evidence(ev, THESIS, {"companies": [COMPANY]})
        self.assertTrue(any("conclusion" in m for l, m in probs if l == "WARN"))
        ev["cells"][0]["gaps"][0]["ask"] = 3
        self.assertTrue(schema.errors(schema.validate_evidence(ev, THESIS, {"companies": [COMPANY]})))

    def test_memo_holds_only_the_persons_own_text_fields(self):
        ok = {"cells": {}, "companies": {"a": {"next": "dig", "memo": {"risks": "- x", "entry": "via angel"}}}}
        self.assertFalse(schema.errors(schema.validate_decider(ok)))
        for bad in ({"score": "4"}, {"risks": ["x"]}, "text"):
            dec = {"cells": {}, "companies": {"a": {"next": "dig", "memo": bad}}}
            self.assertTrue(schema.errors(schema.validate_decider(dec)), bad)

    def test_suggestions_come_only_from_the_persons_own_notes(self):
        import evaluate
        import thesis as T
        rid = evaluate.create_run([COMPANY], "t")
        d = core.run_dir("evaluate", rid)
        core.write_json(os.path.join(d, "decider.json"), {"cells": {
            "acme::B1": {"call": "no-fit", "note": "Open-source model matches it"},
            "acme::C2": {"call": "unsure", "note": "not sure"},
            "acme::ZZ": {"call": "fit", "note": "unknown criterion"}}})
        sug = T.suggestions_from_calls("t")
        self.assertEqual([(x["criterion"], x["side"]) for x in sug], [("B1", "evidence_against")])
        self.assertEqual(sug[0]["text"], "Open-source model matches it")
        th = core.read_json(os.path.join(self.tmp, "theses", "t.json"))
        self.assertEqual(th["criteria"][0]["evidence_against"], "OSS parity", "nothing is written to the thesis")

    def test_coordinate_check_flags_b_without_c(self):
        core.write_json(os.path.join(self.tmp, "theses", "bonly.json"),
                        dict(THESIS, name="bonly", criteria=[THESIS["criteria"][0]]))
        rc, out = run_script("thesis.py", "show", "bonly")
        self.assertIn("no moat (C)", out)


class TestStagesInRuns(Sandbox):
    def test_typed_round_decides_the_stage_and_reaches_the_page(self):
        import evaluate
        import render
        import thesis as T
        P = {p["id"]: p for p in T.load_presets()}
        T.save(T.from_presets("ms", [P["seed"], P["series-a"]], None))
        comps = evaluate.companies_from_names(["Acme | Series A", "Beta", "Acme"])
        self.assertEqual([(c["slug"], c.get("raising")) for c in comps], [("acme", "Series A"), ("beta", None)])
        rid = evaluate.create_run(comps, "ms")
        data = render.matrix_data(core.run_dir("evaluate", rid))
        self.assertEqual(data["applicable"]["acme"]["stage"], "series-a")
        self.assertNotIn("D3", data["applicable"]["acme"]["criteria"])
        self.assertEqual(data["applicable"]["beta"]["how"], "unknown")

    def test_skeptic_lens_is_a_lens_like_the_others(self):
        ev = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1")], "against": [], "decider": None}]}
        doc = {"cells": [{"company": "acme", "criterion": "B1", "persona": "skeptic", "lean": "unsure",
                          "why": "Only one item. This falls if a second source confirms it.", "refs": ["B1-1"]}]}
        self.assertEqual(schema.errors(schema.validate_personas(doc, ev)), [])
        doc["cells"][0]["refs"] = ["B1-9"]
        self.assertTrue(schema.errors(schema.validate_personas(doc, ev)))

    def test_followup_round_points_at_the_next_stage(self):
        import evaluate
        import thesis as T
        P = {p["id"]: p for p in T.load_presets()}
        T.save(T.from_presets("ms", [P["seed"], P["series-a"]], None))
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme | Seed"]), "ms")
        core.write_json(os.path.join(core.run_dir("evaluate", rid), "decider.json"),
                        {"cells": {}, "companies": {"acme": {"next": "hold"}}})
        rc, out = run_script("followup.py", "record", "acme", "--run", rid, "--outcome", "raised",
                             "--what", "Raised a seed", "--date", "2027-01", "--source", "u", "--round", "Seed")
        self.assertEqual(rc, 0, out)
        self.assertIn("series-a criteria", out)
        self.assertIn('--company "Acme | Series A" --thesis ms', out)


class TestLanes(Sandbox):
    def test_depth_picks_lanes_and_hunt_is_off_by_default(self):
        import discover
        rid, path = discover.create_run("t", ["Robotics"], ["Singapore"], depth="quick")
        run = core.load_run(path)
        self.assertEqual(run["lanes"], ["money", "tech", "demand"])
        self.assertEqual(run["hunt"], [], "the thesis's hunt does not narrow a sweep unless asked")
        rid, path = discover.create_run("t", [], ["Vietnam"], depth="wide", problem="paper records")
        run = core.load_run(path)
        self.assertEqual(len(run["lanes"]), 6)
        self.assertEqual(run["scope"]["problem"], "paper records")

    def test_lane_briefs_carry_places_not_expectations(self):
        import discover
        import sourcing
        _, path = discover.create_run("t", ["AI"], ["Vietnam"], depth="wide")
        run = core.load_run(path)
        data = sourcing.load_sources()
        vn = [r for r in data["regions"] if r["id"] == "VN"][0]
        money = sourcing.lane_brief(run, "money", data)
        self.assertNotIn(vn["role"], money, "a normal lane never sees the region's character")
        self.assertIn("Antler Vietnam", money)
        off = sourcing.lane_brief(run, "offframe", data)
        self.assertIn(vn["role"], off, "the offframe lane is shown the frame so it can leave it")
        every = [s for r in data["regions"] for v in r["sources"].values() for s in v] + data["always_on"]["sources"]
        self.assertTrue(all(s.get("lane") in schema.LANES + ("known",) for s in every))

    def test_merge_joins_lanes_and_counts_single_lane_finds(self):
        import discover
        _, path = discover.create_run("t", ["AI"], ["Singapore"], depth="quick")
        os.makedirs(os.path.join(path, "work"), exist_ok=True)
        rec = lambda slug, **kw: dict({"slug": slug, "name": slug.title(), "found_via": {"layer": "L4", "detail": "x"}}, **kw)
        core.write_json(discover.lane_file(path, "money"), {"companies": [rec("acme"), rec("beta", team="")],
                                                            "channels": [{"name": "Startup SG", "layer": "L4", "status": "swept"}],
                                                            "seen": 10, "cuts": []})
        core.write_json(discover.lane_file(path, "tech"), {"companies": [rec("beta", team="ex-A*STAR"), rec("gamma")],
                                                           "seen": 5})
        run = core.load_run(path)
        _, probs = discover._validate(path, run)
        self.assertTrue(any("not merged" in m for l, m in probs if l == "ERROR"))
        comps, status = discover.merge(path)
        self.assertEqual([c["slug"] for c in comps], ["acme", "beta", "gamma"])
        beta = comps[1]
        self.assertEqual(beta["lanes"], ["money", "tech"])
        self.assertEqual(beta["team"], "ex-A*STAR", "an empty field is filled by a later lane")
        st = {x["lane"]: x for x in status}
        self.assertEqual((st["money"]["found"], st["money"]["only"]), (2, 1))
        self.assertEqual(st["demand"]["status"], "missing")
        cov = core.read_json(os.path.join(path, "coverage.json"))
        self.assertEqual(cov["seen"], 15)
        self.assertEqual(cov["channels"][0]["lane"], "money")
        _, probs = discover._validate(path, run)
        self.assertEqual(schema.errors(probs), [])
        bad = {"companies": [dict(rec("x"), lanes=["vibes"])]}
        self.assertTrue(schema.errors(schema.validate_companies(bad)))


class TestTranslate(Sandbox):
    def test_translation_is_a_dictionary_beside_the_record(self):
        import discover
        import render
        import translate
        rid, path = discover.create_run("t", ["AI"], ["Singapore"])
        self.assertEqual(len(core.load_run(path)["lanes"]), 6, "wide (all six lanes) is the default")
        self.assertEqual(core.load_run(path)["language"], core.lang("artifacts"))
        core.write_json(os.path.join(path, "companies.json"), {"companies": [
            {"slug": "acme", "name": "Acme", "one_line": "Builds robot arms", "links": ["https://acme.example"],
             "traction": [{"claim": "Two pilots", "kind": "pilot", "grade": "self-reported", "source": "https://x.example"}]}]})
        todo = translate.missing(path, "ko")
        self.assertIn("Builds robot arms", todo)
        self.assertIn("Two pilots", todo)
        self.assertNotIn("Acme", todo, "names are not translated")
        self.assertNotIn("https://acme.example", todo)
        with redirect_stdout(io.StringIO()):
            translate.main(["todo", rid, "--lang", "ko"])
        tp = translate.path(path, "ko", todo=True)
        d = core.read_json(tp)
        d["strings"]["Builds robot arms"] = "로봇 팔을 만든다"
        core.write_json(tp, d)
        with redirect_stdout(io.StringIO()):
            translate.main(["merge", rid, "--lang", "ko"])
        self.assertEqual(translate.load(path)["ko"], {"Builds robot arms": "로봇 팔을 만든다"})
        self.assertEqual(core.read_json(os.path.join(path, "companies.json"))["companies"][0]["one_line"],
                         "Builds robot arms", "the record itself is never rewritten")
        self.assertEqual(render.landscape_data(path)["i18n"]["ko"]["Builds robot arms"], "로봇 팔을 만든다")


class TestNames(Sandbox):
    def test_run_titles_are_date_plus_subject_and_never_clash(self):
        import evaluate
        import names
        a = evaluate.create_run([COMPANY], "t")
        b = evaluate.create_run([COMPANY], "t")
        ta = core.load_run(core.run_dir("evaluate", a))["title"]
        tb = core.load_run(core.run_dir("evaluate", b))["title"]
        self.assertTrue(ta.startswith(core.today().replace("-", "")[2:]), ta)
        self.assertIn(COMPANY["name"], ta)
        self.assertEqual(tb, ta + " (2)")
        pb = core.run_dir("evaluate", b)
        self.assertEqual(names.rename(pb, "  My   pick "), "My pick")
        names.assign(pb)
        self.assertEqual(core.load_run(pb)["title"], "My pick", "a name the person gave is kept")
        self.assertEqual(names.rename(pb, ""), ta + " (2)")


class TestAfterContact(Sandbox):
    def test_materials_run_keeps_files_inside_input_and_writes_inventory(self):
        import evaluate
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme | Seed"]), "t", basis="materials")
        d = core.run_dir("evaluate", rid)
        self.assertEqual(core.load_run(d)["basis"], "materials")
        got = evaluate.attach(d, [("../../evil deck.pdf", b"%PDF-1.4 x"), ("deck.pdf", b"%PDF-1.4 y"),
                                  (".hidden", b"z")], "They said 3 paid pilots.")
        self.assertEqual(sorted(os.listdir(os.path.join(d, "input"))),
                         sorted(got + ["INVENTORY.md"]))
        self.assertTrue(all("/" not in f and not f.startswith(".") for f in got))
        self.assertIn("meeting-notes.md", got)
        with open(os.path.join(d, "input", "meeting-notes.md"), encoding="utf-8") as f:
            self.assertIn("Self-reported", f.read())
        with self.assertRaises(ValueError):
            evaluate.attach(d, [("big.bin", b"0" * (evaluate.MAX_MATERIAL_BYTES + 1))])
        with self.assertRaises(SystemExit):
            evaluate.create_run(evaluate.companies_from_names(["A"]), "t", basis="deck")


class TestClaimCheck(unittest.TestCase):
    """The claim check is worked out in code from links an agent writes; the state itself is never
    written by an agent, and a link must join an independent item to a self-reported claim."""
    COMPS = {"companies": [COMPANY]}

    def ev(self, cells, **kw):
        return dict({"cells": cells, "filters": []}, **kw)

    def errs(self, ev):
        return schema.errors(schema.validate_evidence(ev, THESIS, self.COMPS))

    def test_confirms_must_join_independent_to_self_reported(self):
        cell = {"company": "acme", "criterion": "B1", "decider": None,
                "for": [item("B1-1", "self-reported"), item("B1-2", confirms=["B1-1"])], "against": []}
        self.assertEqual(self.errs(self.ev([cell])), [])
        bad = json.loads(json.dumps(cell))
        bad["for"][1]["grade"] = "self-reported"
        self.assertTrue(any("only an independent item" in e for e in self.errs(self.ev([bad]))))
        bad = json.loads(json.dumps(cell))
        bad["for"][1]["confirms"] = ["B1-9"]
        self.assertTrue(any("not an item" in e for e in self.errs(self.ev([bad]))))
        bad = json.loads(json.dumps(cell))
        bad["for"][0]["grade"] = "independent"
        self.assertTrue(any("not a self-reported claim" in e for e in self.errs(self.ev([bad]))))

    def test_states_come_from_links_conflicts_and_the_verifier(self):
        import checks
        cells = [{"company": "acme", "criterion": "B1", "decider": None,
                  "for": [item("B1-1", "self-reported"), item("B1-2", confirms=["B1-1"]),
                          item("B1-3", "self-reported"), item("B1-5", "self-reported")],
                  "against": [item("B1-4")],
                  "conflicts": [{"a": "B1-3", "b": "B1-4", "what_each_measures": "x"}]},
                 {"company": "acme", "criterion": "C2", "decider": None,
                  "for": [item("C2-1", "self-reported"),
                          item("C2-2", confirms=["C2-1"], verifier={"status": "blocker", "note": "n"})]}]
        st = {c["ref"]: c["state"] for c in checks.claim_checks({"cells": cells})}
        self.assertEqual(st, {"B1-1": "confirmed", "B1-3": "conflict", "B1-5": "open",
                              "C2-1": "open"}, "a blocked confirmation confirms nothing")
        self.assertTrue(all(s in checks.CLAIM_STATES for s in st.values()))

    def test_thin_cells(self):
        import checks
        ev = {"cells": [
            {"company": "acme", "criterion": "B1", "for": [item("B1-1", "self-reported", source="input:deck.pdf p.2")]},
            {"company": "acme", "criterion": "C2", "for": [item("C2-1"), item("C2-2")], "gaps": []}]}
        for c in ev["cells"][1]["for"]:
            c["source"] = "https://one.example/" + c["ref"]
        ev["cells"].append({"company": "acme", "criterion": "D1", "for": [], "gaps": [{"what": "nothing found"}]})
        got = {(c["criterion"]): c["reasons"] for c in checks.thin_cells(ev, {"acme": ["B1", "C2", "D1", "X9"]})}
        self.assertEqual(got["B1"], ["company_only", "one_source"])
        self.assertEqual(got["C2"], ["one_source"])
        self.assertEqual(got["X9"], ["empty"])
        self.assertEqual(got["D1"], ["empty"], "a cell holding only a gap gets the second pass too")

    def test_a_conflict_with_an_unknown_side_sets_no_state(self):
        import checks
        cells = [{"company": "acme", "criterion": "B1", "for": [item("B1-1", "self-reported")], "against": [],
                  "conflicts": [{"a": "B1-1", "b": None, "what_each_measures": "x"}]}]
        self.assertEqual(checks.claim_checks({"cells": cells})[0]["state"], "open")
        w = schema.validate_evidence({"cells": cells}, THESIS, self.COMPS)
        self.assertTrue(any(lvl == "WARN" and "conflicts[0].b" in m for lvl, m in w))

    def test_diligence_areas_take_no_lean_and_no_call(self):
        ev = {"cells": [{"company": "acme", "criterion": "CAP", "for": [item("CAP-1")], "against": []}]}
        per = {"cells": [{"company": "acme", "criterion": "CAP", "persona": "persona-skeptic", "lean": "no-fit",
                          "why": "w", "refs": ["CAP-1"]}]}
        self.assertTrue(any("no lean" in e for e in schema.errors(schema.validate_personas(per, ev))))
        dec = {"cells": {"acme::CAP": {"call": "fit"}}}
        self.assertTrue(any("no call" in e for e in schema.errors(schema.validate_decider(dec))))

    def test_answered_gap_points_at_the_company_material(self):
        cell = {"company": "acme", "criterion": "B1", "decider": None,
                "for": [item("B1-1", "self-reported", source="input:notes.md")], "against": [],
                "gaps": [{"what": "paid pilots", "ask": "How many are paid?", "answered_by": "B1-1"}]}
        self.assertEqual(self.errs(self.ev([cell])), [])
        cell["for"][0]["source"] = "https://example.com/x"
        self.assertTrue(any("answered_by" in e for e in self.errs(self.ev([cell]))))

    def test_upside_is_the_company_words_with_conditions_on_its_evidence(self):
        cell = {"company": "acme", "criterion": "B1", "decider": None, "for": [item("B1-1")], "against": []}
        up = {"company": "acme", "claim": "the OS for clinics", "source": "input:deck.pdf p.9",
              "grade": "self-reported", "conditions": [{"what": "clinics pay", "refs": ["B1-1"]}]}
        self.assertEqual(self.errs(self.ev([cell], upside=[up])), [])
        for bad, msg in ((dict(up, source=""), "no source"), (dict(up, conditions=[]), "would have to hold"),
                         (dict(up, conditions=[{"what": "x", "refs": ["B1-7"]}]), "not an item"),
                         (dict(up, grade="independent"), "self-reported"), (dict(up, score=3), "verdict")):
            self.assertTrue(any(msg in e for e in self.errs(self.ev([cell], upside=[bad]))), msg)

    def test_diligence_areas_hold_evidence_and_their_ids_are_reserved(self):
        cell = {"company": "acme", "criterion": "CAP", "decider": None, "for": [item("CAP-1", "self-reported")],
                "against": [], "gaps": [{"what": "latest cap table", "ask": "Can you share it?"}]}
        self.assertEqual(self.errs(self.ev([cell])), [])
        th = json.loads(json.dumps(THESIS))
        th["criteria"].append({"id": "REG", "label": "Rules", "evidence_for": "a", "evidence_against": "b"})
        self.assertTrue(any("reserved" in e for e in schema.errors(schema.validate_thesis(th))))


class TestMaterialUpdate(Sandbox):
    def test_new_material_marks_changed_cells_and_earlier_calls(self):
        import checks
        import evaluate
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme | Seed"]), "t",
                                  deal={"round": "Seed", "valuation": "$8M pre"})
        d = core.run_dir("evaluate", rid)
        self.assertEqual(core.load_run(d)["deal"], {"round": "Seed", "valuation": "$8M pre", "by": "the person"})
        core.write_json(os.path.join(d, "evidence.json"), {"cells": [
            {"company": "acme", "criterion": "B1", "for": [item("B1-1")], "against": [], "decider": None},
            {"company": "acme", "criterion": "C2", "for": [item("C2-1")], "against": [], "decider": None}]})
        with self.assertRaises(ValueError):
            evaluate.add_material(d, [], "")
        got = evaluate.add_material(d, [("deck-v2.pdf", b"%PDF-1.4")], "second meeting")
        self.assertEqual(sorted(got), ["deck-v2.pdf", "meeting-notes.md"])
        got = evaluate.add_material(d, [], "third meeting")
        self.assertEqual(got, ["meeting-notes-2.md"], "earlier notes are never overwritten")
        run = core.load_run(d)
        self.assertEqual(run["basis"], "materials")
        ev = core.read_json(os.path.join(d, "evidence.json"))
        ev["cells"][0]["for"].append(item("B1-2", "self-reported", source="input:meeting-notes-2.md"))
        dec = {"cells": {"acme::B1": {"call": "fit", "at": "2000-01-01T00:00:00Z"},
                         "acme::C2": {"call": "unsure", "at": "2000-01-01T00:00:00Z"}}}
        up = checks.updates(run, ev, dec)
        self.assertEqual(up["cells"], {"acme::B1": ["B1-2"]})
        self.assertEqual(up["after_call"], ["acme::B1"], "only the call whose cell got new evidence")
        self.assertEqual(dec["cells"]["acme::B1"]["call"], "fit", "the call itself is untouched")
        # the update is stamped when its evidence lands; a call made while the job ran still counts
        # as before it, and a later recheck is not counted as the material's
        core.write_json(os.path.join(d, "evidence.json"), ev)
        evaluate.cmd_close(type("A", (), {"run": rid}))
        run = core.load_run(d)
        stamped = [u for u in run["updates"] if u.get("merged_at")]
        self.assertTrue(stamped and all(u["refs_after"]["acme"] for u in stamped))
        mid = run["updates"][-1]["at"]
        dec = {"cells": {"acme::B1": {"call": "fit", "at": mid}}}
        self.assertEqual(checks.updates(run, ev, dec)["after_call"], ["acme::B1"])
        ev["cells"][1]["for"].append(item("C2-2"))
        self.assertNotIn("acme::C2", checks.updates(run, ev, dec)["cells"])
        # merging never removes what was on record
        ev["cells"][1]["for"] = []
        core.write_json(os.path.join(d, "evidence.json"), ev)
        _, probs = evaluate.validate(d)
        self.assertTrue(any("are gone now" in e for e in schema.errors(probs)))

    def test_material_is_checked_whole_before_anything_is_written(self):
        import evaluate
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme"]), "t")
        d = core.run_dir("evaluate", rid)
        big = b"x" * (evaluate.MAX_MATERIAL_BYTES // 2 + 1)
        with self.assertRaises(ValueError):
            evaluate.attach(d, [("a.pdf", big), ("b.pdf", big)])
        self.assertFalse(os.listdir(os.path.join(d, "input")) if os.path.isdir(os.path.join(d, "input")) else [])
        self.assertEqual(evaluate.safe_filename("INVENTORY.md"), "INVENTORY-upload.md")

    def test_diligence_areas_only_on_an_after_contact_run(self):
        import evaluate
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme"]), "t")
        d = core.run_dir("evaluate", rid)
        core.write_json(os.path.join(d, "evidence.json"), {"cells": [
            {"company": "acme", "criterion": "REG", "for": [item("REG-1")], "against": [], "decider": None}]})
        _, probs = evaluate.validate(d)
        self.assertTrue(any("after-contact" in e for e in schema.errors(probs)))


class TestRunsEndToEnd(Sandbox):
    def test_discover_then_evaluate_and_view_equals_json(self):
        rc, out = run_script("discover.py", "new", "--industry", "Robotics", "--geo", "Singapore")
        self.assertEqual(rc, 0, out)
        rid = [l.split("=", 1)[1] for l in out.splitlines() if l.startswith("run_id=")][0]
        self.assertTrue(rid.endswith("-d1"))
        d = core.run_dir("discover", rid)
        core.write_json(os.path.join(d, "companies.json"), {"companies": [COMPANY]})
        core.write_json(os.path.join(d, "coverage.json"),
                        {"seen": 5, "channels": [], "cuts": [{"name": "Y", "filter_id": "weak-edge", "reason": "meh"}]})
        rc, out = run_script("discover.py", "close", rid)
        self.assertNotEqual(rc, 0, "a judgement cut must be refused")
        self.assertFalse(os.path.exists(os.path.join(d, "landscape.html")))
        core.write_json(os.path.join(d, "coverage.json"),
                        {"seen": 5, "channels": [], "cuts": [{"name": "Y", "filter_id": "stage", "reason": "Series C"}]})
        rc, out = run_script("discover.py", "close", rid)
        self.assertEqual(rc, 0, out)

        rc, out = run_script("discover.py", "send", rid, "acme")
        self.assertEqual(rc, 0, out)
        eid = [r for r in core.list_runs("evaluate")][0]
        self.assertTrue(eid.endswith("-e1"))
        e = core.run_dir("evaluate", eid)
        ev = {"cells": [{"company": "acme", "criterion": "B1", "for": [item("B1-1")],
                         "against": [item("B1-2", "unverified", verifier={"status": "blocker", "note": "n"})],
                         "decider": None}],
              "filters": [{"company": "acme", "filter_id": "pre-cn", "status": "not-met"}]}
        core.write_json(os.path.join(e, "evidence.json"), ev)
        rc, out = run_script("evaluate.py", "close", eid)
        self.assertEqual(rc, 0, out)

        import render
        with open(os.path.join(e, "matrix.html"), encoding="utf-8") as f:
            data = render.extract(f.read())
        self.assertEqual(data["evidence"], ev, "the page must carry exactly the JSON")
        self.assertEqual([c["slug"] for c in data["companies"]], ["acme"],
                         "evaluate shows a not-met filter; it never drops the company")
        self.assertFalse(os.path.exists(os.path.join(e, "decisions.html")), "folded into the report")
        with open(os.path.join(e, "report.html"), encoding="utf-8") as f:
            ddata = render.extract(f.read())
        self.assertEqual(ddata["evidence"], ev, "the report carries the same JSON")
        self.assertEqual(ddata["kind"], "report")
        with open(os.path.join(e, "report.html"), encoding="utf-8") as f:
            rtext = f.read()
        rdata = render.extract(rtext)
        self.assertEqual(rdata["kind"], "report")
        self.assertEqual(rdata["evidence"], ev, "the report carries the same JSON, nothing added")
        self.assertNotIn("personas.json", rtext)

        # a forged call in evidence.json is refused at check AND at render
        ev["cells"][0]["decider"] = "fit"
        core.write_json(os.path.join(e, "evidence.json"), ev)
        rc, _ = run_script("evaluate.py", "close", eid)
        self.assertNotEqual(rc, 0)
        rc, _ = run_script("render.py", "matrix", e)
        self.assertNotEqual(rc, 0)

    def test_decide_import_checks_run_and_values(self):
        rc, out = run_script("evaluate.py", "new", "--company", "Acme")
        eid = core.list_runs("evaluate")[0]
        exp = os.path.join(self.tmp, "exp.json")
        core.write_json(exp, {"run": "other-run", "cells": {}})
        rc, _ = run_script("evaluate.py", "decide", eid, "--import", exp)
        self.assertNotEqual(rc, 0)
        core.write_json(exp, {"run": eid, "cells": {"acme::B1": {"call": "great"}}})
        rc, _ = run_script("evaluate.py", "decide", eid, "--import", exp)
        self.assertNotEqual(rc, 0)
        core.write_json(exp, {"run": eid, "cells": {"acme::B1": {"call": "unsure", "note": "n"}},
                              "companies": {"acme": {"next": "hold", "note": "", "thesis": "my own line"}},
                              "history": [{"key": "acme::B1", "from": "", "to": "unsure", "at": "t"}]})
        rc, out = run_script("evaluate.py", "decide", eid, "--import", exp)
        self.assertEqual(rc, 0, out)
        dec = core.read_json(os.path.join(core.run_dir("evaluate", eid), "decider.json"))
        self.assertEqual(dec["companies"]["acme"]["next"], "hold")
        self.assertEqual(dec["companies"]["acme"]["thesis"], "my own line")
        self.assertEqual(len(dec["history"]), 1)
        import render
        with open(os.path.join(core.run_dir("evaluate", eid), "report.html"), encoding="utf-8") as f:
            self.assertEqual(render.extract(f.read())["decider"]["companies"]["acme"]["thesis"], "my own line")
        core.write_json(exp, {"run": eid, "cells": {}, "companies": {"acme": {"next": "", "thesis": ["x"]}}})
        rc, _ = run_script("evaluate.py", "decide", eid, "--import", exp)
        self.assertNotEqual(rc, 0, "the thesis line is the person's own text, a string")


class TestGuardHook(unittest.TestCase):
    def ask(self, tool_input):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "guard_hook.py")],
                           input=json.dumps({"tool_input": tool_input}), capture_output=True, text=True)
        if not p.stdout.strip():
            return "no-decision"  # left to the normal permission rules
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_protected_paths(self):
        r = os.path.join(ROOT, "runs", "evaluate", "2026-01-01-e1")
        self.assertEqual(self.ask({"file_path": os.path.join(r, "decider.json")}), "deny")
        self.assertEqual(self.ask({"file_path": os.path.join(r, "run.json")}), "deny")
        self.assertEqual(self.ask({"file_path": os.path.join(r, "matrix.html")}), "deny")
        self.assertEqual(self.ask({"file_path": os.path.join(ROOT, "followups", "records.json")}), "deny")
        self.assertEqual(self.ask({"file_path": os.path.join(r, "evidence.json"),
                                   "content": '{"cells":[{"decider": "fit"}]}'}), "deny")
        self.assertEqual(self.ask({"file_path": os.path.join(r, "evidence.json"),
                                   "content": '{"cells":[{"decider": null}]}'}), "allow")
        self.assertEqual(self.ask({"file_path": os.path.join(ROOT, "theses", "t.json")}), "allow")

    def test_bash(self):
        self.assertEqual(self.ask({"command": "curl -X POST http://127.0.0.1:8765/api/decider/x"}), "deny")
        self.assertEqual(self.ask({"command": "echo {} > runs/evaluate/x/decider.json"}), "deny")
        self.assertEqual(self.ask({"command": "cat runs/evaluate/x/decider.json"}), "no-decision",
                         "the guard never approves a shell command; the allowlist decides")
        self.assertEqual(self.ask({"command": "python3 system/scripts/evaluate.py decide x --import d.json"}), "ask")
        self.assertEqual(self.ask({"command": "python3 system/scripts/thesis.py review t --all"}), "ask")
        self.assertEqual(self.ask({"command": "rm -rf theses"}), "no-decision")

    def test_input_holds_only_what_the_person_added(self):
        r = os.path.join(ROOT, "runs", "evaluate", "2026-01-01-e1")
        self.assertEqual(self.ask({"file_path": os.path.join(r, "input", "meeting-notes-3.md")}), "deny")
        self.assertEqual(self.ask({"command": "echo x > runs/evaluate/2026-01-01-e1/input/notes.md"}), "deny")
        self.assertEqual(self.ask({"command": "pdftotext runs/evaluate/2026-01-01-e1/input/deck.pdf -"}),
                         "no-decision", "reading the material is fine")
        self.assertEqual(self.ask({"command": "python3 system/scripts/evaluate.py add x deck.pdf"}), "ask")


class TestRuns(Sandbox):
    def test_run_ids_are_unique_and_checked(self):
        a, _ = core.new_run("evaluate")
        b, _ = core.new_run("evaluate")
        self.assertNotEqual(a, b)
        for bad in ("../theses", "..", "2026-11-05-x1", "x"):
            with self.assertRaises(SystemExit):
                core.find_run(bad)

    def test_concurrent_writes_of_one_file_stay_whole(self):
        import threading
        path = os.path.join(self.tmp, "runs", "x.json")
        errs = []

        def w(i):
            try:
                for _ in range(30):
                    core.write_json(path, {"i": i, "pad": "x" * 2000})
            except Exception as e:  # a shared temp file used to collide here
                errs.append(e)
        ts = [threading.Thread(target=w, args=(i,)) for i in range(6)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(errs, [])
        self.assertIn(core.read_json(path)["i"], range(6))
        self.assertEqual([f for f in os.listdir(os.path.dirname(path)) if f.endswith(".tmp")], [])

    def test_discover_commands_refuse_an_evaluate_run(self):
        import evaluate
        rid = evaluate.create_run([COMPANY], "t")
        code, out = run_script("discover.py", "merge", rid)
        self.assertNotEqual(code, 0, out)
        comps = core.read_json(os.path.join(core.run_dir("evaluate", rid), "companies.json"))
        self.assertEqual([c["slug"] for c in comps["companies"]], ["acme"])

    def test_thesis_names_are_checked(self):
        import thesis
        with self.assertRaises(SystemExit):
            thesis.path_for("../config")


class TestLocalApp(Sandbox):
    """The local app writes only through the same validators, and only with its token."""

    def setUp(self):
        super().setUp()
        import threading
        from http.server import ThreadingHTTPServer
        sys.path.insert(0, os.path.join(os.path.dirname(SCRIPTS), "app"))
        import server
        self.server = server
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        super().tearDown()

    def call(self, method, path, body=None, token=True, host="127.0.0.1"):
        import urllib.request
        import urllib.error
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), method=method,
                                     data=json.dumps(body).encode() if body is not None else None)
        req.add_header("Content-Type", "application/json")
        req.add_header("Host", host)
        if token:
            req.add_header("X-Dealgate-Token", self.server.TOKEN)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, {"raw": raw.decode()}

    def test_state_and_token_and_host(self):
        code, st = self.call("GET", "/api/state")
        self.assertEqual(code, 200)
        self.assertEqual(st["theses"][0]["name"], "t")
        code, _ = self.call("PUT", "/api/thesis/t", {"thesis": THESIS}, token=False)
        self.assertEqual(code, 403)
        code, _ = self.call("GET", "/api/state", host="evil.example")
        self.assertEqual(code, 403)

    def test_non_object_body_is_a_bad_request(self):
        code, out = self.call("POST", "/api/settings", ["ui", "ko"])
        self.assertEqual(code, 400, out)

    def test_thesis_save_validates_and_keeps_provenance(self):
        bad = dict(THESIS, criteria=[{"id": "B1", "coordinate": "B1", "label": ""}])
        code, out = self.call("PUT", "/api/thesis/t", {"thesis": bad})
        self.assertEqual(code, 400)
        th = dict(THESIS, _provenance={"reviewed": []})  # the page cannot clear review marks
        code, out = self.call("PUT", "/api/thesis/t", {"thesis": th})
        self.assertEqual(code, 200, out)
        self.assertEqual(out["thesis"]["_provenance"]["reviewed"], THESIS["_provenance"]["reviewed"])

    def test_evaluate_starts_by_confirming_the_company(self):
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/jobs", {"kind": "evaluate", "identify": True, "thesis": "t",
                                                    "companies": ["Acme | Seed"], "hint": "robot arms, Singapore"})
        self.assertEqual(code, 200, out)
        rid = out["run"]
        rpath = core.run_dir("evaluate", rid)
        self.assertEqual(core.load_run(rpath)["identify"]["status"], "searching")
        self.assertIn("Acme", out["command"])
        code, out = self.call("POST", "/api/jobs", {"kind": "evaluate", "run": rid})
        self.assertEqual(code, 400, "no evaluation before the person confirms the company")
        core.write_json(self.server.candidates_path(rid), {"candidates": [
            {"name": "Acme Robotics Pte Ltd", "website": "https://acme.example", "country": "Singapore",
             "one_line": "Robot arms", "sources": ["https://acme.example/about"]},
            {"name": "Acme Foods", "website": "https://foods.example"}]})
        code, st = self.call("GET", "/api/state")
        run = [r for r in st["runs"]["evaluate"] if r["id"] == rid][0]
        self.assertEqual(len(run["identify"]["candidates"]), 2)
        code, out = self.call("POST", "/api/runs/%s/identity" % rid, {"pick": 0})
        self.assertEqual(code, 200, out)
        co = core.read_json(os.path.join(rpath, "companies.json"))["companies"][0]
        self.assertEqual(co["name"], "Acme Robotics Pte Ltd")
        self.assertEqual(co["identity"]["website"], "https://acme.example")
        self.assertEqual(co["raising"], "Seed", "the round the person gave is kept")
        self.assertEqual(core.load_run(rpath)["identify"]["status"], "confirmed")
        self.assertEqual(schema.validate_companies({"companies": [co]}), [])

    def test_thesis_rename_follows_into_runs(self):
        import evaluate
        rid = evaluate.create_run([COMPANY], "t")
        code, out = self.call("POST", "/api/thesis/t/rename", {"to": "내-논지"})
        self.assertEqual(code, 200, out)
        self.assertEqual(out["thesis"]["name"], "내-논지")
        self.assertEqual(core.load_run(core.run_dir("evaluate", rid))["thesis"], "내-논지")
        self.assertEqual(core.load_config()["default_thesis"], "내-논지")
        code, _ = self.call("POST", "/api/thesis/%s/rename" % urllib_quote("내-논지"), {"to": "has space"})
        self.assertEqual(code, 400)

    def test_decider_saved_through_validator(self):
        import evaluate
        rid = evaluate.create_run([COMPANY], "t")
        code, _ = self.call("POST", "/api/decider/" + rid, {"cells": {"acme::B1": {"call": "great"}}})
        self.assertEqual(code, 400)
        code, out = self.call("POST", "/api/decider/" + rid,
                              {"cells": {"acme::B1": {"call": "fit", "note": "n"}},
                               "companies": {"acme": {"next": "dig"}}, "history": []})
        self.assertEqual(code, 200, out)
        dec = core.read_json(os.path.join(core.run_dir("evaluate", rid), "decider.json"))
        self.assertEqual(dec["via"], "local app")
        self.assertTrue(os.path.exists(os.path.join(core.run_dir("evaluate", rid), "report.html")))

    def test_settings_languages(self):
        code, _ = self.call("POST", "/api/settings", {"ui": "fr"})
        self.assertEqual(code, 400)
        code, out = self.call("POST", "/api/settings", {"ui": "ko", "artifacts": "ko", "name": "Jun"})
        self.assertEqual(code, 200, out)
        self.assertEqual(core.lang("ui"), "ko")
        self.assertEqual(core.lang("artifacts"), "ko")
        self.assertEqual(core.decider(), "Jun")
        import evaluate
        import render
        rid = evaluate.create_run([COMPANY], "t")
        html_text = render.build(core.run_dir("evaluate", rid), "matrix")
        self.assertEqual(render.extract(html_text)["ui_lang"], "ko")
        self.assertIn('lang="ko"', html_text)

    def test_new_thesis_from_preset(self):
        code, st = self.call("GET", "/api/state")
        self.assertEqual(len(st["presets"]), 5)
        code, out = self.call("POST", "/api/thesis-new", {"name": "late", "base": "t", "preset": "series-c-plus"})
        self.assertEqual(code, 200, out)
        self.assertEqual([c["id"] for c in out["thesis"]["criteria"]], ["DUR", "PROF", "MOAT", "VAL", "EXIT"])
        self.assertEqual(out["thesis"]["_provenance"]["reviewed"], [])
        code, _ = self.call("POST", "/api/thesis-new", {"name": "late2", "preset": "nope"})
        self.assertEqual(code, 400)

    def test_multi_stage_thesis_and_add_stage_in_the_app(self):
        code, out = self.call("POST", "/api/thesis-new", {"name": "ms", "presets": ["seed", "series-a"]})
        self.assertEqual(code, 200, out)
        self.assertEqual([b["id"] for b in out["thesis"]["stages"]], ["seed", "series-a"])
        self.assertIn("suggestions", out)
        code, out = self.call("POST", "/api/thesis/ms/add-preset", {"preset": "series-b"})
        self.assertEqual(code, 200, out)
        self.assertIn("UE", [c["id"] for c in out["thesis"]["criteria"]])
        code, out = self.call("POST", "/api/thesis/t/add-preset", {"preset": "seed"})
        self.assertEqual(code, 400, "a hand-written stage filter is not mixed with a preset one")
        code, out = self.call("POST", "/api/thesis-new", {"name": "ko1", "presets": ["seed"], "lang": "ko",
                                                          "make_default": True})
        self.assertEqual(out["thesis"]["criteria"][0]["label"], "창업자-시장 적합")
        self.assertEqual(core.load_config()["default_thesis"], "ko1")
        code, out = self.call("POST", "/api/thesis-new", {"name": "rr", "rounds": ["seed"], "lang": "ko"})
        self.assertEqual(code, 200, out)
        self.assertIn("D1", [c["id"] for c in out["thesis"]["criteria"]])
        code, st = self.call("GET", "/api/state")
        self.assertEqual(len(st["catalog"]["regions"]), 13)
        code, out = self.call("POST", "/api/thesis-new", {"name": "blank", "base": "ms"})
        self.assertEqual(code, 200, out)
        self.assertFalse([f for f in out["thesis"]["hard_filters"] if f.get("from_presets")],
                         "a blank thesis does not inherit a stage filter built for other stages")

    def test_finish_makes_the_page_for_a_run_the_agent_left_open(self):
        import evaluate
        rid = evaluate.create_run([COMPANY], "t")
        d = core.run_dir("evaluate", rid)
        core.write_json(os.path.join(d, "evidence.json"), {"cells": [], "filters": []})
        os.makedirs(os.path.join(d, "work"), exist_ok=True)
        core.write_json(os.path.join(d, "work", "persona-notes.json"), {})  # not a lens file
        code, out = self.call("POST", "/api/runs/%s/finish" % rid, {})
        self.assertEqual(code, 200, out)
        self.assertEqual(core.load_run(d)["status"], "closed")
        for page in ("matrix.html", "report.html"):
            self.assertTrue(os.path.exists(os.path.join(d, page)), page)
        core.write_json(os.path.join(d, "evidence.json"), {"cells": [{"company": "acme", "criterion": "B1",
                                                                     "decider": "fit"}]})
        code, out = self.call("POST", "/api/runs/%s/finish" % rid, {})
        self.assertEqual(code, 422, "finishing runs the same validators; a forged call is refused")

    def test_api_keys_are_stored_privately_and_never_shown(self):
        secret = "s3cr3t-KEY-123"
        code, out = self.call("POST", "/api/settings", {"keys": {"OpenDART": secret, "NOT_A_SOURCE": "x"}})
        self.assertEqual(code, 200, out)
        kp = self.server.keys_path()
        self.assertEqual(core.read_json(kp), {"OpenDART": secret}, "only key names some source asks for")
        if os.name == "posix":
            self.assertEqual(os.stat(kp).st_mode & 0o777, 0o600, "keys.json is readable by its owner only")
        code, st = self.call("GET", "/api/state")
        self.assertNotIn(secret, json.dumps(st))
        self.assertTrue([k for k in st["api_keys"] if k["name"] == "OpenDART"][0]["set"])
        for path in ("/static/keys.json", "/static/../../keys.json", "/keys.json"):
            code, out = self.call("GET", path)
            self.assertEqual(code, 404, path)
        code, out = self.call("POST", "/api/settings", {"keys": {"OpenDART": "a b\r\nX-Evil: 1"}})
        self.assertEqual(code, 400, "a key is one printable token")
        self.assertNotIn("X-Evil", json.dumps(out), "the value is never echoed back")
        self.assertEqual(core.read_json(kp), {"OpenDART": secret})
        env = self.server.child_env()
        self.assertEqual(env.get("DEALGATE_KEY_OPENDART"), secret, "an agent run gets it for apifetch.py")
        self.assertNotIn("DEALGATE_KEY_OPENDART", self.server.child_env(keys=False),
                         "the validate-and-render scripts never see it")
        code, out = self.call("POST", "/api/settings", {"keys": {"OpenDART": ""}})
        self.assertEqual(core.read_json(kp), {}, "an empty value removes the key")

    def test_headless_allowlist_carries_the_scripts_but_not_the_persons_acts(self):
        tools = self.server.allowed_tools()
        self.assertIn("Bash(python3 system/scripts/evaluate.py close:*)", tools)
        self.assertFalse([x for x in tools if "decide" in x or "review" in x or "followup.py record" in x])

    def test_running_job_reports_step_and_time_left(self):
        import time as _t
        import evaluate
        rid = evaluate.create_run([COMPANY], "t")
        d = core.run_dir("evaluate", rid)
        J = self.server.JOBS
        saved = dict(J)
        J.clear()  # jobs from other tests share run ids across sandboxes
        J["j1"] = {"id": "j1", "kind": "evaluate", "run": rid, "status": "running", "started": _t.time() - 120}
        try:
            p = self.server.job_progress(J["j1"])
            self.assertEqual((p["step"], p["detail"]), ("screening", {"done": 0, "of": 1}))
            self.assertEqual(p["eta_basis"], "default")
            self.assertGreater(p["remaining"], 0)
            os.makedirs(os.path.join(d, "work"), exist_ok=True)
            core.write_json(os.path.join(d, "work", "acme.json"), {})
            self.assertEqual(self.server.job_progress(J["j1"])["step"], "verifying")
            core.write_json(os.path.join(d, "evidence.json"), {"cells": [{"company": "acme"}]})
            self.assertEqual(self.server.job_progress(J["j1"])["step"], "closing")
            J["j0"] = {"id": "j0", "kind": "evaluate", "run": rid, "status": "done",
                       "started": _t.time() - 1000, "ended": _t.time() - 400}
            p = self.server.job_progress(J["j1"])
            self.assertEqual(p["eta_basis"], "history")
            code, st = self.call("GET", "/api/state")
            job = [r for r in st["runs"]["evaluate"] if r["id"] == rid][0]["job"]
            self.assertIn("remaining", job)
        finally:
            J.clear()
            J.update(saved)

    def test_discover_job_with_depth_and_problem(self):
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/jobs", {"kind": "discover", "thesis": "t", "industry": [],
                                                    "geography": ["Indonesia"], "problem": "paper hospital records",
                                                    "depth": "wide"})
        self.assertEqual(code, 200, out)
        self.assertIn("discover.py merge", out["command"])
        self.assertIn("paper hospital records", out["command"])
        code, out = self.call("POST", "/api/jobs", {"kind": "discover", "thesis": "t", "industry": [], "geography": ["Indonesia"]})
        self.assertEqual(code, 400, "an industry or a problem is needed")
        code, m = self.call("GET", "/api/sources")
        self.assertEqual(code, 200)
        self.assertIn("quick", m["lanes"])
        self.assertTrue(any(r["id"] == "SG" for r in m["regions"]))

    def test_after_contact_job_from_the_app(self):
        import base64
        self.server.claude_path = lambda: None
        body = {"kind": "evaluate", "basis": "materials", "thesis": "t", "companies": ["Acme | Seed"],
                "files": [{"name": "deck.pdf", "data": base64.b64encode(b"%PDF-1.4").decode()}],
                "notes": "3 pilots"}
        code, out = self.call("POST", "/api/jobs", body)
        self.assertEqual(code, 200, out)
        d = core.run_dir("evaluate", out["run"])
        self.assertEqual(core.load_run(d)["basis"], "materials")
        self.assertTrue(os.path.exists(os.path.join(d, "input", "deck.pdf")))
        self.assertIn("after a first contact", out["command"])
        code, out = self.call("POST", "/api/jobs", dict(body, companies=["A", "B"]))
        self.assertEqual(code, 400, "one company per after-contact run")
        code, out = self.call("POST", "/api/jobs", dict(body, files=[], notes=""))
        self.assertEqual(code, 400, "material is required")

    def test_market_is_confirmed_with_the_company_and_material_starts_an_update(self):
        import base64
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/jobs", {"kind": "evaluate", "identify": True, "thesis": "t",
                                                    "companies": ["Acme | Seed"], "valuation": "$8M pre"})
        rid = out["run"]
        rpath = core.run_dir("evaluate", rid)
        self.assertIn("market", out["command"])
        self.assertEqual(core.load_run(rpath)["deal"]["valuation"], "$8M pre")
        core.write_json(self.server.candidates_path(rid), {"done": True, "candidates": [
            {"name": "Acme", "market": "robot arms for food factories"}]})
        code, out = self.call("POST", "/api/runs/%s/material" % rid, {"files": [1], "notes": ""})
        self.assertEqual(code, 400, "a malformed body is a bad request, not a crash")
        code, out = self.call("POST", "/api/runs/%s/identity" % rid, {"pick": 0, "market": " robot arms for  bakeries "})
        self.assertEqual(code, 200, out)
        co = core.read_json(os.path.join(rpath, "companies.json"))["companies"][0]
        self.assertEqual(co["market"]["definition"], "robot arms for bakeries")
        self.assertEqual(co["market"]["proposed"], "robot arms for food factories")
        code, out = self.call("POST", "/api/runs/%s/material" % rid, {"files": [], "notes": ""})
        self.assertEqual(code, 400, out)
        code, out = self.call("POST", "/api/runs/%s/material" % rid, {
            "files": [{"name": "deck.pdf", "data": base64.b64encode(b"%PDF-1.4").decode()}], "notes": "call 2"})
        self.assertEqual(code, 200, out)
        self.assertIn("/evaluate update", out["command"])
        self.assertEqual(len(core.load_run(rpath)["updates"]), 1)

    def test_a_cleared_market_is_not_recorded_as_confirmed(self):
        self.server.claude_path = lambda: None
        for sent in ({"pick": 0, "market": ""}, {"pick": 0}):
            code, out = self.call("POST", "/api/jobs", {"kind": "evaluate", "identify": True, "thesis": "t",
                                                        "companies": ["Acme"]})
            rid = out["run"]
            core.write_json(self.server.candidates_path(rid), {"done": True, "candidates": [
                {"name": "Acme", "market": "the agent's proposal"}]})
            code, out = self.call("POST", "/api/runs/%s/identity" % rid, sent)
            self.assertEqual(code, 200, out)
            co = core.read_json(os.path.join(core.run_dir("evaluate", rid), "companies.json"))["companies"][0]
            self.assertNotIn("market", co, sent)

    def test_one_job_start_per_run_at_a_time(self):
        rid = "2026-01-01-e1"
        self.assertTrue(self.server.claim_run(rid))
        self.assertFalse(self.server.claim_run(rid), "a second start waits for the first")
        self.server.release_run(rid)
        self.assertTrue(self.server.claim_run(rid))
        self.server.release_run(rid)

    def test_chat_is_read_only_and_web_is_a_switch(self):
        import time
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/chat", {"question": "hi"})
        self.assertEqual(code, 503, "without Claude Code the chat says so")
        fake = os.path.join(self.tmp, "fake-claude")
        with open(fake, "w") as f:
            f.write("#!%s\nimport json,sys\na=sys.argv\nprint(json.dumps({'type':'result','result':' '.join(a)}))\n"
                    % sys.executable)
        os.chmod(fake, 0o755)
        self.server.claude_path = lambda: fake
        for web in (True, False):
            code, out = self.call("POST", "/api/chat", {"question": "which is better?", "web": web})
            self.assertEqual(code, 200, out)
            for _ in range(50):
                code, st = self.call("GET", "/api/chat/" + out["id"])
                if st["status"] != "running":
                    break
                time.sleep(0.1)
            self.assertEqual(st["status"], "done", st)
            allowed = st["answer"].split("--allowedTools")[1].split("--disallowedTools")[0]
            denied = st["answer"].split("--disallowedTools")[1]
            self.assertEqual("WebSearch" in allowed, web)
            for tool in ("Write", "Edit", "Bash"):
                self.assertNotIn(tool, allowed)
                self.assertIn(tool, denied)
            self.assertIn("give no verdict", st["answer"])
        code, out = self.call("POST", "/api/chat", {"question": "x", "run": "../etc"})
        self.assertEqual(code, 400)
        code, out = self.call("POST", "/api/chat", {"question": ""})
        self.assertEqual(code, 400)

    def test_draft_words_the_persons_own_calls_and_saves_nothing(self):
        import time
        import evaluate
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme"]), "t")
        rpath = core.run_dir("evaluate", rid)
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/draft/" + rid, {"company": "nope"})
        self.assertEqual(code, 400, "only a company in the run")
        code, out = self.call("POST", "/api/draft/" + rid, {"company": "acme"})
        self.assertEqual(code, 503, out)
        fake = os.path.join(self.tmp, "fake-claude")
        with open(fake, "w") as f:
            f.write("#!%s\nimport json,sys\na=sys.argv\nprint(json.dumps({'type':'result','result':' '.join(a)}))\n"
                    % sys.executable)
        os.chmod(fake, 0o755)
        self.server.claude_path = lambda: fake
        code, out = self.call("POST", "/api/draft/" + rid, {"company": "acme"})
        self.assertEqual(code, 200, out)
        for _ in range(50):
            code, st = self.call("GET", "/api/chat/" + out["id"])
            if st["status"] != "running":
                break
            time.sleep(0.1)
        self.assertEqual(st["status"], "done", st)
        allowed = st["answer"].split("--allowedTools")[1].split("--disallowedTools")[0]
        self.assertNotIn("WebSearch", allowed, "a draft uses the cell's evidence only")
        self.assertNotIn("Write", allowed)
        self.assertIn("Never change, question, soften or add a call", st["answer"])
        self.assertIn("No recommendation, score, rank or next step", st["answer"])
        self.assertIn("Do not rank them", st["answer"])
        self.assertFalse(os.path.exists(os.path.join(rpath, "decider.json")), "drafting saves nothing")
        code, _ = self.call("POST", "/api/draft/..", {"company": "acme"})
        self.assertEqual(code, 400)

    def test_prose_is_written_checked_rewritten_and_reviewed(self):
        import time
        import evaluate
        rid = evaluate.create_run(evaluate.companies_from_names(["Acme"]), "t")
        rpath = core.run_dir("evaluate", rid)
        it = lambda ref, claim: {"ref": ref, "claim": claim, "grade": "independent", "source": "https://x"}
        ev = core.read_json(os.path.join(rpath, "evidence.json"))
        ev["cells"] = [
            {"company": "acme", "criterion": "B1", "for": [it("B1-1", "Billing time fell from 40 to 12 minutes.")],
             "against": [], "gaps": [], "conflicts": [], "decider": None},
            {"company": "acme", "criterion": "C2", "for": [], "against": [it("C2-1", "A rival ships the same feature.")],
             "gaps": [], "conflicts": [], "decider": None}]
        core.write_json(os.path.join(rpath, "evidence.json"), ev)
        dec = {"cells": {"acme::B1": {"call": "fit", "drivers": ["B1-1"]}, "acme::C2": {"call": "no-fit"}},
               "companies": {"acme": {"next": "dig", "stars": ["B1"]}}}
        code, out = self.call("POST", "/api/decider/" + rid, dec)
        self.assertEqual(code, 200, out)
        S = lambda text, cell, refs: {"text": text, "cell": cell, "refs": refs}
        good_sol = [S("Billing time fell from 40 to 12 minutes.", "B1", ["B1-1"])]
        replies = [
            {"blocks": {"sec:solution": good_sol, "sum:merits": good_sol,
                        "sec:comp": [S("Competition is a strong point.", "C2", ["C2-1"])]}},       # positive on a no-fit
            {"blocks": {"sec:comp": [S("A rival ships the same feature.", "C2", ["C2-1"])]}},
            {"flags": [{"block": "sec:solution", "i": 0, "why": "test"}, {"block": "nope", "i": 9}]}]
        rdir = os.path.join(self.tmp, "replies")
        os.makedirs(rdir)
        for n, r in enumerate(replies):
            core.write_json(os.path.join(rdir, "%d.json" % n), r)
        fake = os.path.join(self.tmp, "fake-claude")
        with open(fake, "w") as f:
            f.write("#!%s\nimport json,os,sys\nd=%r\nn=len([x for x in os.listdir(d) if x.startswith('seen')])\n"
                    "open(os.path.join(d,'seen%%d'%%n),'w').write(' '.join(sys.argv))\n"
                    "print(json.dumps({'type':'result','result':open(os.path.join(d,'%%d.json'%%n)).read()}))\n"
                    % (sys.executable, rdir))
        os.chmod(fake, 0o755)
        self.server.claude_path = lambda: fake
        code, out = self.call("POST", "/api/narrate/" + rid, {"company": "acme", "lang": "ko"})
        self.assertEqual(code, 200, out)
        for _ in range(100):
            code, st = self.call("GET", "/api/narrate/" + rid)
            if st.get("acme", {}).get("status") != "running":
                break
            time.sleep(0.05)
        self.assertEqual(st["acme"]["status"], "done", st)
        first = _read(os.path.join(rdir, "seen0"))
        self.assertIn("--disallowedTools", first)
        for tool in ("Read", "WebSearch", "Write", "Bash"):
            self.assertIn(tool, first.split("--disallowedTools")[1], "the packet in the prompt is everything")
        self.assertIn("Rewrite ONLY these blocks", _read(os.path.join(rdir, "seen1")))
        rec = core.read_json(os.path.join(rpath, "narrative.json"))["companies"]["acme"]
        self.assertEqual(sorted(rec["blocks"]), ["sec:comp", "sec:solution", "sum:merits"])
        self.assertEqual(rec["failed"], [])
        self.assertEqual(rec["lang"], "ko", "the prose is written in the language the person picked")
        self.assertIn("개조식", _read(os.path.join(rdir, "seen0")))
        self.assertIn("rival", rec["blocks"]["sec:comp"][0]["text"], "the rewrite replaced the failing block")
        self.assertEqual(rec["flags"], [{"block": "sec:solution", "i": 0, "why": "test"}], "unknown flags are dropped")
        self.assertEqual(core.read_json(os.path.join(rpath, "decider.json"))["cells"]["acme::C2"]["call"], "no-fit",
                         "prose never touches the calls")
        import render
        data = render.matrix_data(rpath)
        self.assertFalse(data["narrative"]["acme"]["stale"])
        dec["cells"]["acme::C2"]["call"] = "unsure"
        self.call("POST", "/api/decider/" + rid, dec)
        self.assertTrue(render.matrix_data(rpath)["narrative"]["acme"]["stale"], "a changed call makes the prose stale")

    def test_bad_ids_and_empty_thesis_are_refused(self):
        code, _ = self.call("POST", "/api/decider/..", {"cells": {}})
        self.assertEqual(code, 400)
        core.write_json(os.path.join(self.tmp, "theses", "empty.json"), dict(THESIS, name="empty", criteria=[]))
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/jobs", {"kind": "evaluate", "thesis": "empty", "companies": ["A"]})
        self.assertEqual(code, 400)
        self.assertEqual(core.list_runs("evaluate"), [], "no run is created for a thesis without criteria")

    def test_run_without_claude_returns_the_command(self):
        self.server.claude_path = lambda: None
        code, out = self.call("POST", "/api/jobs", {"kind": "evaluate", "thesis": "t", "companies": ["Acme"]})
        self.assertEqual(code, 200, out)
        self.assertEqual(out["status"], "manual")
        self.assertIn("/evaluate", out["command"])
        self.assertIn("never write decider.json", out["command"].lower())


class TestApiFetch(unittest.TestCase):
    """apifetch.py puts the person's key into a request and never prints it."""
    KEY = "k3y/with+odd=chars"

    def run_fetch(self, *args, key=KEY):
        env = dict(os.environ, DEALGATE_KEY_OPENDART=key)
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "apifetch.py")] + list(args),
                           env=env, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def test_refuses_before_sending(self):
        code, out = self.run_fetch("--key", "OpenDART", "http://example.com/?k={key}")
        self.assertNotEqual(code, 0)
        self.assertIn("https URLs only", out)
        code, out = self.run_fetch("--key", "OpenDART", "https://example.com/list")
        self.assertNotEqual(code, 0, "query auth with no {key} would send nothing")
        code, out = self.run_fetch("--key", "OpenDART", "https://example.com/?k={key}", key="ab\x01cd")
        self.assertEqual(code, 3)
        self.assertNotIn("ab\x01cd", out)
        code, out = self.run_fetch("--key", "Missing", "https://example.com/?k={key}")
        self.assertEqual(code, 3)

    def test_redirects_stay_on_https_and_the_same_host(self):
        import urllib.error
        import urllib.request
        sys.path.insert(0, SCRIPTS)
        import apifetch
        h = apifetch.SameHostRedirects()
        req = urllib.request.Request("https://api.example.com/x?k=" + self.KEY,
                                     headers={"Authorization": "Bearer " + self.KEY})
        for bad in ("http://api.example.com/y?k=" + self.KEY, "https://other.example.net/y?k=" + self.KEY,
                    "https://api.example.com:8443/y"):
            with self.assertRaises(urllib.error.HTTPError) as cm:
                h.redirect_request(req, None, 302, "Found", {}, bad)
            self.assertNotIn(self.KEY, str(cm.exception))
        ok = h.redirect_request(req, None, 302, "Found", {}, "https://api.example.com/y")
        self.assertEqual(ok.full_url, "https://api.example.com/y")
        mask = apifetch._masker(self.KEY)
        import base64
        import urllib.parse
        for form in (self.KEY, urllib.parse.quote(self.KEY, safe=""), urllib.parse.quote_plus(self.KEY),
                     base64.b64encode((self.KEY + ":").encode()).decode()):
            self.assertNotIn(self.KEY, mask("echo " + form))
            self.assertEqual(mask("echo " + form), "echo ***")

    def test_guard_refuses_shell_and_file_access_to_keys(self):
        g = TestGuardHook("test_bash")
        for cmd in ("cat keys.json", "grep -r . /proc/self/environ", "echo $DEALGATE_KEY_OPENDART",
                    "env", "ls && printenv"):
            self.assertEqual(g.ask({"command": cmd}), "deny", cmd)
        self.assertEqual(g.ask({"command": "python3 system/scripts/apifetch.py --key OpenDART "
                                           "'https://opendart.fss.or.kr/api/list.json?crtfc_key={key}'"}),
                         "no-decision")
        self.assertEqual(g.ask({"file_path": os.path.join(ROOT, "keys.json")}), "deny")
        self.assertEqual(g.ask({"path": os.path.join(ROOT, "keys.json"), "pattern": "x"}), "deny")

    def test_lane_brief_names_the_key_not_where_it_lives(self):
        import sourcing
        run = {"scope": {"geography": ["Korea"], "industry": ["AI"]}}
        data = sourcing.load_sources()
        text = "\n".join(sourcing.lane_brief(run, lane, data) for lane in schema.LANES if lane != "offframe")
        self.assertIn('apifetch.py --key "OpenDART"', text,
                      "a keyed API the agent may call directly is flagged too, not only AGENT ROUTE lines")
        self.assertNotIn("DEALGATE_KEY_", text)


class TestFollowup(Sandbox):
    def test_table_has_no_hit_rate(self):
        rc, out = run_script("followup.py", "table")
        self.assertEqual(rc, 0)
        with open(os.path.join(SCRIPTS, "followup.py"), encoding="utf-8") as f:
            src = f.read().lower()
        self.assertNotIn("hit_rate", src)
        self.assertNotIn("accuracy", src)


class TestGeneratedFiles(unittest.TestCase):
    def test_runtimes_in_sync(self):
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, "sync_runtimes.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_shipped_default_thesis_is_valid(self):
        th = core.read_json(os.path.join(ROOT, "theses", "default.json"))
        self.assertEqual(schema.errors(schema.validate_thesis(th)), [])



def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _pk():
    """A small packet: B1 (solution) called fit with a picked driver and a counter on the other side;
    C2 (comp) called unsure with a picked gap; D1 (team) called no-fit, a deal breaker; starred B1, C2."""
    it = lambda ref, side, claim, grade="independent", blocker=False: {
        "ref": ref, "side": side, "claim": claim, "grade": grade, "source": "https://x", "kind": None, "blocker": blocker}
    cells = {
        "B1": {"label": "Edge", "section": "solution", "call": "fit", "note": "", "drivers": ["B1-1"], "gap": None,
               "breaker": False, "gaps": [], "conflicts": [],
               "items": [it("B1-1", "for", "Clinics cut billing time from 40 to 12 minutes."),
                         it("B1-2", "against", "A rival ships the same feature."),
                         it("B1-3", "for", "The deck says 210 clinics use it.", "self-reported")]},
        "C2": {"label": "Moat", "section": "comp", "call": "unsure", "note": "", "drivers": [], "gap": 0,
               "breaker": False, "gaps": [{"i": 0, "what": "Retention after 12 months", "answered": False}],
               "conflicts": [{"a": "C2-1", "b": "C2-2", "what": "users vs paying", "view": "both"}],
               "items": [it("C2-1", "for", "210 clinics use it."), it("C2-2", "for", "48 clinics are listed.")]},
        "D1": {"label": "Team", "section": "team", "call": "no-fit", "note": "", "drivers": [], "gap": None,
               "breaker": True, "gaps": [], "conflicts": [],
               "items": [it("D1-1", "against", "No founder has sold to clinics.")]},
    }
    secs = {s: [c for c in cells if cells[c]["section"] == s] for s, _, _ in narrate.SECTIONS}
    return {"company": {"slug": "a", "name": "A"}, "lang": "en", "stars": ["B1", "C2"], "cells": cells, "sections": secs}


def _good():
    S = lambda text, cell, refs, **k: dict({"text": text, "cell": cell, "refs": refs}, **k)
    return {"blocks": {
        "sec:solution": [S("Clinics cut billing time from 40 to 12 minutes.", "B1", ["B1-1"]),
                         S("A rival ships the same feature.", "B1", ["B1-2"], counter=True)],
        "sec:comp": [S("One source counts 210 clinics using it, another lists 48.", "C2", ["C2-1", "C2-2"])],
        "sec:team": [S("No founder has sold to clinics.", "D1", ["D1-1"])],
        "sum:merits": [S("Billing time fell from 40 to 12 minutes.", "B1", ["B1-1"])],
        "sum:risks": [S("The moat is open while counts differ.", "C2", ["C2-1", "C2-2"])],
        "sum:breakers": [S("No founder has sold to clinics.", "D1", ["D1-1"])],
        "sum:conditions": [S("Retention after 12 months would settle the moat.", "C2", [], gap=0)]}}


class TestNarrate(unittest.TestCase):
    """The report's prose may only put the person's own calls into words. The checker is the line."""

    def test_prose_true_to_the_calls_passes(self):
        self.assertEqual(narrate.check(_pk(), _good()), {})

    def assertCaught(self, block, mutate, needle):
        nar = json.loads(json.dumps(_good()))
        mutate(nar["blocks"])
        errs = narrate.check(_pk(), nar)
        self.assertIn(block, errs, "%s should fail: %s" % (block, needle))
        self.assertTrue(any(needle in e for e in errs[block]), errs[block])

    def test_no_new_facts(self):
        self.assertCaught("sec:solution", lambda b: b["sec:solution"][0]["refs"].append("C2-1"), "not in B1")
        self.assertCaught("sec:solution", lambda b: b["sec:solution"][0].update(text="Billing time fell by 70% to 12 minutes."),
                          "70")
        self.assertCaught("sec:solution", lambda b: b["sec:solution"][0].update(refs=[]), "at least one ref")

    def test_no_recommendation_score_or_next_step(self):
        for w in ("We recommend this deal.", "An attractive deal on 40 minutes.", "Next step: diligence."):
            self.assertCaught("sec:solution", lambda b, w=w: b["sec:solution"][0].update(text=w), "no recommendation")

    def test_direction_matches_the_call(self):
        self.assertCaught("sec:team", lambda b: b["sec:team"][0].update(text="The team is strong."), "positive")
        self.assertCaught("sec:solution", lambda b: b["sec:solution"][0].update(text="The edge is weak."), "negative")
        self.assertCaught("sec:comp", lambda b: b["sec:comp"][0].update(text="The moat clearly holds, 210 vs 48."), "certainty")

    def test_balance_and_disagreeing_figures(self):
        self.assertCaught("sec:solution", lambda b: b["sec:solution"].pop(), "counter sentence")
        self.assertCaught("sec:comp", lambda b: b["sec:comp"][0].update(refs=["C2-1"], text="One source counts 210 clinics."),
                          "cite both")
        self.assertCaught("sec:solution", lambda b: b["sec:solution"][0].update(refs=["B1-3"], text="According to the company, 210 clinics use it."),
                          "picked")

    def test_company_material_and_blockers_are_named(self):
        pk = _pk()
        pk["cells"]["B1"]["drivers"] = ["B1-3"]
        nar = _good()
        nar["blocks"]["sec:solution"][0] = {"text": "210 clinics use it.", "cell": "B1", "refs": ["B1-3"]}
        self.assertTrue(any("company's own" in e for e in narrate.check(pk, nar).get("sec:solution", [])))
        nar["blocks"]["sec:solution"][0]["text"] = "According to the company, 210 clinics use it."
        self.assertNotIn("sec:solution", narrate.check(pk, nar))
        pk["cells"]["D1"]["items"][0]["blocker"] = True
        self.assertIn("sec:team", narrate.check(pk, nar))

    def test_summary_only_from_the_persons_marks(self):
        self.assertCaught("sum:merits", lambda b: b["sum:merits"].append(
            {"text": "No founder has sold to clinics.", "cell": "D1", "refs": ["D1-1"]}), "starred")
        self.assertCaught("sum:breakers", lambda b: b["sum:breakers"].append(
            {"text": "The moat counts 210 and 48.", "cell": "C2", "refs": ["C2-1", "C2-2"]}), "only the person")
        self.assertCaught("sum:conditions", lambda b: b["sum:conditions"][0].update(gap=1), "gap the person picked")
        self.assertCaught("sum:merits", lambda b: b.pop("sum:merits"), "missing")

    def test_sections_and_unknown_blocks(self):
        self.assertCaught("sec:team", lambda b: b["sec:team"].append(
            {"text": "Billing time fell from 40 to 12 minutes.", "cell": "B1", "refs": ["B1-1"]}), "belongs to section")
        self.assertCaught("sec:exit", lambda b: b.update({"sec:exit": [{"text": "x", "cell": "B1", "refs": ["B1-1"]}]}), "unknown")

    def test_the_call_is_never_restated(self):
        self.assertCaught("sec:solution", lambda b: b["sec:solution"][0].update(
            text="We called it a fit: billing time fell from 40 to 12 minutes."), "restated call")

    def test_korean_lines_are_gaejosik_and_natural_forms_pass(self):
        pk = _pk()
        pk["lang"] = "ko"
        S = lambda text, cell, refs, **k: dict({"text": text, "cell": cell, "refs": refs}, **k)
        nar = _good()
        nar["blocks"]["sec:solution"] = [
            {"text": "청구 업무가 핵심인 소규모 클리닉 대상 제품", "frame": True},
            S("청구 처리 시간이 40분에서 12분으로 줄었음", "B1", ["B1-1"]),
            S("다만 경쟁사도 같은 기능을 제공함", "B1", ["B1-2"], counter=True)]
        errs = narrate.check(pk, nar)
        self.assertNotIn("sec:solution", errs, errs.get("sec:solution"))
        nar["blocks"]["sec:solution"][1]["text"] = "청구 처리 시간이 40분에서 12분으로 줄었다."
        self.assertTrue(any("개조식" in e for e in narrate.check(pk, nar)["sec:solution"]))
        nar["blocks"]["sec:solution"][1]["text"] = "B1은 적합으로 판정함. 40분에서 12분으로 줄었음"
        self.assertTrue(any("restated" in e for e in narrate.check(pk, nar)["sec:solution"]))

    def test_an_opening_line_carries_no_figures_refs_or_judgement(self):
        for frame in ({"text": "A strong product.", "frame": True}, {"text": "Used by 210 clinics", "frame": True},
                      {"text": "The product", "frame": True, "refs": ["B1-1"]}):
            self.assertCaught("sec:solution", lambda b, f=frame: b["sec:solution"].insert(0, f), "opening line")
        self.assertCaught("sec:solution", lambda b: b["sec:solution"].append({"text": "More", "frame": True}),
                          "first line")

    def test_two_criteria_share_a_line_only_with_the_same_call(self):
        pk = _pk()
        pk["cells"]["B2"] = dict(pk["cells"]["B1"], label="Edge 2", drivers=[], items=[
            {"ref": "B2-1", "side": "for", "claim": "Setup takes 1 day.", "grade": "independent", "source": "x",
             "kind": None, "blocker": False}])
        pk["sections"]["solution"].append("B2")
        nar = _good()
        nar["blocks"]["sec:solution"].insert(0, {"text": "Billing fell from 40 to 12 minutes and setup takes 1 day.",
                                                 "cells": ["B1", "B2"], "refs": ["B1-1", "B2-1"]})
        self.assertNotIn("sec:solution", narrate.check(pk, nar))
        pk["cells"]["B2"]["call"] = "unsure"
        self.assertTrue(any("same call" in e for e in narrate.check(pk, nar)["sec:solution"]))

    def test_memo_facts_take_no_call_and_fill_their_sections(self):
        self.assertTrue(schema.errors(schema.validate_decider({"cells": {"a::MMKT": {"call": "fit"}}})),
                        "memo areas hold facts only")
        self.assertEqual(narrate.section_map({"criteria": []})["MMKT"], "market")
        pk = _pk()
        pk["cells"]["MMKT"] = {"label": "Market", "section": "market", "call": "", "note": "", "facts": True,
                               "drivers": [], "gap": None, "breaker": False, "gaps": [], "conflicts": [],
                               "items": [{"ref": "MMKT-1", "side": "for", "claim": "The segment is worth USD 2.1bn (2025, IDC).",
                                          "grade": "independent", "source": "x", "kind": None, "blocker": False},
                                         {"ref": "MMKT-2", "side": "against", "claim": "Another estimate puts it at USD 0.9bn.",
                                          "grade": "independent", "source": "y", "kind": None, "blocker": False}]}
        pk["sections"]["market"] = ["MMKT"]
        self.assertIn("sec:market", narrate.expected_blocks(pk))
        nar = _good()
        nar["blocks"]["sec:market"] = [{"text": "IDC puts the segment at USD 2.1bn in 2025; another estimate gives USD 0.9bn.",
                                        "cell": "MMKT", "refs": ["MMKT-1", "MMKT-2"]}]
        self.assertNotIn("sec:market", narrate.check(pk, nar))
        nar["blocks"]["sec:market"] = [{"text": "A strong USD 2.1bn market.", "cell": "MMKT", "refs": ["MMKT-1"]}]
        errs = narrate.check(pk, nar)["sec:market"]
        self.assertTrue(any("not called" in e for e in errs), errs)

    def test_a_failed_block_is_dropped_and_a_rewrite_can_replace_it(self):
        bad = json.loads(json.dumps(_good()))
        bad["blocks"]["sec:team"][0]["text"] = "The team is strong."
        keep, failed, errs = narrate.merge(_pk(), [bad])
        self.assertEqual(failed, ["sec:team"])
        self.assertIn("sec:solution", keep)
        keep, failed, _ = narrate.merge(_pk(), [bad, {"blocks": {"sec:team": _good()["blocks"]["sec:team"]}}])
        self.assertEqual(failed, [])

    def test_marks_are_the_persons_and_validated(self):
        ok = {"cells": {"a::B1": {"call": "fit", "drivers": ["B1-1"], "views": {"0": "a"}},
                        "a::C2": {"call": "unsure", "gap": 0}, "a::D1": {"call": "no-fit", "breaker": True}},
              "companies": {"a": {"next": "dig", "stars": ["B1", "C2"], "prose": {"sec:team": "mine"}}}}
        self.assertFalse(schema.errors(schema.validate_decider(ok)))
        for cell in ({"call": "fit", "drivers": "B1-1"}, {"call": "unsure", "gap": "0"}, {"call": "no-fit", "breaker": "yes"},
                     {"call": "fit", "views": {"0": "mine"}}):
            self.assertTrue(schema.errors(schema.validate_decider({"cells": {"a::B1": cell}})), cell)
        self.assertTrue(schema.errors(schema.validate_decider({"cells": {}, "companies": {"a": {"stars": ["1", "2", "3", "4"]}}})))


if __name__ == "__main__":
    unittest.main(verbosity=1)
