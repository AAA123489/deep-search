"""Deep Research 网页入口。

把 workflow.py 的研究图接到 FastAPI：先用 coordinator + planner 生成计划（在
research_team 前暂停），用户确认/编辑后再以已确认计划从研究调度开始执行，期间
以 NDJSON 流式推送步骤状态、工具活动与报告增量。
"""
import asyncio  # 流式队列与后台任务
import json  # NDJSON 序列化
import os  # 读取环境变量判断能力是否可用
import uuid  # 生成计划编号与检查点会话标识
from pathlib import Path  # 定位 .env 与静态目录

from dotenv import load_dotenv  # 加载 .env
from fastapi import FastAPI, HTTPException  # 应用与错误响应
from fastapi.responses import FileResponse, StreamingResponse  # 主页与流式响应
from fastapi.staticfiles import StaticFiles  # 托管 web/ 静态资源
from langgraph.checkpoint.memory import InMemorySaver  # 供 parse 暂停在 research_team 前
from pydantic import BaseModel  # 请求体模型

from workflow import build_graph  # 组装研究图

load_dotenv(Path(__file__).with_name(".env"))  # 加载与本文件同目录的 .env

BASE_DIR = Path(__file__).resolve().parent  # 项目根目录
WEB_DIR = BASE_DIR / "web"  # 前端静态目录


def _ignore(*_args, **_kwargs):  # 网页不打印 trace 到控制台，活动通过 hooks 流式交给前端
    return None


class StreamHub:  # 把图内 hook 事件转成 NDJSON 事件，路由到当前请求的队列
    """hooks 与请求之间的事件中转。图只构建一次，队列按请求切换。"""

    def __init__(self):
        self._queue = None  # 当前请求的 asyncio.Queue

    def set_queue(self, queue):
        self._queue = queue

    def clear_queue(self):
        self._queue = None

    def _emit(self, event):
        queue = self._queue
        if queue is not None:
            try:
                queue.put_nowait(event)  # 同步放入，由请求端异步消费
            except Exception:
                pass

    def on_step(self, index, status, steps):
        self._emit({"type": "stage", "index": index, "status": status, "steps": steps})

    def on_activity(self, index, message):
        self._emit({"type": "activity", "index": index, "message": message})

    def on_report_start(self):
        self._emit({"type": "report_start"})

    def on_report_delta(self, text):
        self._emit({"type": "report_delta", "text": text})


class _StubWeb:  # 未配置 Tavily 时的占位联网对象，让研究图能构建；实际调用时抛错转为缺项
    async def search(self, query):
        raise RuntimeError("未配置 TAVILY_API_KEY，无法联网搜索")

    async def read(self, url):
        raise RuntimeError("未配置 TAVILY_API_KEY，无法读取网页")


_hub = StreamHub()
_saver = InMemorySaver()  # parse 暂停断点使用；执行时另行新建会话
_plans = {}  # plan_id -> {"question": str, "topic": str, "plan": Plan}
_graph = None  # 惰性构建，避免导入即要求模型/搜索配置
_graph_lock = asyncio.Lock()
_run_lock = asyncio.Lock()  # 串行化研究执行，避免多请求争用同一个 hub 队列


def _make_model():
    from llm import create_model  # 延迟导入，未配置时在接口层报 503
    return create_model()


def _make_web():
    if os.getenv("TAVILY_API_KEY"):  # 配置了 Key 才构造真实搜索
        try:
            from tools import TavilyWeb
            return TavilyWeb()
        except Exception:
            return _StubWeb()
    return _StubWeb()


async def _ensure_graph():
    global _graph
    async with _graph_lock:
        if _graph is None:  # 第一次访问时构建，hook 指向共享 hub
            _graph = build_graph(_make_model(), _make_web(), trace=_ignore,
                                 checkpointer=_saver, hooks=_hub)
    return _graph


def _step_status(step):
    result = step.execution_res
    return result.get("status", "pending") if result else "pending"


def _steps_payload(plan):
    return [{"title": s.title, "description": s.description,
             "step_type": s.step_type.value, "depends_on": list(s.depends_on),
             "status": _step_status(s)} for s in plan.steps]


def _warnings(state):
    messages = []
    if state.get("report_content_ok") is False or state.get("report_style_ok") is False:
        feedback = (state.get("report_content_feedback") or state.get("report_feedback") or "").strip()
        messages.append("报告未通过审核" + (("：" + feedback[:200]) if feedback else "（兜底稿）"))
    if state.get("critic_passed") is False:
        feedback = (state.get("critic_feedback") or "").strip()
        messages.append("深度审核未通过" + (("：" + feedback[:200]) if feedback else ""))
    return messages


app = FastAPI(title="Deep Research Agent")


class ParseRequest(BaseModel):
    question: str


class StepEdit(BaseModel):
    title: str
    description: str


class PlanEditRequest(BaseModel):
    steps: list[StepEdit]


class ResearchRequest(BaseModel):
    plan_id: str


@app.get("/api/config")
async def config():
    return {
        "mode": "live",
        "model": bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL")),
        "model_name": os.getenv("OPENAI_MODEL") or "",
        "web_search": bool(os.getenv("TAVILY_API_KEY")),
    }


@app.post("/api/parse")
async def parse(req: ParseRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(422, "请输入要研究的问题。")
    try:
        graph = await _ensure_graph()
    except ValueError as exc:  # 模型未配置
        raise HTTPException(503, str(exc))
    plan_id = uuid.uuid4().hex
    config = {"recursion_limit": 200, "configurable": {"thread_id": plan_id}}
    try:
        # 跑到 research_team 前暂停：此时已生成并通过规划审核，取得计划供用户确认。
        state = await graph.ainvoke({"question": question},
                                    interrupt_before=["research_team"], config=config)
    except Exception as exc:
        raise HTTPException(500, f"解析失败：{type(exc).__name__}: {exc}")
    if "final_report" in state and "current_plan" not in state:  # coordinator 直接回复（问候/澄清）
        return {"reply": state["final_report"]}
    plan = state.get("current_plan")
    topic = state.get("research_topic", "")
    if plan is None:
        raise HTTPException(500, "未能生成研究计划。")
    _plans[plan_id] = {"question": question, "topic": topic, "plan": plan}
    return {"plan_id": plan_id, "topic": topic, "steps": _steps_payload(plan)}


@app.post("/api/plan/{plan_id}/edit")
async def edit_plan(plan_id: str, req: PlanEditRequest):
    record = _plans.get(plan_id)
    if record is None:
        raise HTTPException(409, "计划编号失效，请重新生成计划。")
    plan = record["plan"]
    if len(req.steps) != len(plan.steps):
        raise HTTPException(422, "步骤数量与原计划不一致。")
    new_steps = []
    for original, edited in zip(plan.steps, req.steps):
        title = edited.title.strip()
        description = edited.description.strip()
        if not title or not description:
            raise HTTPException(422, "步骤标题与说明不能为空。")
        # 只改标题与说明，步骤顺序、类型与依赖沿用原计划。
        new_steps.append(original.model_copy(update={"title": title, "description": description}))
    record["plan"] = plan.model_copy(update={"steps": new_steps})
    return {"plan_id": plan_id, "steps": _steps_payload(record["plan"])}


@app.post("/api/research")
async def research(req: ResearchRequest):
    record = _plans.get(req.plan_id)
    if record is None:
        raise HTTPException(409, "计划编号失效，请重新生成计划。")
    try:
        graph = await _ensure_graph()
    except ValueError as exc:
        raise HTTPException(503, str(exc))

    queue = asyncio.Queue()  # 本请求的事件队列

    async def run():
        async with _run_lock:
            _hub.set_queue(queue)
            try:
                state = await graph.ainvoke(
                    {"question": record["question"],
                     "research_topic": record["topic"],
                     "current_plan": record["plan"]},  # 带计划直接进入研究调度，跳过规划
                    config={"recursion_limit": 200,
                            "configurable": {"thread_id": uuid.uuid4().hex}},
                )
                await queue.put({"type": "done",
                                 "steps": _steps_payload(state.get("current_plan")),
                                 "markdown": state.get("final_report", ""),
                                 "report_ok": state.get("report_content_ok") is not False
                                              and state.get("report_style_ok") is not False,
                                 "critic_passed": state.get("critic_passed"),
                                 "warnings": _warnings(state)})
            except Exception as exc:
                await queue.put({"type": "error",
                                 "message": f"{type(exc).__name__}: {exc}"})
            finally:
                _hub.clear_queue()

    task = asyncio.create_task(run())

    async def stream():
        while True:
            item = await queue.get()  # run() 一定会放入 done/error 作为终点
            yield json.dumps(item, ensure_ascii=False) + "\n"
            if item.get("type") in ("done", "error"):
                break
        await task  # 等 run() 完成收尾，避免悬挂任务

    return StreamingResponse(stream(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


@app.get("/")
async def index():
    return FileResponse(WEB_DIR / "index.html")


app.mount("/web", StaticFiles(directory=WEB_DIR), name="web")
