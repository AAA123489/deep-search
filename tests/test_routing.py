"""路由与并行调度的回归测试；不需要模型或网络。"""
import unittest

from langgraph.graph import END

from schema import Plan, Step, StepType
from workflow import (batchable_indices, build_graph, continue_after_critic,
                      continue_after_plan_review, continue_after_report_review,
                      continue_to_running_research_team, ready_step_indices)


def make_step(title, kind=StepType.RESEARCH, depends_on=None, done=False):
    return Step(title=title, description=title, step_type=kind,
                depends_on=depends_on or [], execution_res={"summary": "ok"} if done else None)


def make_plan(*steps):
    return Plan(title="测试计划", steps=list(steps))


class PlanReviewRoutingTest(unittest.TestCase):
    def test_feedback_returns_to_planner(self):
        self.assertEqual(continue_after_plan_review({"plan_feedback": "补充缺项", "plan_review_count": 1}),
                         "planner")

    def test_pass_enters_research(self):
        self.assertEqual(continue_after_plan_review({"plan_feedback": "", "plan_review_count": 1}),
                         "research_team")

    def test_limit_forces_pass(self):
        self.assertEqual(continue_after_plan_review({"plan_feedback": "仍有问题", "plan_review_count": 3}),
                         "research_team")


class ReportReviewRoutingTest(unittest.TestCase):
    def test_both_ok_enters_critic(self):
        self.assertEqual(continue_after_report_review(
            {"report_content_ok": True, "report_style_ok": True}), "critic")

    def test_report_level_issue_rewrites(self):
        self.assertEqual(continue_after_report_review(
            {"report_content_ok": False, "report_style_ok": True,
             "report_content_issue": "report", "report_review_count": 1}), "reporter")

    def test_research_level_issue_replans(self):
        self.assertEqual(continue_after_report_review(
            {"report_content_ok": False, "report_style_ok": True,
             "report_content_issue": "research", "report_review_count": 1}), "planner")

    def test_budget_exhausted_ends(self):
        self.assertEqual(continue_after_report_review(
            {"report_content_ok": False, "report_style_ok": True,
             "report_review_count": 3}), END)

    def test_style_issue_rewrites(self):
        self.assertEqual(continue_after_report_review(
            {"report_content_ok": True, "report_style_ok": False,
             "report_review_count": 1}), "reporter")


class CriticRoutingTest(unittest.TestCase):
    def test_passed_ends(self):
        self.assertEqual(continue_after_critic({"critic_passed": True}), END)

    def test_round_limit_ends(self):
        self.assertEqual(continue_after_critic({"critic_passed": False, "critic_round": 3}), END)

    def test_queries_go_to_gap_research(self):
        self.assertEqual(continue_after_critic(
            {"critic_passed": False, "critic_round": 1, "critique_queries": ["q"]}), "gap_research")

    def test_rewrite_returns_to_reporter(self):
        self.assertEqual(continue_after_critic(
            {"critic_passed": False, "critic_round": 1, "critique_queries": []}), "reporter")


class ResearchRoutingTest(unittest.TestCase):
    def test_no_pending_goes_to_reporter(self):
        plan = make_plan(make_step("已完成", done=True))
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "reporter")

    def test_single_research(self):
        plan = make_plan(make_step("检索"))
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "researcher")

    def test_single_processing(self):
        plan = make_plan(make_step("计算", StepType.PROCESSING))
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "coder")

    def test_two_independent_steps_run_in_parallel(self):
        plan = make_plan(make_step("检索 A"), make_step("检索 B"))
        self.assertEqual(ready_step_indices(plan), [0, 1])
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "parallel_research")

    def test_dependent_step_waits(self):
        plan = make_plan(make_step("检索 A"), make_step("基于 A 计算", StepType.PROCESSING, [0]))
        self.assertEqual(ready_step_indices(plan), [0])
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "researcher")

    def test_processing_without_dependency_is_not_batched(self):
        plan = make_plan(make_step("无依赖计算", StepType.PROCESSING), make_step("检索 B"))
        self.assertEqual(ready_step_indices(plan), [0, 1])
        self.assertEqual(batchable_indices(plan), [1])  # 计算步骤留给顺序调度，避免先于检索执行
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "coder")

    def test_processing_with_dependency_can_be_batched(self):
        plan = make_plan(make_step("检索 A", done=True),
                         make_step("计算 1", StepType.PROCESSING, [0]),
                         make_step("计算 2", StepType.PROCESSING, [0]))
        self.assertEqual(batchable_indices(plan), [1, 2])
        self.assertEqual(continue_to_running_research_team({"current_plan": plan}), "parallel_research")


class GraphAssemblyTest(unittest.TestCase):
    def test_parallel_node_registered(self):
        class Dummy:
            def with_structured_output(self, *args, **kwargs):
                return self

        graph = build_graph(Dummy(), None)
        nodes = set(graph.get_graph().nodes)
        self.assertIn("parallel_research", nodes)
        self.assertIn("critic", nodes)


if __name__ == "__main__":
    unittest.main()
