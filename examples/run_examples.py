"""批量运行示例问题，保存报告、原始 trace 与结构化元数据。"""
import argparse
import asyncio
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

EXAMPLES = Path(__file__).resolve().parent
ROOT = EXAMPLES.parent
RUNS = EXAMPLES / "runs"
sys.path.insert(0, str(ROOT))

from llm import create_model  # noqa: E402  需先调整 sys.path
from tools import TavilyWeb  # noqa: E402
from workflow import build_graph  # noqa: E402


def load_questions():
    return json.loads((EXAMPLES / "questions.json").read_text(encoding="utf-8"))


def make_trace(lines):
    """把节点的 trace 回调收集到列表，便于同时落盘。"""
    def trace(message):
        lines.append(str(message))
    return trace


def count_prefix(lines, prefix):
    return sum(1 for line in lines if line.startswith(prefix))


def count_python_calls(lines):
    return sum(1 for line in lines
               if line.startswith("python_repl_tool ") and not line.startswith("python_repl_tool ←"))


def count_gap_queries(lines):
    total = 0
    for line in lines:
        match = re.match(r"gap_research → 追加 (\d+) 个补查步骤", line)
        if match:
            total += int(match.group(1))
    return total


def build_meta(item, lines, state, status, error, duration):
    plan = state.get("current_plan")
    steps = []
    if plan is not None:
        for index, step in enumerate(plan.steps, 1):
            result = step.execution_res or {}
            steps.append({
                "index": index,
                "title": step.title,
                "type": step.step_type.value,
                "depends_on": list(step.depends_on),
                "status": result.get("status"),
                "evidence_count": len(result.get("evidence", [])),
                "value": result.get("value"),
                "summary_chars": len(result.get("summary", "")),
            })
    report = state.get("final_report", "")
    return {
        "id": item["id"],
        "category": item["category"],
        "question": item["question"],
        "expected": item.get("expected", ""),
        "checks": item.get("checks", []),
        "status": status,
        "error": error,
        "started_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "duration_sec": round(duration, 1),
        "research_topic": state.get("research_topic", ""),
        "counts": {
            "searches": count_prefix(lines, "web_search "),
            "pages_read": count_prefix(lines, "read_page ← "),
            "python_calls": count_python_calls(lines),
            "plan_reviews": count_prefix(lines, "plan_review →"),
            "report_reviews": count_prefix(lines, "report_review →"),
            "critic_rounds": count_prefix(lines, "critic →"),
            "gap_queries": count_gap_queries(lines),
            "parallel_batches": count_prefix(lines, "parallel_research → 并行"),
            "trace_lines": len(lines),
        },
        "verdict": {
            "plan_review_count": state.get("plan_review_count", 0),
            "plan_feedback": state.get("plan_feedback", ""),
            "report_review_count": state.get("report_review_count", 0),
            "report_content_ok": state.get("report_content_ok"),
            "report_style_ok": state.get("report_style_ok"),
            "critic_round": state.get("critic_round", 0),
            "critic_passed": state.get("critic_passed"),
            "critic_feedback": state.get("critic_feedback", ""),
            "critic_unresolved": state.get("critic_unresolved", []),
            "critic_downgraded": state.get("critic_downgraded", []),
            "replan_count": state.get("replan_count", 0),
        },
        "steps": steps,
        "report_chars": len(report),
    }


async def run_one(model, web, item, timeout):
    lines = []
    started = time.perf_counter()
    state, status, error = {}, "ok", None
    graph = build_graph(model, web, trace=make_trace(lines))
    try:
        state = await asyncio.wait_for(
            graph.ainvoke({"question": item["question"]}, config={"recursion_limit": 200}),
            timeout=timeout,
        )
    except asyncio.TimeoutError:
        status = "timeout"
        error = f"超过 {timeout}s 未完成"
    except Exception as exc:  # 单题失败不影响后续题目
        status = "error"
        error = f"{type(exc).__name__}: {exc}"
    duration = time.perf_counter() - started
    return state, lines, build_meta(item, lines, state, status, error, duration)


def save_run(item, state, lines, meta):
    target = RUNS / item["id"]
    target.mkdir(parents=True, exist_ok=True)
    report = state.get("final_report") or ""
    if not report:
        report = f"# 未生成报告\n\n运行状态：{meta['status']}\n\n{meta['error'] or ''}\n"
    (target / "report.md").write_text(report.rstrip() + "\n", encoding="utf-8")
    (target / "trace.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (target / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


def verdict_text(meta):
    if meta["status"] != "ok":
        return meta["status"]
    verdict = meta["verdict"]
    content = {True: "内容✓", False: "内容✗", None: "内容-"}[verdict["report_content_ok"]]
    style = {True: "风格✓", False: "风格✗", None: "风格-"}[verdict["report_style_ok"]]
    critic = {True: "深审✓", False: "深审✗", None: "深审-"}[verdict["critic_passed"]]
    return f"{content} {style} {critic}"


def write_summary():
    rows = []
    for path in sorted(RUNS.glob("*/meta.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        counts = meta["counts"]
        rows.append(
            f"| {meta['id']} | {meta['category']} | {meta['status']} | "
            f"{meta['duration_sec']} | "
            f"{counts['searches']}/{counts['pages_read']}/{counts['python_calls']} | "
            f"{counts['plan_reviews']} | "
            f"{counts['report_reviews']} | "
            f"{counts['critic_rounds']} | "
            f"{meta['report_chars']} | {verdict_text(meta)} |"
        )
    header = (
        "# 示例运行汇总\n\n"
        f"生成时间：{datetime.now().astimezone().isoformat(timespec='seconds')}\n\n"
        "| ID | 类别 | 状态 | 耗时(s) | 搜索/读页/计算 | 规划审 | 报告审 | 深审轮 | 报告字数 | 审核结论 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
    )
    (EXAMPLES / "summary.md").write_text(header + "\n".join(rows) + "\n", encoding="utf-8")
    return len(rows)


async def main():
    parser = argparse.ArgumentParser(description="批量运行示例问题。")
    parser.add_argument("--only", help="只跑指定 id，逗号分隔。")
    parser.add_argument("--limit", type=int, help="只跑前 N 题。")
    parser.add_argument("--timeout", type=int, default=900, help="单题超时秒数，默认 900。")
    parser.add_argument("--force", action="store_true", help="覆盖已有结果。")
    parser.add_argument("--summary-only", action="store_true", help="只根据已有结果重写汇总。")
    args = parser.parse_args()

    if args.summary_only:
        print(f"汇总已更新：{write_summary()} 题")
        return

    load_dotenv(ROOT / ".env")
    try:
        model = create_model()
        web = TavilyWeb()
    except ValueError as exc:
        sys.exit(f"配置错误：{exc}")

    selected = load_questions()
    if args.only:
        wanted = {part.strip() for part in args.only.split(",") if part.strip()}
        selected = [item for item in selected if item["id"] in wanted]
    if args.limit:
        selected = selected[:args.limit]

    for index, item in enumerate(selected, 1):
        target = RUNS / item["id"] / "report.md"
        if target.exists() and not args.force:
            print(f"[{index}/{len(selected)}] 跳过 {item['id']}（已有结果）", flush=True)
            continue
        print(f"[{index}/{len(selected)}] 运行 {item['id']}：{item['question']}", flush=True)
        state, lines, meta = await run_one(model, web, item, args.timeout)
        save_run(item, state, lines, meta)
        counts = meta["counts"]
        print(
            f"    完成 status={meta['status']} 耗时={meta['duration_sec']}s "
            f"搜索={counts['searches']} 读页={counts['pages_read']} "
            f"计算={counts['python_calls']} 报告={meta['report_chars']}字",
            flush=True,
        )
        if meta["error"]:
            print(f"    错误：{meta['error']}", flush=True)

    print(f"汇总已更新：{write_summary()} 题", flush=True)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    asyncio.run(main())
