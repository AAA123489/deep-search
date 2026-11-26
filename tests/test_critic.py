"""critic 收敛逻辑的回归测试：锚定复核、指纹去重与阻塞级别。"""
import unittest

from schema import Critique, CritiqueIssue
from workflow import (assess_critique, is_grounded, issue_fingerprint,
                      split_new_issues, verify_issue)

QUESTION = "Python 3.13.0 的正式发布日期是哪一天？请给出可回溯的来源。"
REPORT = "Python 3.13.0 于 2024-10-07 正式发布 [1-2]。"
EVIDENCE = {"1-2": {"id": "1-2", "url": "https://example.com",
                    "content": "Python 3.13.0 was released on October 7, 2024."}}
CONTEXT = {"report": REPORT, "question": QUESTION, "evidence": EVIDENCE}


def make_issue(**kwargs):
    values = {"kind": "missing_required", "detail": "问题"}
    values.update(kwargs)
    return CritiqueIssue(**values)


class FingerprintTest(unittest.TestCase):
    def test_punctuation_and_spaces_are_ignored(self):
        self.assertEqual(issue_fingerprint("报告 [1-3] 引用不支持。"),
                         issue_fingerprint("报告[1-3]引用不支持"))

    def test_split_marks_repeats(self):
        seen = {issue_fingerprint("缺少发布时间"): 1}
        new, repeated = split_new_issues(["缺少发布时间", "数值矛盾"], seen)
        self.assertEqual(new, ["数值矛盾"])
        self.assertEqual(repeated, ["缺少发布时间"])

    def test_rephrase_is_still_same_issue(self):
        seen = {issue_fingerprint("缺少 Python 3.13 的发布时间"): 1}
        new, repeated = split_new_issues(["缺少 Python 3.13 发布时间"], seen)
        self.assertEqual(new, [])
        self.assertEqual(repeated, ["缺少 Python 3.13 发布时间"])


class GroundingTest(unittest.TestCase):
    def test_exact_quote_is_grounded(self):
        self.assertTrue(is_grounded("2024-10-07 正式发布", REPORT))

    def test_punctuation_and_spaces_are_ignored(self):
        self.assertTrue(is_grounded("Python3.13.0于2024-10-07", REPORT))

    def test_slight_paraphrase_is_grounded(self):
        self.assertTrue(is_grounded("Python 3.13.0 正式发布日期", QUESTION))

    def test_unrelated_text_is_not_grounded(self):
        self.assertFalse(is_grounded("数据库连接池配置", QUESTION))

    def test_empty_quote_is_not_grounded(self):
        self.assertFalse(is_grounded("", REPORT))


class VerifyIssueTest(unittest.TestCase):
    def test_dangling_citation_blocks(self):
        issue = make_issue(kind="dangling_citation", detail="引用 [9-9] 不存在", evidence_id="9-9")
        self.assertTrue(verify_issue(issue, CONTEXT))

    def test_existing_citation_does_not_block(self):
        issue = make_issue(kind="dangling_citation", detail="引用 [1-2] 原文不支持", evidence_id="1-2")
        self.assertFalse(verify_issue(issue, CONTEXT))

    def test_anchored_contradiction_blocks(self):
        issue = make_issue(kind="contradiction", detail="日期冲突", evidence_id="1-2",
                           report_quote="2024-10-07 正式发布",
                           evidence_quote="released on October 7, 2024")
        self.assertTrue(verify_issue(issue, CONTEXT))

    def test_contradiction_without_evidence_id_is_not_blocking(self):
        issue = make_issue(kind="contradiction", detail="350 天与 11.5 个月不一致",
                           report_quote="约 350 天", evidence_quote="")
        self.assertFalse(verify_issue(issue, CONTEXT))

    def test_contradiction_with_ungrounded_quote_is_not_blocking(self):
        issue = make_issue(kind="contradiction", detail="日期冲突", evidence_id="1-2",
                           report_quote="报告里没有这句话",
                           evidence_quote="released on October 7, 2024")
        self.assertFalse(verify_issue(issue, CONTEXT))

    def test_required_missing_question_blocks(self):
        issue = make_issue(kind="missing_required", detail="未回答发布日期",
                           requirement_quote="正式发布日期是哪一天")
        self.assertTrue(verify_issue(issue, CONTEXT))

    def test_editorial_suggestion_in_blocking_is_downgraded(self):
        issue = make_issue(kind="missing_required", detail="建议补充 python.org 下载页",
                           requirement_quote="建议补充 python.org 下载页")
        self.assertFalse(verify_issue(issue, CONTEXT))

    def test_date_in_detail_is_not_a_citation_id(self):
        issue = make_issue(kind="dangling_citation", detail="报告写的是 2024-10-07，不存在",
                           evidence_id="")
        self.assertFalse(verify_issue(issue, CONTEXT))

    def test_whole_question_as_requirement_is_downgraded(self):
        issue = make_issue(kind="missing_required", detail="缺项", requirement_quote=QUESTION)
        self.assertFalse(verify_issue(issue, CONTEXT))


class AssessCritiqueTest(unittest.TestCase):
    def test_confirmed_blocking_issue_fails(self):
        issue = make_issue(kind="missing_required", detail="未回答发布日期",
                           requirement_quote="正式发布日期是哪一天")
        result = assess_critique(Critique(blocking=[issue]), {}, CONTEXT)
        self.assertFalse(result["passed"])
        self.assertIn("未回答发布日期", result["feedback"])
        self.assertEqual(result["queries"], [])

    def test_repeated_confirmed_issue_converges(self):
        issue = make_issue(kind="missing_required", detail="未回答发布日期",
                           requirement_quote="正式发布日期是哪一天")
        first = assess_critique(Critique(blocking=[issue]), {}, CONTEXT)
        second = assess_critique(Critique(blocking=[issue]), first["seen"], CONTEXT)
        self.assertTrue(second["passed"])  # 同一问题不再阻塞
        self.assertEqual(second["unresolved"], ["未回答发布日期"])

    def test_suggestions_are_not_blocking(self):
        result = assess_critique(Critique(suggestions=["建议把引用放到句尾"]), {}, CONTEXT)
        self.assertTrue(result["passed"])
        self.assertEqual(result["feedback"], "")

    def test_editorial_issue_in_blocking_is_downgraded(self):
        issue = make_issue(kind="missing_required", detail="建议补充下载页",
                           requirement_quote="建议补充下载页")
        result = assess_critique(Critique(blocking=[issue]), {}, CONTEXT)
        self.assertTrue(result["passed"])
        self.assertEqual(result["downgraded"], ["建议补充下载页"])

    def test_new_query_blocks_once(self):
        result = assess_critique(Critique(research_queries=["Python 3.13 release date"]), {}, CONTEXT)
        self.assertFalse(result["passed"])
        self.assertEqual(result["queries"], ["Python 3.13 release date"])

    def test_repeated_query_does_not_loop(self):
        first = assess_critique(Critique(research_queries=["Python 3.13 release date"]), {}, CONTEXT)
        second = assess_critique(Critique(research_queries=["Python 3.13 release date"]),
                                 first["seen"], CONTEXT)
        self.assertTrue(second["passed"])

    def test_placeholder_suggestion_ignored(self):
        result = assess_critique(Critique(suggestions=["无"]), {}, CONTEXT)
        self.assertTrue(result["passed"])

    def test_suggestions_are_included_when_blocking(self):
        issue = make_issue(kind="dangling_citation", detail="引用 [9-9] 不存在", evidence_id="9-9")
        result = assess_critique(Critique(blocking=[issue], suggestions=["顺便调整段落"]), {}, CONTEXT)
        self.assertIn("引用 [9-9] 不存在", result["feedback"])
        self.assertIn("顺便调整段落", result["feedback"])


if __name__ == "__main__":
    unittest.main()
