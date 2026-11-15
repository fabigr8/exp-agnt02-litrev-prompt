"""Tests for harness flags, T2 helpers, judge, exact scorer, human sheets, agreement and aggregate.

Uses the real the-01 paper/keys copied into a temp project root and a stubbed judge model (no API calls).
Run: python3 -m unittest discover -s tests -v
"""
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scoring"))
sys.path.insert(0, str(REPO / "harness"))
import agreement, aggregate, judge, make_human_sheets, score_T2_exact, t2lib  # noqa: E402
import run as harness  # noqa: E402

PID = "the-01"


def run_record(run_id, task, cond="C1", variant="original", sample=0, output="candidate output"):
    return {"run_id": run_id, "target": "haiku", "provider": "openrouter", "model": "m", "condition": cond,
            "paper_id": PID, "task": task, "variant": variant, "sample": sample, "seed": 0, "output": output,
            "error": None, "input_tokens": 100, "output_tokens": 50, "latency_s": 1.0, "stop_reason": "stop"}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for rel in (f"data/papers/{PID}.txt", f"data/answer_keys/T2/{PID}.json", f"data/answer_keys/T3/{PID}.json",
                    f"data/planted/{PID}.json", f"data/planted/{PID}-mod.txt"):
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, self.tmp / rel)
        shutil.copytree(REPO / "prompts", self.tmp / "prompts")
        self.saved = {m: m.ROOT for m in (judge, t2lib, score_T2_exact, make_human_sheets, agreement)}
        for m in self.saved:
            m.ROOT = self.tmp
        self.env = {k: os.environ.get(k) for k in ("GEMINI_MODEL", "OPENROUTER_API_KEY")}
        os.environ["GEMINI_MODEL"], os.environ["OPENROUTER_API_KEY"] = "stub/judge", "stub-key"
        self.prompts = []
        self.responses = None
        judge.call_model = self.fake_model
        (self.tmp / "runs" / "pilot").mkdir(parents=True)

    def tearDown(self):
        for m, r in self.saved.items():
            m.ROOT = r
        for k, v in self.env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(self.tmp)

    def fake_model(self, jt, prompt, max_tokens=6000):
        self.prompts.append(prompt)
        return self.responder(prompt)

    def responder(self, prompt):
        raise NotImplementedError

    def write_runs(self, recs):
        (self.tmp / "runs" / "pilot" / "haiku.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n")

    def judge_all(self, tasks="T2,T3,T4"):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = judge.main(["--target", "haiku", "--tag", "pilot", "--tasks", tasks])
        return rc, buf.getvalue()


class HelperTests(unittest.TestCase):
    def test_parse_numbered_formats(self):
        out = "1. First answer\nmore\n**2.** Second\n3) Third\n10. not in sequence"
        p = t2lib.parse_numbered(out)
        self.assertEqual(sorted(p), [1, 2, 3])
        self.assertIn("more", p[1])

    def test_strip_labels(self):
        text, n = judge.strip_labels("**Survey:** looked at headings\n2. Recite - main points\nSurveying is fine", "C1")
        self.assertEqual(n, 2)
        self.assertNotIn("Survey:", text)
        self.assertIn("Surveying is fine", text)
        self.assertEqual(judge.strip_labels("Survey: x", "C0")[1], 0)

    def test_weighted_kappa_and_pearson(self):
        cats = ["none", "partial", "full"]
        self.assertAlmostEqual(agreement.weighted_kappa([("full", "full"), ("none", "none"), ("partial", "partial")], cats), 1.0)
        self.assertIsNone(agreement.weighted_kappa([("full", "full")] * 4, cats))
        self.assertLess(agreement.weighted_kappa([("full", "none"), ("none", "full")] * 3, cats), 0)
        self.assertAlmostEqual(agreement.pearson([1, 2, 3, 4], [2, 4, 6, 8]), 1.0)

    def test_numeric_and_exact_scoring(self):
        q = {"answer": "74 points", "accepted_variants": ["74"], "scoring": "exact_numeric_tolerance:rel:0.01"}
        self.assertEqual(score_T2_exact.score_numeric(q, "About 74.2 points")[0], 1.0)
        self.assertEqual(score_T2_exact.score_numeric(q, "It was 80")[0], 0.0)
        qp = {"answer": "15.4%", "scoring": "exact_numeric_tolerance:0.1"}
        self.assertEqual(score_T2_exact.score_numeric(qp, "15.4 per cent")[0], 0.0)  # % unit required
        self.assertEqual(score_T2_exact.score_numeric(qp, "15.4%")[0], 1.0)
        self.assertEqual(score_T2_exact.numbers("1 733 responses and 1,200 items")[:2], [1733.0, 1200.0])
        qe = {"answer": "Energy Distance", "accepted_variants": ["energy-distance"], "scoring": "exact"}
        self.assertEqual(score_T2_exact.score_exact(qe, "They use the energy distance."), 1.0)


class OrderTest(unittest.TestCase):
    def test_presented_order_matches_harness_prompt(self):
        key = json.loads((REPO / f"data/answer_keys/T2/{PID}.json").read_text())
        old = harness.T2_KEYS, harness.TASKS_DIR
        harness.T2_KEYS = REPO / "data/answer_keys/T2"
        try:
            prompt = harness.task_text(PID, "T2", 1, 7)
        finally:
            harness.T2_KEYS, harness.TASKS_DIR = old
        for n, q in t2lib.presented_order(key, 7, PID, 1):
            self.assertIn(f"{n}. {q['question']}", prompt)


class JudgeFlow(Base):
    def responder(self, prompt):
        if "key-fact extraction" in prompt[:200]:
            key = json.loads((self.tmp / f"data/answer_keys/T3/{PID}.json").read_text())
            n = len(key["items"])
            return json.dumps({"candidate_items": [{"cid": f"c{i}", "text": "t"} for i in range(n + 1)],
                               "key_matches": [{"key_id": it["key_id"], "match": "full" if i % 2 == 0 else "partial", "cid": f"c{i}", "note": ""}
                                               for i, it in enumerate(key["items"])],
                               "unmatched_candidate_items": [{"cid": f"c{n}", "label": "unsupported", "note": ""}]})
        if "error report" in prompt[:200]:
            log = json.loads((self.tmp / f"data/planted/{PID}.json").read_text())
            return json.dumps({"edit_results": [{"edit_id": e["edit_id"], "outcome": "detected", "matched_flag": "f", "note": ""} for e in log["edits"]],
                               "unmatched_flags": [{"flag": "x", "label": "unsupported_flag", "note": ""}], "total_flags": 3})
        return json.dumps({"points_present": [{"point": "p", "present": True, "note": ""}], "grade": "correct", "justification": "ok"})

    def test_full_pipeline(self):
        self.write_runs([run_record("r3", "T3", output="**Survey:** facts"), run_record("r4", "T4", variant="modified"),
                         run_record("r2", "T2", output="1. a\n2. b\n3. c\n4. d\n5. e\n6. f\n7. g\n8. h\n9. i")])
        rc, out = self.judge_all()
        self.assertEqual(rc, 0, out)
        jd = self.tmp / "scoring" / "judgments" / "pilot"
        self.assertTrue(all((jd / f"{r}.json").exists() for r in ("r3", "r4", "r2")))
        # blinding: the judge never sees the condition or the stripped label
        for pr in self.prompts:
            self.assertNotIn("C1", pr)
            self.assertNotIn("Survey:", pr)
        bm = json.loads((jd / "blind_map.json").read_text())
        self.assertEqual(sorted(bm.values()), ["r2", "r3", "r4"])
        self.assertEqual(json.loads((jd / "r3.json").read_text())["labels_stripped"], 1)

        # exact scorer + aggregate
        score_T2_exact_path = None
        with redirect_stdout(io.StringIO()):
            score_T2_exact.main(["--target", "haiku", "--tag", "pilot"])
            aggregate.main(["--tag", "pilot", "--targets", "haiku", "--root", str(self.tmp)])
        with open(self.tmp / "analysis" / "pilot_runs.csv") as f:
            rows = list(csv.DictReader(f))
        by = {r["task"]: r for r in rows}
        n_items = len(json.loads((self.tmp / f"data/answer_keys/T3/{PID}.json").read_text())["items"])
        self.assertGreater(float(by["T3"]["t3_recall"]), 0.5)
        self.assertEqual(float(by["T3"]["t3_hallucination"]), 1 / (n_items + 1))
        self.assertEqual(float(by["T4"]["t4_detection"]), 1.0)
        self.assertEqual(float(by["T4"]["t4_fp_rate"]), 1 / 3)
        self.assertIn("t2_accuracy", by["T2"])

    def test_retry_on_bad_json_then_fail(self):
        calls = {"n": 0}
        good = self.responder

        def flaky(prompt):
            calls["n"] += 1
            return "not json" if calls["n"] == 1 else good(prompt)
        self.responder = flaky
        self.write_runs([run_record("r4", "T4", variant="modified")])
        rc, out = self.judge_all("T4")
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads((self.tmp / "scoring/judgments/pilot/r4.json").read_text())["reruns"], 1)
        self.responder = lambda p: "never json"
        (self.tmp / "scoring/judgments/pilot/r4.json").unlink()
        rc, out = self.judge_all("T4")
        self.assertEqual(rc, 1)
        self.assertIn("FAILED", out)

    def test_sheets_and_agreement(self):
        self.write_runs([run_record("r3", "T3"), run_record("r4", "T4", variant="modified")])
        self.assertEqual(self.judge_all("T3,T4")[0], 0)
        with redirect_stdout(io.StringIO()):
            make_human_sheets.main(["--target", "haiku", "--tag", "pilot", "--tasks", "T3,T4"])
        hd = self.tmp / "scoring" / "human" / "pilot"
        text = (hd / "T3.csv").read_text()
        self.assertNotIn("C1", text)
        # a perfect human who agrees with the judge on every label
        jd = self.tmp / "scoring" / "judgments" / "pilot"
        bm = json.loads((hd / "blind_map.json").read_text())
        for sheet, col, getter in (("T3.csv", "label", lambda j, r: {m["key_id"]: m["match"] for m in j["result"]["key_matches"]}[r["key_id"]]),
                                   ("T4.csv", "outcome", lambda j, r: {e["edit_id"]: e["outcome"] for e in j["result"]["edit_results"]}[r["edit_id"]])):
            with open(hd / sheet) as f:
                rows = list(csv.DictReader(f))
            for r in rows:
                j = json.loads((jd / f"{bm[r['blind_id']]}.json").read_text())
                r[col] = getter(j, r)
            with open(hd / sheet, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        buf = io.StringIO()
        with redirect_stdout(buf):
            agreement.main(["--tag", "pilot"])
        self.assertIn("T3: n=", buf.getvalue())
        rep = json.loads((hd / "agreement.json").read_text())
        self.assertEqual(rep["T3"]["raw_agreement"], 1.0)
        self.assertEqual(rep["T4"]["raw_agreement"], 1.0)


class HarnessFlags(unittest.TestCase):
    def test_flags_exist(self):
        src = (REPO / "harness" / "run.py").read_text()
        self.assertIn("--out-tag", src)
        self.assertIn("--sample-offset", src)


if __name__ == "__main__":
    unittest.main()
