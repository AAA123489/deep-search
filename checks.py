"""报告的程序化校验：引用 ID 是否悬空，计算值是否真正进入报告。

这里只做确定性的检查，不做语义判断；语义层面的缺项、矛盾仍交给 critic。
"""  # 模块说明：报告审核前的硬校验
import re  # 提取引用 ID 与数值

CITATION_ID = re.compile(r"\[(\d+-\d+)\](?!\()")  # [1-2] 形式；后面紧跟 ( 的是 Markdown 链接，不算引用
NUMERIC = re.compile(r"-?\d+(?:\.\d+)?")  # 普通数字（含小数与负号）


def evidence_ids(plan):  # 汇总计划中所有步骤已取得的证据 ID
    ids = set()
    for step in plan.steps:
        for row in (step.execution_res or {}).get("evidence", []):
            identifier = row.get("id")
            if identifier:
                ids.add(identifier)
    return ids


def cited_ids(text):  # 提取正文里的 [步骤号-序号] 引用
    return CITATION_ID.findall(text or "")


def _normalize(text):  # 去掉千分位与空白，避免 “1,820” 与 “1820” 对不上
    return (text or "").replace(",", "").replace("，", "").replace(" ", "")


def _tokens(value):  # 一个值可能有多种等价写法：1,820 / 1820、0.8113 / 81.13%
    if isinstance(value, float):
        tokens = {str(value), f"{value:.6g}"}
        if value.is_integer() and abs(value) < 1e15:  # 735.0 也应匹配 “735”
            tokens.add(str(int(value)))
        else:
            tokens.add(f"{value:.10f}".rstrip("0").rstrip("."))
        if 0 <= value <= 1:  # 比例值允许报告写成百分比
            tokens.add(f"{value * 100:g}")
        return {token for token in tokens if token}
    return {str(value)}


def _present(text, token):  # 判断某个写法是否出现在（已归一化的）报告里
    token = _normalize(token)
    if not token:
        return True
    if NUMERIC.fullmatch(token):  # 数字用边界匹配，避免 182 命中 1820
        return re.search(rf"(?<![\d.]){re.escape(token)}(?![\d.])", text) is not None
    return token in text


def _leaves(value):  # 把标量/列表/字典摊平成标量，字典有 answer 时只认 answer
    if isinstance(value, bool) or value is None:
        return []
    if isinstance(value, (int, float, str)):
        return [value]
    if isinstance(value, dict):
        if "answer" in value:
            return _leaves(value["answer"])
        return [leaf for item in value.values() for leaf in _leaves(item)]
    if isinstance(value, (list, tuple)):
        return [leaf for item in value for leaf in _leaves(item)]
    return []


def value_issues(report, plan):  # 每个计算步骤至少要有一个结果值进入报告
    text = _normalize(report)
    issues = []
    for step in plan.steps:
        leaves = _leaves((step.execution_res or {}).get("value"))
        if leaves and not any(_present(text, token) for leaf in leaves for token in _tokens(leaf)):
            preview = "、".join(str(leaf) for leaf in leaves[:3])
            issues.append(f"步骤「{step.title}」的计算结果未进入报告（如 {preview}）")
    return issues


def citation_issues(report, plan):  # 引用必须存在于证据表；有证据时正文至少要引用一次
    valid = evidence_ids(plan)
    cited = cited_ids(report)
    issues = []
    dangling = sorted({identifier for identifier in cited if identifier not in valid})
    if dangling:
        issues.append("引用 ID 不存在：" + "、".join(dangling))
    if valid and not cited:
        issues.append("报告正文没有使用任何来源引用")
    return issues


def audit_report(report, plan):  # 汇总所有程序校验问题；空列表表示通过
    return citation_issues(report, plan) + value_issues(report, plan)
