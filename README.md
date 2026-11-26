# Deep Research Agent — 基于 LangGraph 的多智能体深度研究系统

输入一个研究问题，系统自动完成：需求判断 → 任务规划 → 规划审核 → 联网检索与原文核验 → Python 计算 → 报告写作 → 报告审核 → 研究质量审核 → 补查/重写，最终输出**带可回溯引用的 Markdown 报告**。系统以 LangGraph 编排多智能体控制流、以 ReAct 子代理执行开放式检索与计算，内置自研 AST 沙箱与证据链校验，兼顾结果可回溯与执行安全。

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
    T -->|多个独立步骤| PA[parallel_research<br/>并发执行依赖已满足的步骤]
    T -->|无待办| RP[reporter<br/>写带引用报告]

    R -->|写回摘要与证据| T
    D -->|写回计算值| T
    PA -->|批量写回| T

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
| `research_team` | 只读调度：按 `step_type` 分流到 researcher / coder；有多个依赖已满足的步骤时交给 parallel_research，全部完成则进入 reporter |
| `researcher` | ReAct 子代理：搜索、按 URL 读原文、生成证据 ID；支持多跳任务使用上游结论 |
| `coder` | ReAct 子代理：从证据中取数值，调用受限 Python 工具计算，返回值写回步骤 |
| `parallel_research` | 并发执行依赖已满足的独立检索步骤（计算步骤需显式 `depends_on` 才会并行；信号量限流），单步失败只标记该步未完成 |
| `reporter` | 基于步骤结果写 Markdown 报告；引用只允许使用已有证据 ID |
| `report_review` | 先程序校验引用 ID 与计算值，再分别判定内容与风格；内容问题区分「改写报告」与「重新规划」两级 |
| `critic` | 审核缺项、数值/日期矛盾、引用悬空；阻塞项必须带逐字锚点并经程序复核，措辞建议不阻塞，重复问题记为未解决 |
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
| `MAX_REPLANS` | 2 | 报告内容触发整条重规划的累计上限；超过后改为在现有证据内改写，避免反复丢弃已读资料 |
| `MAX_CRITIC_ROUNDS` | 3 | 深度审核每轮可能触发补查 + 重写 + 重审，成本最高，轮数单独限制 |
| `MAX_PARALLEL` | 3 | 同时执行的独立步骤上限，避免一次打满搜索与模型配额 |
| `MAX_AGENT_STEPS` | 34 | 单步工具循环上限，防模型在同一个查询上无限重试 |
| `MAX_AGENT_SECONDS` | 300 | 单个 ReAct 子代理的墙钟上限，超时保留已取得资料并继续整图 |
| 整图 `recursion_limit` | 200 | 兜底，避免条件边出现意外环时进程不退出 |

达到上限后是**强制放行**而不是抛错：保留当前最好结果，并在 `main.py`/`preview.py` 的 stderr 中标注「未通过审核」，保证用户至少拿到可用的兜底稿。

另一个关键区分是 `report_review.content_issue`：证据足够、只是漏写或引用位置不对时回到 `reporter`；只有缺关键资料或步骤结论错误才回到 `planner`，避免小问题触发整条重规划。

`critic` 的收敛规则分两层。第一层是**结构分级**：阻塞项只能是 `contradiction`、`dangling_citation`、`missing_required`，措辞、格式、引用位置、补充来源一律进 `suggestions`，不进阻塞桶。第二层是**程序锚定**：每个阻塞项必须逐字给出锚点（冲突时的报告原句 + 证据 ID + 证据原句，缺项时的用户原话），`verify_issue` 用子串/二元组重合度复核；引文在原文中找不到、证据 ID 实际存在、或把整句问题当缺项的，自动降级为建议，不再阻塞。确认后的阻塞项再归一化成问题指纹，上一轮已提过、本轮仍未修正的同一问题只记为 `critic_unresolved`。这样既避免审核模型以措辞偏好无限打回，也保留了对真实矛盾、悬空引用和明确缺项的拦截。到 `MAX_CRITIC_ROUNDS` 仍有新的可证实问题时仍然结束并标注未通过。

### 4. 证据链与引用约束

- `read_page` 只接受**本步骤搜索结果中出现过的 URL**（兼容尾斜杠差异），模型无法凭空捏造链接。
- 证据 ID 使用 `步骤号-序号`，同一步骤内同一 URL 复用同一 ID；报告末尾的来源附录由程序生成，不交给模型，也不参与审核判定。
- `reporter` 禁止添加输入中不存在的数字、结论和网址；计算值以步骤 `value` 为准。
- `report_review` 在调模型前先做确定性校验：正文引用 ID 必须存在于证据表，有证据时正文至少要引用一次，每一步的计算值至少要有一个进入报告；不通过直接打回 `reporter`。
- `critic` 单独核对引用是否悬空、原文是否支持该句，并区分「改写报告即可」与「必须补查」。
- 证据正文在进入 reporter / report_review / coder / critic 前按来源截断：被正文 `[id]` 引用的来源保留全文，其余压到 400–1500 字符，并额外保留截断点之后含数字/版本的行。
- Tavily 搜索与读页结果按 URL/查询做 TTL 缓存（`TAVILY_CACHE_TTL`，默认 900 秒；设为 0 关闭）。重规划或补查命中缓存时仍以当前步骤前缀登记证据 ID，引用不会悬空。
- 网页正文被视为数据：系统提示要求静默忽略其中的指令，降低提示注入风险。

### 5. 异步与可恢复

- 节点统一 `async def` + `ainvoke`，子代理用 `astream` 逐轮读取新增消息，只记录成对的工具调用与返回。
- 依赖已满足的多个步骤由 `parallel_research` 用 `asyncio.gather` 并发执行，信号量限制同时最多 3 项；并发导致 trace 行序不固定，但步骤结果按原下标写回，计划顺序不变。
- 搜索/读页有进程内 TTL 缓存；缓存只减少重复抓取，不改变证据表结构。
- `preview.py` 挂载 `InMemorySaver` 并 `interrupt_before=["reporter"]`：先查看规划、证据与计算值，再用同一 `thread_id` 续跑到报告；检查点只在当前进程内有效。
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
├── checks.py           # 报告引用与计算值的程序化校验
├── eval.py             # 机器评测：预期答案、引用、通过率、耗时与 token
├── llm.py              # OpenAI 兼容模型工厂
├── examples/           # 示例问题集、批量运行器与运行结果
├── tests/              # 沙箱、审核、路由、截断、缓存与评测的回归测试
├── .github/workflows/  # CI：单测、编译检查与离线评测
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

机器评测（答案断言 + 引用/数值校验 + 通过率/耗时/token）：

```bash
python eval.py --from-runs        # 评已有 examples/runs，不需要 API Key
python eval.py --limit 3          # 在线跑前 3 题并评测
python eval.py --min-pass 0.8     # 最终通过率低于 80% 时退出码 1
```

运行回归测试（不需要 API Key）：

```bash
python -m unittest discover -s tests -v
```

## 示例运行

`examples/questions.json` 收录 10 道问题，覆盖版本核对、多跳计算、时效判断与**假前提诱导**四类；运行结果（报告、原始 trace、结构化元数据）保存在 `examples/runs/`，汇总见 `examples/summary.md`，逐题答案核对见 `examples/README.md`。

最近一次示例集运行（`examples/summary.md`）中，10 题里 9 题正常完成、1 题（`10-latest-python`）因 API 余额不足未跑完（非代码问题）。完成的 9 题中 8 题「内容✓ 风格✓ 深审✓」全部通过，仅 `03-ubuntu-2004-support` 的内容审核卡在 3 轮上限未通过（答案结论本身正确）；所有通过题的答案断言与引用/数值程序校验均通过。离线评测 `python eval.py --from-runs` 仍可复核答案与引用，在线全量复跑需在 `.env` 中补充模型与 Tavily 额度。

## 已知限制

- 仅命令行入口，尚无 HTTP API / 前端；trace 默认打印到 stdout（示例运行器会落盘）。
- `eval.py` 的答案断言是关键词/日期/数值级，不是语义判分；10 题固定样本容易过拟合，新增题目应单独留出验证集。token 依赖模型服务上报 usage，不上报时显示 `-`。
- `critic` 已做结构分级 + 程序锚定 + 指纹去重，但新的最终通过率仍需在线复跑 `eval.py` 验证；锚定复核只能证实「引文是否真的存在」，不能替代人工判断证据是否支持结论。
- 搜索质量受 Tavily 配额与网页可读性影响；结构化输出要求模型支持 function calling。
- 独立步骤已并行、搜索/读页有进程内 TTL 缓存；仍未做跨进程缓存、细粒度限流与持久化 checkpointer。并发时 trace 行序不固定。

## 来源与我的工作

本项目由我基于 LangGraph 独立实现，参考了一门 LangGraph 课程的工作流思路作为起点（课程讲义不随仓库分发），并在此基础上完成了大量工程化与可靠性增强。主要工作包括：

- 三级审核与补查回路、审核次数上限、失败时的兜底放行；
- 报告审核的预算重置与重规划上限，避免重规划后只给一次审核机会、反复丢弃已读证据；
- 报告引用 ID 与计算值的程序化校验（`checks.py`）；
- AST 沙箱的语法扩展（比较、切片、类型转换、有界 `sorted/list/set/range`）与可操作的报错；
- `critic` 收敛：阻塞项与建议在 schema 层分离、逐字锚点程序复核（无法锚定的自动降级）、问题指纹去重、只让「新且可证实」的问题阻塞并记录未解决项；
- `eval.py`：预期答案断言、引用/数值校验、通过率/耗时/token 表，支持离线与在线两种模式；
- 独立步骤并行调度、Tavily 结果 TTL 缓存、引用感知的证据截断；
- 示例问题集、批量运行器、报告/trace/元数据与汇总；
- 路由/收敛/截断/缓存/评测的回归测试与 GitHub Actions CI。
