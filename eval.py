"""机器评测：预期答案、引用与计算值、通过率、耗时和 token。

两种模式：
- 默认在线运行示例问题，跑完立即校验；
- --from-runs 只读取 examples/runs 里已有的报告与元数据，不需要 API Key。

评测口径分两层：答案 + 程序校验 + 报告审核是一层，加入 critic 深审是最终层；
两层分开统计，避免把「审核口味」和「事实正确性」混成一个通过率。
"""
import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv
from langchain_core.callbacks import BaseCallbackHandler

from checks import audit_report, cited_ids, value_issues  # 复用报告校验逻辑
from llm import create_model
from tools import TavilyWeb
from workflow import build_graph

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples"
RUNS = EXAMPLES / "runs"

MONTHS = {name: index for index, name in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
ISO_DATE = re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)")
CN_DATE = re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月(?:\s*(\d{1,2})\s*日)?")
DMY_DATE = re.compile(r"(?<!\d)(\d{1,2})\s+([A-Za-z]{3,9})\.?\s+(\d{4})(?!\d)")
MDY_DATE = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})")
NUMBER = re.compile(r"(?<![\d.])-?\d+(?:\.\d+)?(?![\d.])")  # 避开版本号 3.13.0 里的片段
APPENDIX_ID = re.compile(r"^- \[(\d+-\d+)\]\(https?://", re.M)
APPENDIX_SPLIT = "\n\n## 已读原文"


class TokenCounter(BaseCallbackHandler):  # 汇总每次模型调用上报的 usage
    def __init__(self):
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0

    def on_llm_end(self, response, **kwargs):
        usage = None
        output = getattr(response, "llm_output", None) or {}
        usage = output.get("token_usage") or output.get("usage")
        if not usage:  # 新版模型把 usage 放在消息的 usage_metadata 里
            for generations in getattr(response, "generations", []) or []:
                for generation in generations:
                    message = getattr(generation, "message", None)
                    usage = getattr(message, "usage_metadata", None) if message else None
                    if usage:
                        break
                if usage:
                    break
        if not usage:
            return
        input_tokens = int(usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0)
        output_tokens = int(usage.get("output_tokens", usage.get("completion_tokens", 0)) or 0)
        total = int(usage.get("total_tokens", 0) or 0)
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.total_tokens += total or (input_tokens + output_tokens)

    def as_dict(self):
        return {"input": self.input_tokens, "output": self.output_tokens, "total": self.total_tokens}


def load_questions():
    return json.loads((EXAMPLES / "questions.json").read_text(encoding="utf-8"))


def normalize_text(text):
    return re.sub(r"[\s，,。；;：:（）()]+", "", text or "").lower()


def extract_dates(text):
    found = set()

    def add(y, m, d=None):
        try:
            year, month = int(y), int(m)
            day = int(d) if d is not None else None
        except (TypeError, ValueError):
            return
        if not (1 <= month <= 12) or (day is not None and not 1 <= day <= 31):
            return
        found.add(f"{year:04d}-{month:02d}" + (f"-{day:02d}" if day is not None else ""))

    for match in ISO_DATE.finditer(text or ""):
        add(*match.groups())
    for match in CN_DATE.finditer(text or ""):
        add(*match.groups())
    for match in DMY_DATE.finditer(text or ""):
        day, month, year = match.groups()
        add(year, MONTHS.get(month[:3].lower(), 0), day)
    for match in MDY_DATE.finditer(text or ""):
        month, day, year = match.groups()
        add(year, MONTHS.get(month[:3].lower(), 0), day)
    return found


def extract_numbers(text):
    cleaned = (text or "").replace(",", "").replace("，", "")
    return [float(token) for token in NUMBER.findall(cleaned)]


def extract_years(text):
    return {int(year) for year in re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", text or "")}


def check_assertions(report, assertions):
    """返回 (answer_ok, issues)；dynamic 题无法机器判定，返回 (None, [])。"""
    assertions = assertions or {}
    if assertions.get("dynamic"):
        return None, []
    text = report or ""
    normalized = normalize_text(text)
    dates = extract_dates(text)
    numbers = extract_numbers(text)
    years = extract_years(text)
    issues = []
    for expected in assertions.get("dates_all", []):
        if expected not in dates:
            issues.append(f"缺少日期 {expected}")
    for prefix in assertions.get("date_prefixes_all", []):
        if not any(date.startswith(prefix) for date in dates):
            issues.append(f"缺少 {prefix} 的日期")
    prefixes_any = assertions.get("date_prefixes_any", [])
    if prefixes_any and not any(date.startswith(prefix) for prefix in prefixes_any for date in dates):
        issues.append("缺少任一月份的日期：" + "/".join(prefixes_any))
    for expected in assertions.get("numbers_all", []):
        target = float(expected)
        if not any(abs(value - target) <= 1e-9 for value in numbers):
            issues.append(f"缺少数值 {expected:g}")
    for expected in assertions.get("years_all", []):
        if int(expected) not in years:
            issues.append(f"缺少年份 {expected}")
    for expected in assertions.get("text_all", []):
        if normalize_text(expected) not in normalized:
            issues.append(f"缺少文本 {expected}")
    for group in assertions.get("text_any", []):
        if not any(normalize_text(option) in normalized for option in group):
            issues.append("缺少任一表述：" + "/".join(group))
    for forbidden in assertions.get("text_none", []):
        if normalize_text(forbidden) in normalized:
            issues.append(f"出现不应有的表述 {forbidden}")
    return not issues, issues


def split_appendix(report):
    return (report or "").split(APPENDIX_SPLIT, 1)[0]


def appendix_ids(report):
    return set(APPENDIX_ID.findall(report or ""))


def citation_issues_with_valid(body, valid_ids):
    cited = cited_ids(body)
    issues = []
    dangling = sorted(set(cited) - set(valid_ids))
    if dangling:
        issues.append("引用 ID 不存在：" + "、".join(dangling))
    if valid_ids and not cited:
        issues.append("报告正文没有使用任何来源引用")
    return issues


def verdict_gates(meta_or_state, online):
    if online:
        return (meta_or_state.get("report_content_ok") is not False,
                meta_or_state.get("report_style_ok") is not False,
                meta_or_state.get("critic_passed") is not False)
    verdict = meta_or_state.get("verdict") or {}
    return (verdict.get("report_content_ok") is not False,
            verdict.get("report_style_ok") is not False,
            verdict.get("critic_passed") is not False)


def make_row(item, status, error, duration, tokens, answer_ok, answer_issues,
             program_issues, report_ok, style_ok, critic_ok, counts):
    passed = (status == "ok" and answer_ok is not False and not program_issues
              and report_ok and style_ok and critic_ok)
    core_passed = (status == "ok" and answer_ok is not False and not program_issues
                   and report_ok and style_ok)
    reasons = list(answer_issues) + list(program_issues)
    if not report_ok:
        reasons.append("内容审核未过")
    if not style_ok:
        reasons.append("风格审核未过")
    if not critic_ok:
        reasons.append("深审未过")
    if error:
        reasons.append(error)
    return {
        "id": item["id"],
        "status": status,
        "answer_ok": answer_ok,
        "program_issues": list(program_issues),
        "report_ok": report_ok,
        "style_ok": style_ok,
        "critic_ok": critic_ok,
        "passed": passed,
        "core_passed": core_passed,
        "duration_sec": round(duration, 1) if duration is not None else None,
        "tokens": tokens,
        "counts": counts,
        "reasons": reasons,
    }


def evaluate_state(item, state, lines, duration, tokens, status, error):
    report = state.get("final_report", "")
    body = state.get("report_body")
    if body is None:
        body = split_appendix(report)
    plan = state.get("current_plan")
    program_issues = audit_report(body, plan) if plan is not None else ["没有生成计划"]
    answer_ok, answer_issues = check_assertions(body, item.get("assertions"))
    report_ok, style_ok, critic_ok = verdict_gates(state, online=True)
    return make_row(item, status, error, duration, tokens, answer_ok, answer_issues,
                    program_issues, report_ok, style_ok, critic_ok, count_lines(lines))


def evaluate_offline(item, meta, report):
    body = split_appendix(report)
    answer_ok, answer_issues = check_assertions(body, item.get("assertions"))
    valid_ids = appendix_ids(report)
    citation_issues = citation_issues_with_valid(body, valid_ids)
    steps = [SimpleNamespace(title=f"步骤{s.get('index')}",
                             execution_res={"value": s.get("value")})
             for s in meta.get("steps", []) if s.get("type") == "processing"]
    value_problems = value_issues(body, SimpleNamespace(steps=steps))
    program_issues = citation_issues + value_problems
    report_ok, style_ok, critic_ok = verdict_gates(meta, online=False)
    return make_row(item, meta.get("status", "unknown"), meta.get("error"), meta.get("duration_sec"),
                    meta.get("tokens"), answer_ok, answer_issues, program_issues,
                    report_ok, style_ok, critic_ok, meta.get("counts") or {})


def count_lines(lines):
    def count(prefix):
        return sum(1 for line in lines if line.startswith(prefix))
    return {
        "searches": count("web_search "),
        "pages_read": count("read_page ← "),
        "python_calls": sum(1 for line in lines if line.startswith("python_repl_tool ")
                            and not line.startswith("python_repl_tool ←")),
        "plan_reviews": count("plan_review →"),
        "report_reviews": count("report_review →"),
        "critic_rounds": count("critic →"),
        "parallel_batches": count("parallel_research → 并行"),
    }


async def run_one(model, web, item, timeout):
    lines = []
    counter = TokenCounter()
    graph = build_graph(model, web, trace=lambda message: lines.append(str(message)))
    started = time.perf_counter()
    status, error, state = "ok", None, {}
    try:
        state = await asyncio.wait_for(
            graph.ainvoke({"question": item["question"]},
                          config={"recursion_limit": 200, "callbacks": [counter]}),
            timeout=timeout,
        )
    except asyncio.TimeoutError:
        status, error = "timeout", f"超过 {timeout}s 未完成"
    except Exception as exc:  # 单题失败不中断整批评测
        status, error = "error", f"{type(exc).__name__}: {exc}"
    duration = time.perf_counter() - started
    return evaluate_state(item, state, lines, duration, counter.as_dict(), status, error)


def evaluate_runs(selected):
    rows = []
    for item in selected:
        target = RUNS / item["id"]
        meta_path, report_path = target / "meta.json", target / "report.md"
        if not meta_path.exists() or not report_path.exists():
            rows.append(make_row(item, "missing", "没有运行结果", None, None,
                                 False, ["没有运行结果"], [], False, False, False, {}))
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        report = report_path.read_text(encoding="utf-8")
        rows.append(evaluate_offline(item, meta, report))
    return rows


def mark(value):
    return "n/a" if value is None else ("✓" if value else "✗")


def print_table(rows):
    print("| ID | 答案 | 引用/数值 | 内容 | 风格 | 深审 | 最终 | 耗时(s) | tokens | 备注 |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in rows:
        tokens = row["tokens"] or {}
        note = "；".join(row["reasons"])[:80].replace("|", "/").replace("\n", " ")
        print(f"| {row['id']} | {mark(row['answer_ok'])} | "
              f"{'✓' if not row['program_issues'] else '✗'} | "
              f"{'✓' if row['report_ok'] else '✗'} | {'✓' if row['style_ok'] else '✗'} | "
              f"{'✓' if row['critic_ok'] else '✗'} | {'✓' if row['passed'] else '✗'} | "
              f"{row['duration_sec'] if row['duration_sec'] is not None else '-'} | "
              f"{tokens.get('total', '-')} | {note} |")


def summarize(rows):
    total = len(rows)
    passed = sum(1 for row in rows if row["passed"])
    core = sum(1 for row in rows if row["core_passed"])
    manual = sum(1 for row in rows if row["answer_ok"] is None)
    return {
        "total": total,
        "passed": passed,
        "pass_rate": round(passed / total, 3) if total else 0.0,
        "core_passed": core,
        "core_pass_rate": round(core / total, 3) if total else 0.0,
        "manual_answer": manual,
    }


def select(questions, only, limit):
    selected = questions
    if only:
        wanted = {part.strip() for part in only.split(",") if part.strip()}
        selected = [item for item in selected if item["id"] in wanted]
    if limit:
        selected = selected[:limit]
    return selected


async def main():
    parser = argparse.ArgumentParser(description="评测预期答案、引用与计算值。")
    parser.add_argument("--only", help="只跑指定 id，逗号分隔。")
    parser.add_argument("--limit", type=int, help="只跑前 N 题。")
    parser.add_argument("--timeout", type=int, default=900, help="单题超时秒数，默认 900。")
    parser.add_argument("--from-runs", action="store_true", help="只评已有 examples/runs，不调用模型。")
    parser.add_argument("--json", type=Path, help="把逐题结果与汇总写入 JSON。")
    parser.add_argument("--min-pass", type=float, help="通过率低于该值时以退出码 1 结束，例如 0.8。")
    args = parser.parse_args()

    selected = select(load_questions(), args.only, args.limit)
    if args.from_runs:
        rows = evaluate_runs(selected)
    else:
        load_dotenv(ROOT / ".env")
        try:
            model, web = create_model(), TavilyWeb()
        except ValueError as exc:
            sys.exit(f"配置错误：{exc}")
        rows = []
        for index, item in enumerate(selected, 1):
            print(f"[{index}/{len(selected)}] 运行 {item['id']} ...", flush=True)
            rows.append(await run_one(model, web, item, args.timeout))

    print_table(rows)
    summary = summarize(rows)
    print(f"\n答案 + 程序校验 + 报告审核：{summary['core_passed']}/{summary['total']}"
          f"（{summary['core_pass_rate']:.0%}）")
    print(f"加入 critic 深审后的最终通过：{summary['passed']}/{summary['total']}"
          f"（{summary['pass_rate']:.0%}）")
    if summary["manual_answer"]:
        print(f"其中 {summary['manual_answer']} 题答案需人工判断（dynamic），按其余门槛计入。")

    if args.json:
        args.json.write_text(json.dumps({"summary": summary, "rows": rows},
                                        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.min_pass is not None and summary["pass_rate"] < args.min_pass:
        sys.exit(1)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    asyncio.run(main())
