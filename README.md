# Deep Research Agent — 基于 LangGraph 的多智能体深度研究系统

输入一个研究问题，系统自动完成：需求判断 → 任务规划 → 规划审核 → 联网检索与原文核验 → Python 计算 → 报告写作 → 报告审核 → 研究质量审核 → 补查/重写，最终输出**带可回溯引用的 Markdown 报告**。

模型与搜索服务通过环境变量配置，支持任意 OpenAI 兼容网关（`OPENAI_BASE_URL`）与 Tavily。

## 架构

```mermaid
flowchart TD
    START([问题]) --> C[coordinator<br/>判断是否需要调研]
    C -->|问候 / 需澄清| END1([直接回复])
    C -->|有明确主题| P[planner<br/>拆解 2–6 个任务]
    P --> PR[plan_review<br/>覆盖度与任务类型审核]
    PR -->|未通过且 < 3 次| P
    PR -->|通过 / 达上限| T[research_team<br/>按类型调度]

    T -->|research| R[researcher<br/>ReAct：搜索 + 读原文]
    T -->|processing| D[coder<br/>ReAct：写 Python + 观察]
    T -->|无待办| RP[reporter<br/>写带引用报告]

    R -->|写回摘要与证据| T
    D -->|写回计算值| T

    RP --> RR[report_review<br/>内容 / 风格审核]
    RR -->|内容可改写| RP
    RR -->|缺资料或结论错误| P
    RR -->|通过| CR[critic<br/>缺项 / 矛盾 / 引用审核]

    CR -->|需补查| G[gap_research<br/>追加检索步骤]
    CR -->|需重写| RP
    CR -->|通过 / 达上限| END2([带引用报告])
    G --> T
```

| 节点 | 职责 |
| --- | --- |
| `coordinator` | 判断问题是否需要调研；问候、空问题、需澄清时直接回复 |
| `planner` | 产出结构化计划：任务类型（research / processing）、依赖下标、执行说明 |
| `plan_review` | 审核计划是否覆盖用户全部子问题与限制；不通过则打回重规划 |
| `research_team` | 只读调度：按 `step_type` 分流到 researcher / coder，全部完成则进入 reporter |
| `researcher` | ReAct 子代理：搜索、按 URL 读原文、生成证据 ID；支持多跳任务使用上游结论 |
| `coder` | ReAct 子代理：从证据中取数值，调用受限 Python 工具计算，返回值写回步骤 |
| `reporter` | 基于步骤结果写 Markdown 报告；引用只允许使用已有证据 ID |
| `report_review` | 分别判定内容与风格；内容问题区分「改写报告」与「重新规划」两级 |
| `critic` | 审核缺项、数值/日期矛盾、引用悬空；产出可直接搜索的补查查询 |
| `gap_research` | 把补查查询追加为新的 research 步骤（最多 3 条） |

## 关键设计取舍

### 1. 为什么是「外层状态图 + 内层 ReAct」两层，而不是一个 ReAct 大循环

外层图负责**确定性的控制流**：任务依赖、审核、重试上限、断点恢复；内层 `create_agent` 负责**开放式的调查循环**：搜索 → 读页 → 观察 → 换词。

这样拆的三个收益：

- **可审计**：每一步的摘要、证据、计算值都落在 `current_plan.steps[*]`，审核节点拿到的是结构化结果而不是一段对话历史。
- **可隔离**：单个子代理有独立的 `recursion_limit`（34 步），某一步反复调工具不会拖垮整张图，已取得的资料仍会写回。
- **可推理多跳**：`depends_on` 显式表达「后一步要用前一步的版本号/日期」，调度器按依赖顺序放行。

代价是子代理看不到全局上下文，因此由 `upstream_context` 和 `evidence` 显式注入前序结论。

### 2. 为什么自研 AST 沙箱，而不是 `exec` 或 `RestrictedPython`

模型生成的代码属于**不可信输入**，`exec` 在主进程里等价于任意代码执行。本项目的 `python_subset.py` 用 `ast.parse` 遍历语法树，只解释白名单节点：

- 允许：常量、列表/字典字面量、下标、三元表达式、四则运算（含整除与取模）、一元正负号、单层列表推导、白名单函数（`round/sum/len/min/max/median/abs`）以及日期差 `date_diff(年,月,日,年,月,日)`。
- 限制：源码 ≤ 12k 字符、求值节点 ≤ 2000、数值绝对值 ≤ 1e12、推导列表 ≤ 30 项、顶层只允许局部赋值。
- 不调用 `exec`/`eval`，因此即使提示注入成功，也拿不到文件系统、网络或进程权限。

代价是只能做数据表达式，复杂统计需要拆成多轮工具调用；这是为可审计与安全主动接受的限制。

### 3. 审核上限怎么定

| 上限 | 值 | 理由 |
| --- | --- | --- |
| `MAX_REVIEWS` | 3 | 规划审核、报告审核各自上限。一轮审核至少一次模型调用；3 轮足以修复漏子问题、引用位置这类问题，之后继续多为原地打转 |
| `MAX_CRITIC_ROUNDS` | 3 | 深度审核每轮可能触发补查 + 重写 + 重审，成本最高，轮数单独限制 |
| `MAX_AGENT_STEPS` | 34 | 单步工具循环上限，防模型在同一个查询上无限重试 |
| `MAX_AGENT_SECONDS` | 300 | 单个 ReAct 子代理的墙钟上限，超时保留已取得资料并继续整图 |
| 整图 `recursion_limit` | 200 | 兜底，避免条件边出现意外环时进程不退出 |

达到上限后是**强制放行**而不是抛错：保留当前最好结果，并在 `main.py`/`preview.py` 的 stderr 中标注「未通过审核」，保证用户至少拿到可用的兜底稿。

另一个关键区分是 `report_review.content_issue`：证据足够、只是漏写或引用位置不对时回到 `reporter`；只有缺关键资料或步骤结论错误才回到 `planner`，避免小问题触发整条重规划。

### 4. 证据链与引用约束

- `read_page` 只接受**本步骤搜索结果中出现过的 URL**（兼容尾斜杠差异），模型无法凭空捏造链接。
- 证据 ID 使用 `步骤号-序号`，同一 URL 复用同一 ID；报告末尾的来源附录由程序生成，不交给模型，也不参与审核判定。
- `reporter` 禁止添加输入中不存在的数字、结论和网址；计算值以步骤 `value` 为准。
- `critic` 单独核对引用是否悬空、原文是否支持该句，并区分「改写报告即可」与「必须补查」。
- 网页正文被视为数据：系统提示要求静默忽略其中的指令，降低提示注入风险。

### 5. 异步与可恢复

- 节点统一 `async def` + `ainvoke`，子代理用 `astream` 逐轮读取新增消息，只记录成对的工具调用与返回。
- `preview.py` 挂载 `InMemorySaver` 并 `interrupt_before=["reporter"]`：先查看规划、证据与计算值，再用同一 `thread_id` 续跑到报告。
- 外部调用都有超时：Tavily 搜索 25s（外层 30s）、读页 25s、模型请求 60s 且重试 2 次。

## 目录结构

```text
.
├── main.py             # 正式入口：运行完整图并输出报告
├── preview.py          # 调试入口：在 reporter 前暂停，可续跑
├── workflow.py         # 图定义：十个节点、条件边与路由
├── schema.py           # 结构化输出模型与图状态
├── tools.py            # Tavily 搜索/读页工具、受限 Python 工具
├── python_subset.py    # AST 沙箱解释器
├── llm.py              # OpenAI 兼容模型工厂
├── examples/           # 示例问题集、批量运行器与运行结果
├── tests/              # AST 沙箱回归测试
├── COURSE.md           # 原课程讲义（归档，非项目文档）
└── requirements.txt
```

## 快速开始

```bash
python -m pip install -r requirements.txt
cp .env.example .env   # 填入 OPENAI_API_KEY / OPENAI_MODEL / TAVILY_API_KEY
```

运行单个问题：

```bash
python main.py "Python 3.8.0 和 3.13.0 的正式发布日期分别是哪一天？" --output report.md
```

调试模式（在写报告前暂停，可看到规划审核、步骤证据与计算值）：

```bash
python preview.py "Node.js 18 和 Node.js 22 的 LTS 起始时间相差多少天？"
```

批量运行示例集：

```bash
python examples/run_examples.py --limit 3
```

运行沙箱回归测试（不需要 API Key）：

```bash
python -m unittest discover -s tests -v
```

## 示例运行

`examples/questions.json` 收录 10 道问题，覆盖版本核对、多跳计算、时效判断与**假前提诱导**四类；运行结果（报告、原始 trace、结构化元数据）保存在 `examples/runs/`，汇总见 `examples/summary.md`，逐题答案核对见 `examples/README.md`。

当前示例集 10 题全部完成，报告内容与风格审核均通过，主结论核对 10/10；其中 2 题深度审核一次通过，其余在 3 轮上限内仍被指出引用位置与归因措辞问题（无事实性错误）。

## 已知限制

- 仅命令行入口，尚无 HTTP API / 前端；trace 默认打印到 stdout（示例运行器会落盘）。
- 没有自动化评估集，报告质量目前依赖人工检查；后续计划加入引用校验与指标统计。
- 深度审核对引用归因偏严格，容易在措辞与引用位置上反复触发重写；通过标准仍需校准。
- 搜索质量受 Tavily 配额与网页可读性影响；结构化输出要求模型支持 function calling。
- 当前为单线程顺序执行，未做缓存、并发与限流。

## 来源说明

项目起源于一个 LangGraph 教学工作流，`COURSE.md` 为原始讲义归档。本仓库补充了示例运行器、问题集、运行记录与项目文档。
