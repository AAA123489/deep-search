"""AST 沙箱的最小回归测试：验证可用语法与必须拒绝的语法。"""
import unittest
from statistics import median

from python_subset import run_python, safe_list, safe_range, safe_set, safe_sorted, safe_tuple
from tools import date_diff

FUNCTIONS = {
    "sum": sum, "len": len, "min": min, "max": max, "median": median, "abs": abs,
    "int": int, "float": float, "str": str, "bool": bool,
    "sorted": safe_sorted, "list": safe_list, "tuple": safe_tuple,
    "set": safe_set, "range": safe_range,
    "date_diff": date_diff,
}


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

    def test_list_comprehension_over_range(self):
        self.assertEqual(run("result = [x*2 for x in range(3)]")["result"], [0, 2, 4])

    def test_indexing_and_dict(self):
        self.assertEqual(run("d = {'a': 1}\nresult = d['a'] + 1")["result"], 2)

    def test_slice_and_int_conversion(self):
        self.assertEqual(run("s = '2023-10-02'\nresult = int(s[0:4])")["result"], 2023)

    def test_comparison_and_boolean(self):
        self.assertIs(run("result = 2023 == 2024")["result"], False)
        self.assertIs(run("result = 2023 < 2024 <= 2024")["result"], True)
        self.assertIs(run("result = (2023 < 2024) and (2 > 1)")["result"], True)
        self.assertIs(run("result = not (1 > 2)")["result"], True)

    def test_sorted_with_keyword(self):
        self.assertEqual(run("result = sorted([3, 1, 2], reverse=True)")["result"], [3, 2, 1])

    def test_bounded_sequence_functions(self):
        self.assertEqual(run("result = list(range(3))")["result"], [0, 1, 2])
        self.assertEqual(run("result = tuple([1, 2])")["result"], (1, 2))

    def test_starred_literal(self):
        self.assertEqual(run("result = [*[1, 2], 3]")["result"], [1, 2, 3])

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
        with self.assertRaisesRegex(ValueError, "可用函数"):
            run("result = exec('1')")

    def test_rejects_attribute_access(self):
        with self.assertRaises(ValueError):
            run("result = ().__class__")

    def test_rejects_method_call(self):
        with self.assertRaisesRegex(ValueError, "白名单函数"):
            run("result = 'a'.upper()")

    def test_rejects_overwriting_input(self):
        with self.assertRaises(ValueError):
            run("evidence = 1")

    def test_rejects_multiline_function(self):
        with self.assertRaises(ValueError):
            run("def f():\n    return 1")

    def test_rejects_pow(self):
        with self.assertRaisesRegex(ValueError, "Pow"):
            run("result = 2 ** 100")

    def test_rejects_huge_range(self):
        with self.assertRaisesRegex(ValueError, "range"):
            run("result = list(range(1000))")

    def test_rejects_bare_expression(self):
        with self.assertRaisesRegex(ValueError, "result ="):
            run("result = 1\nresult")

    def test_rejects_undefined_variable(self):
        with self.assertRaisesRegex(ValueError, "未定义变量"):
            run("result = missing + 1")


class PythonToolTest(unittest.TestCase):
    def setUp(self):
        from tools import python_tool
        self.tool = python_tool({}, [], lambda message: None)

    def test_missing_result_has_actionable_hint(self):
        self.assertIn("result", self.tool.invoke({"code": "x = 1"})["error"])

    def test_set_result_is_rejected(self):
        self.assertIn("set", self.tool.invoke({"code": "result = set([1, 2])"})["error"])

    def test_bare_result_has_actionable_hint(self):
        self.assertIn("result =", self.tool.invoke({"code": "result = 1\nresult"})["error"])


if __name__ == "__main__":
    unittest.main()
