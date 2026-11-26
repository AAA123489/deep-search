"""报告程序化校验的回归测试：引用 ID、计算值与 Markdown 链接边界。"""
import unittest

from checks import audit_report, citation_issues, value_issues
from schema import Plan, Step, StepType


def make_step(title, evidence=None, value=None):
    return Step(title=title, description="", step_type=StepType.RESEARCH,
                execution_res={"evidence": evidence or [], "value": value})


def make_plan(*steps):
    return Plan(title="测试计划", steps=list(steps))


class CitationIssuesTest(unittest.TestCase):
    def setUp(self):
        self.plan = make_plan(make_step("检索", [{"id": "1-1", "url": "https://example.com"}]))

    def test_valid_citation(self):
        self.assertEqual(citation_issues("见 [1-1]。", self.plan), [])

    def test_dangling_citation(self):
        issues = citation_issues("见 [1-9]。", self.plan)
        self.assertTrue(any("1-9" in issue for issue in issues))

    def test_markdown_link_is_not_a_citation(self):
        issues = citation_issues("[1-1](https://example.com)", self.plan)
        self.assertTrue(any("没有使用" in issue for issue in issues))

    def test_link_does_not_hide_a_real_citation(self):
        self.assertEqual(citation_issues("见 [1-1](https://example.com) 和 [1-1]。", self.plan), [])

    def test_no_evidence_allows_no_citation(self):
        plan = make_plan(make_step("无证据"))
        self.assertEqual(citation_issues("没有引用。", plan), [])


class ValueIssuesTest(unittest.TestCase):
    def test_scalar_value_with_thousands_separator(self):
        plan = make_plan(make_step("计算", value=1820))
        self.assertEqual(value_issues("相差 1,820 天。", plan), [])

    def test_missing_scalar_value(self):
        plan = make_plan(make_step("计算", value=1820))
        self.assertTrue(any("1820" in issue for issue in value_issues("没有数字。", plan)))

    def test_container_value_needs_one_leaf(self):
        plan = make_plan(make_step("计算", value=[-544, 187, 6.1]))
        self.assertEqual(value_issues("剩余 187 天。", plan), [])

    def test_container_value_completely_ignored(self):
        plan = make_plan(make_step("计算", value=[-544, 187]))
        self.assertTrue(value_issues("完全没有计算结果。", plan))

    def test_answer_key_takes_precedence(self):
        plan = make_plan(make_step("计算", value={"answer": 735, "detail": 999}))
        self.assertEqual(value_issues("相差 735 天。", plan), [])

    def test_boolean_value_is_skipped(self):
        plan = make_plan(make_step("计算", value=False))
        self.assertEqual(value_issues("没有数字。", plan), [])

    def test_integral_float_matches_integer(self):
        plan = make_plan(make_step("计算", value=735.0))
        self.assertEqual(value_issues("相差 735 天。", plan), [])

    def test_float_alternative_formats(self):
        plan = make_plan(make_step("计算", value=0.00001))
        self.assertEqual(value_issues("误差约 0.00001。", plan), [])
        plan = make_plan(make_step("计算", value=0.8113))
        self.assertEqual(value_issues("已过 81.13%。", plan), [])


class AuditReportTest(unittest.TestCase):
    def test_combines_checks(self):
        plan = make_plan(make_step("检索", [{"id": "1-1", "url": "u"}], 1820))
        issues = audit_report("见 [1-9]，相差 1820 天。", plan)
        self.assertTrue(any("1-9" in issue for issue in issues))
        self.assertFalse(any("1820" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
