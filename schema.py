"""结构化任务、搜索证据和外层研究状态。整个文件只有数据结构，
没有任何业务逻辑。它定义了各节点之间传什么、
模型必须按什么格式返回、LangGraph 的全局状态长什么样。"""  # 模块说明：本文件只放数据结构定义
from typing import Literal, NotRequired, TypedDict  # NotRequired：TypedDict 里的可选键；TypedDict：声明图的全局状态
from enum import Enum  # 用来定义步骤类型枚举
from pydantic import BaseModel, Field  # BaseModel：数据模型基类；Field：字段约束与描述


class Coordination(BaseModel):  # coordinator 节点的结构化输出
    topic: str = Field(description="可独立理解的研究题目。闲聊或需要澄清时填空字符串。")  # 调研主题；空串表示不需要调研
    reply: str = Field(description="需要直接答复时填写，否则填空字符串。")  # 需要直接回复用户时填这里


class StepType(str, Enum):  # 步骤类型枚举；继承 str 便于序列化和比较
    RESEARCH = "research"  # 检索类任务：搜索 + 读原文
    PROCESSING = "processing"  # 计算类任务：调用 Python 工具


# 模型只列调查清单，执行结果由程序写回。
class PlanItem(BaseModel):  # 计划中的单项任务（草稿态，没有执行结果）
    title: str  # 任务标题
    description: str  # 任务说明
    step_type: StepType  # 任务类型，决定调度到 researcher 还是 coder
    depends_on: list[int] = Field(default_factory=list, description="依赖的前序步骤下标（0 起），用于多跳任务。")


class PlanDraft(BaseModel):  # planner 节点的结构化输出（草稿计划）
    title: str  # 计划标题
    steps: list[PlanItem] = Field(min_length=1, max_length=6)  # 草稿限定 1–6 步


class PlanReview(BaseModel):  # plan_review 节点的结构化输出：计划是否通过
    passed: bool = Field(description="计划是否覆盖用户全部子问题、限制和交付要求。")  # True 表示放行进入执行
    feedback: str = Field(description="未通过时给出可直接指导重规划的意见；通过时填空字符串。")  # 未通过时写回给 planner 当修改依据


class ReportReview(BaseModel):  # report_review 节点的结构化输出：内容与风格分开判定
    style_ok: bool = Field(description="报告是否符合 Markdown 模板。")  # True 表示风格合格
    content_ok: bool = Field(description="报告是否围绕研究主题并覆盖计划结论。")  # True 表示内容合格
    content_issue: Literal["report", "research"] = Field(default="report", description="内容未通过时的问题层级：report 表示证据足够、只需改写报告；research 表示缺资料或计划结论错误、需要重新规划。")
    style_feedback: str = Field(description="风格未通过时的修改意见，否则为空字符串。")  # 风格意见交给 reporter 重写
    content_feedback: str = Field(description="内容未通过时的修改意见，否则为空字符串。")


class Critique(BaseModel):
    passed: bool = Field(description="报告是否通过缺项、矛盾和引用检查。")
    feedback: str = Field(description="无需补查时给 reporter 的修改意见；通过时为空字符串。")
    missing: list[str] = Field(default_factory=list, description="缺失的子问题或结论。")
    contradictions: list[str] = Field(default_factory=list, description="步骤、证据或报告之间的数值、日期、结论冲突。")
    citation_issues: list[str] = Field(default_factory=list, description="引用 ID 不存在、悬空或与结论不符的问题。")
    research_queries: list[str] = Field(default_factory=list, description="需要补查的自包含搜索查询；无需补查时为空列表。")


class Step(PlanItem):  # 执行版步骤：在草稿项基础上增加执行结果
    # None 是待办。即使没有证据，也写入一个带状态的结果。
    execution_res: dict | None = None  # 执行结果；None 表示尚未执行


class Plan(BaseModel):  # 执行版计划，写入图状态
    title: str  # 计划标题
    # 执行版保留任务顺序，每项还能保存本次找到的资料。
    steps: list[Step] = Field(min_length=1, max_length=20)  # 最多 20 步（含多跳依赖与补充查证）


class State(TypedDict):  # LangGraph 全局状态：各节点读写的共享字段
    # 命令行传入的用户原话，Coordinator 从这里接单。
    question: str  # 用户原始输入，必填
    # 本次研究的任务清单，由 Planner 写入。
    current_plan: NotRequired[Plan]  # 可选：规划完成后才有
    # Coordinator 整理出的清楚题目，供 Planner 和报告环节使用。
    research_topic: NotRequired[str]  # 可选：判断为需要调研时才有
    # 交给用户的文字，可以是澄清回复，也可以是带来源的报告。
    final_report: NotRequired[str]  # 可选：流程结束时才有
    # 模型撰写的报告正文；审核只看这部分，程序追加的附录不参与审核。
    report_body: NotRequired[str]  # 可选：reporter 生成正文后才写入
    plan_feedback: NotRequired[str]  # 可选：规划审核意见，planner 据此重规划
    plan_review_count: NotRequired[int]  # 可选：规划审核已执行次数，达到 MAX_REVIEWS 强制放行
    report_feedback: NotRequired[str]  # 可选：报告风格审核意见，reporter 据此重写
    report_review_count: NotRequired[int]  # 可选：报告审核已执行次数，达到 MAX_REVIEWS 强制结束
    report_style_ok: NotRequired[bool]  # 可选：报告风格是否通过
    report_content_ok: NotRequired[bool]  # 可选：报告内容是否通过
    report_content_issue: NotRequired[str]
    report_content_feedback: NotRequired[str]
    critic_round: NotRequired[int]
    critic_passed: NotRequired[bool]
    critic_feedback: NotRequired[str]
    critique_queries: NotRequired[list[str]]
