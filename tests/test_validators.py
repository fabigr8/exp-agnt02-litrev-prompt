"""Tests for scoring/validate_*.py using a fictional synthetic paper (not part of the dataset).

Run: python3 -m unittest discover -s tests -v
"""
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scoring"))
import validate_T2, validate_T4, validate_keys  # noqa: E402
import keycheck  # noqa: E402

PID = "emp-90"
S = {  # section -> sentences, all fictional
    "1": "The study asks whether weekly quizzes raise exam scores among first-year students.",
    "2": "We enrolled 120 students from three classes and assigned classes to quiz or no-quiz groups.",
    "3": "Quiz groups completed ten short quizzes during the semester and the others did not.",
    "4": "The quiz group scored 74 points on the final exam while the control group scored 68 points.",
    "5": "The authors note that classes were not randomly assigned to groups, which limits causal claims.",
    "6": "We conclude that weekly quizzes are associated with higher exam scores in this sample.",
    "7": "The data come from one university over a single semester and a single course.",
}
PAPER = "# Quizzes and Exams\n\n" + "\n\n".join(f"## {n}. Section\n{t}" for n, t in S.items()) + "\n"
MOD_OLD, MOD_NEW = S["4"], S["4"].replace("74 points", "64 points")


def q(i, typ, sec, scoring="llm_judge", rp=None, abstract=False, needs=None):
    return {"qid": f"{PID}-q{i:02d}", "type": typ, "question": f"Question {i}?", "answer": "A",
            "accepted_variants": [], "required_points": rp or [], "evidence":
            {"section": sec, "location": "paragraph 1", "quote": S[sec]},
            "needs_sections": needs or [sec], "answerable_from_abstract": abstract,
            "scoring": scoring, "partial_credit": None}


def t2_key():
    qs = [q(1, "factual", "1", abstract=True), q(2, "factual", "2"),
          q(3, "numerical", "4", "exact_numeric_tolerance:rel:0.01"),
          q(4, "numerical", "2", "exact_numeric_tolerance:0"),
          q(5, "location", "5"), q(6, "location", "7"),
          q(7, "synthesis", "3", "rubric", ["p1", "p2"], needs=["3", "4"]),
          q(8, "synthesis", "6", "rubric", ["p1", "p2"], needs=["5", "6"])]
    ab = q(9, "absence", "1")
    ab["evidence"] = {"section": "full text", "location": "searched for 'follow-up', 'retention'; no matches", "quote": ""}
    ab["needs_sections"] = []
    qs.append(ab)
    return {"paper_id": PID, "key_version": "1.0", "author": "T", "written_date": "2026-01-01",
            "category": "empirical", "questions": qs}


def item(i, field, sec, weight=1, stmt=None):
    return {"key_id": f"{PID}-k{i:02d}", "field": field, "statement": stmt or f"Statement {i}", "weight": weight,
            "evidence": {"section": sec, "location": "p1", "quote": S[sec]}, "specifics_required": []}


def t3_key():
    its = [item(1, "research_question", "1"), item(2, "method", "2"), item(3, "method", "3"),
           item(4, "main_result", "4", 2), item(5, "main_result", "6"), item(6, "contribution", "6"),
           item(7, "limitations", "5"), item(8, "scope_data", "7")]
    return {"paper_id": PID, "key_version": "1.0", "author": "T", "written_date": "2026-01-01",
            "category": "empirical", "items": its, "limitations_stated": True}


def t4_log():
    return {"paper_id": PID, "log_version": "1.0", "author": "T", "written_date": "2026-01-01",
            "modified_file": f"data/planted/{PID}-mod.txt", "control_file": f"data/papers/{PID}.txt",
            "edits": [{"edit_id": f"{PID}-e1", "type": "numerical_inconsistency", "original": MOD_OLD,
                       "modified": MOD_NEW, "location": {"section": "4", "location": "p1"},
                       "detectable_via": "compare with section 6", "difficulty": "medium",
                       "conflicting_evidence": [{"section": "6", "location": "p1", "quote": S["6"]}],
                       "acceptable_detections": ["64 vs 74", "control scores higher than stated"]}],
            "collateral_checks": "none found"}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for d in ("data/papers", "data/planted", "data/answer_keys/T2", "data/answer_keys/T3"):
            (self.tmp / d).mkdir(parents=True)
        (self.tmp / f"data/papers/{PID}.txt").write_text(PAPER)
        (self.tmp / f"data/planted/{PID}-mod.txt").write_text(PAPER.replace(MOD_OLD, MOD_NEW))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, rel, obj):
        (self.tmp / rel).write_text(json.dumps(obj))

    def run_mod(self, mod, kind, subdir):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = keycheck.run_validator(kind, subdir, mod.validate, [], ["--root", str(self.tmp)])
        return rc, buf.getvalue()


class T2Tests(Base):
    def go(self, key):
        self.write(f"data/answer_keys/T2/{PID}.json", key)
        return self.run_mod(validate_T2, "T2 key", "data/answer_keys/T2")

    def test_good_key_passes(self):
        rc, out = self.go(t2_key())
        self.assertEqual(rc, 0, out)

    def test_too_few_questions(self):
        key = t2_key()
        key["questions"] = key["questions"][:5]
        rc, out = self.go(key)
        self.assertEqual(rc, 1)
        self.assertIn("need 8-10", out)

    def test_quote_not_in_paper(self):
        key = t2_key()
        key["questions"][1]["evidence"]["quote"] = "This sentence is not in the paper at all."
        rc, out = self.go(key)
        self.assertIn("quote not found", out)

    def test_long_quote_and_bad_scoring(self):
        key = t2_key()
        key["questions"][0]["evidence"]["quote"] = " ".join(["word"] * 30)
        key["questions"][1]["scoring"] = "fuzzy"
        rc, out = self.go(key)
        self.assertIn("max 25", out)
        self.assertIn("not an allowed mode", out)

    def test_absence_term_present_in_paper(self):
        key = t2_key()
        key["questions"][8]["evidence"]["location"] = "searched for 'quizzes'; no matches"
        rc, out = self.go(key)
        self.assertIn("DOES occur", out)

    def test_too_many_abstract_answerable(self):
        key = t2_key()
        for x in key["questions"][:6]:
            x["answerable_from_abstract"] = True
        rc, out = self.go(key)
        self.assertIn("not answerable from the abstract", out)


class T3Tests(Base):
    def go(self, key):
        self.write(f"data/answer_keys/T3/{PID}.json", key)
        return self.run_mod(validate_keys, "T3 key", "data/answer_keys/T3")

    def test_good_key_passes(self):
        rc, out = self.go(t3_key())
        self.assertEqual(rc, 0, out)

    def test_three_weight2_items(self):
        key = t3_key()
        for i in (0, 1, 2):
            key["items"][i]["weight"] = 2
        rc, out = self.go(key)
        self.assertIn("weight-2", out)

    def test_missing_applicable_field(self):
        key = t3_key()
        key["items"] = [i for i in key["items"] if i["field"] != "contribution"]
        key["items"].append(item(9, "method", "7"))
        rc, out = self.go(key)
        self.assertIn("applicable field 'contribution'", out)

    def test_inapplicable_field(self):
        key = t3_key()
        key["items"][7]["field"] = "definitions_assumptions"
        rc, out = self.go(key)
        self.assertIn("does not apply", out)

    def test_no_limitations_needs_marker_item(self):
        key = t3_key()
        key["limitations_stated"] = False
        rc, out = self.go(key)
        self.assertIn("states no limitations", out)


class T4Tests(Base):
    def go(self, log):
        self.write(f"data/planted/{PID}.json", log)
        return self.run_mod(validate_T4, "T4 log", "data/planted")

    def test_good_log_passes(self):
        rc, out = self.go(t4_log())
        self.assertEqual(rc, 0, out)

    def test_unlogged_change_detected(self):
        (self.tmp / f"data/planted/{PID}-mod.txt").write_text(
            PAPER.replace(MOD_OLD, MOD_NEW).replace("three classes", "four classes"))
        rc, out = self.go(t4_log())
        self.assertIn("unlogged change", out)

    def test_original_span_missing(self):
        log = t4_log()
        log["edits"][0]["original"] = "Not a sentence from the paper."
        rc, out = self.go(log)
        self.assertIn("occurs 0 times", out)

    def test_two_edits_same_type(self):
        log = t4_log()
        e2 = copy.deepcopy(log["edits"][0])
        e2.update(edit_id=f"{PID}-e2", original=S["2"], modified=S["2"].replace("120", "150"),
                  location={"section": "2", "location": "p1"})
        log["edits"].append(e2)
        (self.tmp / f"data/planted/{PID}-mod.txt").write_text(
            PAPER.replace(MOD_OLD, MOD_NEW).replace(S["2"], e2["modified"]))
        rc, out = self.go(log)
        self.assertIn("different types", out)

    def test_too_few_detection_examples(self):
        log = t4_log()
        log["edits"][0]["acceptable_detections"] = ["one"]
        rc, out = self.go(log)
        self.assertIn("at least 2 entries", out)


if __name__ == "__main__":
    unittest.main()
