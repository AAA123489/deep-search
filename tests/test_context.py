"""证据截断的回归测试：引用来源保留全文，未引用来源压缩，原计划不被修改。"""
import unittest

from schema import Plan, Step, StepType
from workflow import compact_evidence, compact_steps, set_step_result, trim_content


class TrimContentTest(unittest.TestCase):
    def test_short_content_unchanged(self):
        self.assertEqual(trim_content("短文本", 100), "短文本")

    def test_long_content_keeps_numeric_line_after_cut(self):
        content = "开头" + "x" * 600 + "\n发布日期：2024-10-07\n" + "尾" * 100
        trimmed = trim_content(content, 100)
        self.assertTrue(trimmed.startswith(content[:100]))
        self.assertIn("2024-10-07", trimmed)
        self.assertLess(len(trimmed), len(content))


class CompactStepsTest(unittest.TestCase):
    def setUp(self):
        self.cited = "a" * 3000
        self.uncited = "b" * 3000
        self.step = Step(
            title="检索", description="检索", step_type=StepType.RESEARCH,
            execution_res={
                "summary": "摘要",
                "value": 1820,
                "status": "done",
                "evidence": [
                    {"id": "1-1", "url": "https://a", "content": self.cited},
                    {"id": "1-2", "url": "https://b", "content": self.uncited},
                ],
            },
        )
        self.plan = Plan(title="计划", steps=[self.step])

    def test_cited_source_keeps_full_text(self):
        steps = compact_steps(self.plan, per_source=200, report="见 [1-1]。")
        evidence = steps[0]["execution_res"]["evidence"]
        self.assertEqual(evidence[0]["content"], self.cited)

    def test_uncited_source_is_trimmed(self):
        steps = compact_steps(self.plan, per_source=200, report="见 [1-1]。")
        evidence = steps[0]["execution_res"]["evidence"]
        self.assertLessEqual(len(evidence[1]["content"]), 200)

    def test_summary_and_value_survive(self):
        steps = compact_steps(self.plan, per_source=200, report="")
        self.assertEqual(steps[0]["execution_res"]["summary"], "摘要")
        self.assertEqual(steps[0]["execution_res"]["value"], 1820)
        self.assertEqual(steps[0]["execution_res"]["status"], "done")

    def test_original_plan_not_mutated(self):
        compact_steps(self.plan, per_source=200, report="")
        self.assertEqual(self.step.execution_res["evidence"][0]["content"], self.cited)
        self.assertEqual(self.step.execution_res["evidence"][1]["content"], self.uncited)

    def test_compact_evidence_returns_copies(self):
        rows = [{"id": "1-1", "content": "x" * 500}]
        compacted = compact_evidence(rows, 100)
        compacted[0]["content"] = "changed"
        self.assertEqual(rows[0]["content"], "x" * 500)


class StepResultTest(unittest.TestCase):
    def test_set_step_result_returns_new_plan(self):
        plan = Plan(title="计划", steps=[Step(title="检索", description="", step_type=StepType.RESEARCH)])
        updated = set_step_result(plan, 0, {"summary": "done"})
        self.assertIsNone(plan.steps[0].execution_res)
        self.assertEqual(updated.steps[0].execution_res, {"summary": "done"})


if __name__ == "__main__":
    unittest.main()
