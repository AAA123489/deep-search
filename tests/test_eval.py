"""评测辅助函数的回归测试：日期/数值解析、断言与离线评测。"""
import unittest
from types import SimpleNamespace

from eval import (TokenCounter, appendix_ids, check_assertions, citation_issues_with_valid,
                  evaluate_offline, extract_dates, extract_numbers, summarize)


class TokenCounterTest(unittest.TestCase):
    def test_usage_metadata_is_summed(self):
        counter = TokenCounter()
        response = SimpleNamespace(llm_output=None, generations=[[SimpleNamespace(
            message=SimpleNamespace(usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}))]])
        counter.on_llm_end(response)
        counter.on_llm_end(response)
        self.assertEqual(counter.as_dict(), {"input": 20, "output": 10, "total": 30})

    def test_llm_output_token_usage(self):
        counter = TokenCounter()
        response = SimpleNamespace(llm_output={"token_usage": {
            "prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10}}, generations=[])
        counter.on_llm_end(response)
        self.assertEqual(counter.as_dict()["total"], 10)


class DateExtractionTest(unittest.TestCase):
    def test_iso_and_chinese_formats(self):
        self.assertIn("2019-10-14", extract_dates("发布于 2019-10-14"))
        self.assertIn("2019-10-14", extract_dates("发布于 2019 年 10 月 14 日"))
        self.assertIn("2027-06", extract_dates("支持到 2027 年 6 月"))

    def test_english_formats(self):
        self.assertIn("2024-12-05", extract_dates("December 5, 2024"))
        self.assertIn("2024-12-05", extract_dates("5 December 2024"))

    def test_version_number_is_not_a_date(self):
        self.assertEqual(extract_dates("Python 3.13.0"), set())


class NumberExtractionTest(unittest.TestCase):
    def test_thousands_separator(self):
        self.assertIn(1820.0, extract_numbers("相差 1,820 天"))

    def test_version_number_is_not_split(self):
        self.assertEqual(extract_numbers("Python 3.13.0"), [])


class AssertionsTest(unittest.TestCase):
    def test_pass(self):
        ok, issues = check_assertions(
            "3.8.0 发布于 2019-10-14，3.13.0 发布于 2024-10-07。",
            {"dates_all": ["2019-10-14", "2024-10-07"], "text_all": ["3.8", "3.13"]})
        self.assertTrue(ok)
        self.assertEqual(issues, [])

    def test_missing_date(self):
        ok, issues = check_assertions("只写了 2019-10-14",
                                      {"dates_all": ["2019-10-14", "2024-10-07"]})
        self.assertFalse(ok)
        self.assertTrue(any("2024-10-07" in issue for issue in issues))

    def test_dynamic_is_manual(self):
        self.assertEqual(check_assertions("任意内容", {"dynamic": True}), (None, []))

    def test_date_prefix_any(self):
        ok, _ = check_assertions("支持至 2027 年 6 月",
                                 {"date_prefixes_any": ["2027-05", "2027-06"]})
        self.assertTrue(ok)


class CitationAndOfflineTest(unittest.TestCase):
    def setUp(self):
        self.item = {
            "id": "02-test",
            "assertions": {"dates_all": ["2019-10-14", "2024-10-07"], "numbers_all": [1820]},
        }
        self.meta = {
            "status": "ok", "error": None, "duration_sec": 1.0, "tokens": {"total": 10},
            "steps": [{"index": 2, "type": "processing", "value": {"diff": 1820}}],
            "verdict": {"report_content_ok": True, "report_style_ok": True, "critic_passed": True},
        }
        self.report = (
            "# 报告\n\n3.8.0 发布于 2019-10-14，3.13.0 发布于 2024-10-07，相差 1820 天 [1-1]。\n\n"
            "## 已读原文\n\n- [1-1](https://example.com)\n"
        )

    def test_appendix_ids(self):
        self.assertEqual(appendix_ids(self.report), {"1-1"})

    def test_citation_check(self):
        self.assertEqual(citation_issues_with_valid("见 [1-1]。", {"1-1"}), [])
        self.assertTrue(citation_issues_with_valid("见 [1-9]。", {"1-1"}))
        self.assertTrue(citation_issues_with_valid("没有引用。", {"1-1"}))

    def test_offline_pass(self):
        row = evaluate_offline(self.item, self.meta, self.report)
        self.assertTrue(row["passed"])
        self.assertTrue(row["core_passed"])
        self.assertEqual(row["program_issues"], [])

    def test_dangling_citation_fails(self):
        report = self.report.replace("天 [1-1]", "天 [1-9]")  # 只改正文，附录仍只有 1-1
        row = evaluate_offline(self.item, self.meta, report)
        self.assertFalse(row["passed"])
        self.assertTrue(any("1-9" in issue for issue in row["program_issues"]))

    def test_critic_failure_keeps_core_pass(self):
        meta = dict(self.meta)
        meta["verdict"] = dict(self.meta["verdict"], critic_passed=False)
        row = evaluate_offline(self.item, meta, self.report)
        self.assertFalse(row["passed"])
        self.assertTrue(row["core_passed"])

    def test_summary_counts(self):
        row = evaluate_offline(self.item, self.meta, self.report)
        summary = summarize([row])
        self.assertEqual(summary["passed"], 1)
        self.assertEqual(summary["pass_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
