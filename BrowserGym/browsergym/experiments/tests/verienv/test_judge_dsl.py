"""Unit tests for the VeriEnv judge DSL. Stdlib only: run with
python -m unittest discover -s BrowserGym/browsergym/experiments/tests/verienv
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

_P = Path(__file__).resolve().parents[2] / "src/browsergym/experiments/verienv/judge_dsl.py"
_spec = importlib.util.spec_from_file_location("verienv_judge_dsl", _P)
jd = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = jd
_spec.loader.exec_module(jd)


def judge(checks, answer, check_logic="AND"):
    try:
        obj = json.loads(answer)
    except Exception:
        obj = None
    return jd.eval_rinfo_checks(
        checks, answer_text=answer, answer_obj=obj, ctx={}, check_logic=check_logic
    ).passed


class OperatorAliasTest(unittest.TestCase):
    """Operators used by the shipped task files must be supported."""

    def test_eq_is_exact_match(self):
        self.assertTrue(judge([{"op": "eq", "expected": "60"}], "60"))
        self.assertTrue(judge([{"op": "eq", "expected": "Intermediate"}], "intermediate"))
        self.assertFalse(judge([{"op": "eq", "expected": "60"}], "61"))

    def test_eq_on_one_field_json_answer(self):
        self.assertTrue(judge([{"op": "eq", "expected": "60"}], '{"total": 60}'))

    def test_contains_includes_check_include(self):
        for op in ("contains", "includes", "check_include"):
            self.assertTrue(judge([{"op": op, "expected": "Chicago"}], "Chicago, IL"), op)
            self.assertFalse(judge([{"op": op, "expected": "Chicago"}], "Boston, MA"), op)

    def test_includes_on_list_answer(self):
        ans = json.dumps(["Electronic", "Hip Hop", "Jazz"])
        self.assertTrue(judge([{"op": "includes", "expected": "Hip Hop"}], ans))

    def test_numeric_comparisons(self):
        self.assertTrue(judge([{"op": "geq", "expected": "0"}], "Your cart total is 0 cents"))
        self.assertTrue(judge([{"op": "geq", "expected": "0"}], "1,250"))
        self.assertFalse(judge([{"op": "geq", "expected": "0"}], "The cart is empty"))
        self.assertTrue(judge([{"op": "lt", "expected": "10"}], "9.5"))

    def test_string_form_alias(self):
        self.assertTrue(judge(['contains(^a, "Chicago")'], "Chicago, IL"))

    def test_unknown_op_still_fails(self):
        self.assertFalse(judge([{"op": "nonsense", "expected": "x"}], "x"))


class NativeDigitTest(unittest.TestCase):
    """Correct answers written with native numerals should pass."""

    def test_devanagari_digits(self):
        self.assertTrue(judge([{"op": "must_include", "expected": "15"}], "१५"))
        self.assertTrue(judge([{"op": "eq", "expected": "60"}], "६०"))
        self.assertTrue(judge([{"op": "check_include", "expected": "6.0"}], "यूवी सूचकांक ६.० है"))

    def test_bengali_and_arabic_indic_digits(self):
        self.assertTrue(judge([{"op": "must_include", "expected": "15"}], "১৫"))
        self.assertTrue(judge([{"op": "must_include", "expected": "15"}], "١٥"))

    def test_ascii_unchanged(self):
        self.assertFalse(judge([{"op": "must_include", "expected": "15"}], "16"))


class CheckLogicTest(unittest.TestCase):
    def test_or_logic(self):
        checks = [{"op": "must_include", "expected": "a"}, {"op": "must_include", "expected": "b"}]
        self.assertTrue(judge(checks, "b only", check_logic="OR"))
        self.assertFalse(judge(checks, "b only", check_logic="AND"))

    def test_task_passes_check_logic(self):
        src = (_P.parent / "task.py").read_text(encoding="utf-8")
        self.assertIn("check_logic=judge.check_logic", src)


if __name__ == "__main__":
    unittest.main()
