"""AST 沙箱的最小回归测试：验证可用语法与必须拒绝的语法。"""
import unittest
from statistics import median

from python_subset import run_python
from tools import date_diff

FUNCTIONS = {"sum": sum, "len": len, "min": min, "max": max, "median": median, "abs": abs,
             "date_diff": date_diff}


def run(code, values=None):
    return run_python(code, values or {"evidence": []}, FUNCTIONS)


class SandboxAllowedTest(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(run("result = 365*5 + 2 - 7")["result"], 1820)

    def test_floor_div_and_mod(self):
        self.assertEqual(run("result = 6819//4")["result"], 1704)
        self.assertEqual(run("result = 10 % 3")["result"], 1)

    def test_unary_minus(self):
        self.assertEqual(run("result = -68 + 100")["result"], 32)

    def test_list_comprehension(self):
        self.assertEqual(run("result = sum([x*2 for x in [1, 2, 3]])")["result"], 12)

    def test_indexing_and_dict(self):
        self.assertEqual(run("d = {'a': 1}\nresult = d['a'] + 1")["result"], 2)

    def test_whitelisted_function(self):
        self.assertEqual(run("result = median([3, 1, 2])")["result"], 2)

    def test_date_diff(self):
        self.assertEqual(run("result = date_diff(2019, 10, 14, 2024, 10, 7)")["result"], 1820)
        self.assertEqual(run("result = date_diff(2022, 10, 25, 2024, 10, 29)")["result"], 735)

    def test_date_diff_rejects_invalid_date(self):
        with self.assertRaises(ValueError):
            run("result = date_diff(2019, 13, 1, 2024, 10, 7)")


class SandboxRejectedTest(unittest.TestCase):
    def test_rejects_import(self):
        with self.assertRaises(ValueError):
            run("import os")

    def test_rejects_exec(self):
        with self.assertRaises(ValueError):
            run("result = exec('1')")

    def test_rejects_attribute_access(self):
        with self.assertRaises(ValueError):
            run("result = ().__class__")

    def test_rejects_overwriting_input(self):
        with self.assertRaises(ValueError):
            run("evidence = 1")

    def test_rejects_multiline_function(self):
        with self.assertRaises(ValueError):
            run("def f():\n    return 1")


if __name__ == "__main__":
    unittest.main()
