from typing import cast
from langchain_core.runnables import RunnableConfig
import argparse
import asyncio  # 运行异步流程
from pathlib import Path  # 定位 .env 文件

from dotenv import load_dotenv  # 加载 .env 环境变量
from langgraph.checkpoint.memory import InMemorySaver  # 内存检查点：保存断点，支持从暂停处继续运行

from llm import create_model  # 创建模型客户端
from tools import TavilyWeb  # 创建联网工具
from workflow import MAX_CRITIC_ROUNDS, MAX_REVIEWS, build_graph  # 构建研究工作流


async def inspect():  # 默认在 reporter 前暂停，打印研究结果后再续跑到报告；--full 直接跑完整图
    load_dotenv(Path(__file__).with_name(".env"))  # 加载与本文件同目录的 .env
    graph = build_graph(create_model(), TavilyWeb(), checkpointer=InMemorySaver())  # 组装图并挂上内存检查点，断点才能续跑
    parser = argparse.ArgumentParser(description="预览研究工作流。")
    parser.add_argument("question", help="要研究的问题。")
    parser.add_argument("--full", action="store_true", help="直接跑完整张图。")
    parser.add_argument("--output", type=Path, help="把最终报告写入文件。")
    args = parser.parse_args()
    question = args.question
    full = args.full
    output = args.output
    # thread_id 是检查点会话标识，暂停与续跑必须用同一个，否则找不到断点。
    config = {"recursion_limit": 200, "configurable": {"thread_id": "preview"}}  # 图级别步数上限 + 断点会话标识
    if full:  # 带 --full → 一路跑到 END，包含报告审核
        state = await graph.ainvoke({"question": question}, config=cast(RunnableConfig, config))  # 完整执行整张图
    else:  # 不带 --full → 在 reporter 之前暂停，先看研究和规划结果
        state = await graph.ainvoke({"question": question}, interrupt_before=["reporter"], config=cast(RunnableConfig, config))  # 跑到 reporter 前暂停，断点存入检查点
    if "current_plan" not in state:  # 没有计划 → coordinator 直接给出了回复
        print("直接回复", state["final_report"])  # 打印该回复
        if output:
            output.write_text(state["final_report"] + "\n", encoding="utf-8")
            print(f"报告已写入 {output}")
        return  # 结束

    print(f"研究主题：{state.get('research_topic', '')}")  # 打印 coordinator 整理出的主题
    plan_count = state.get("plan_review_count", 0)  # 规划审核执行次数
    plan_feedback = state.get("plan_feedback", "").strip()  # 规划审核意见（空串表示通过或无审核）
    if not plan_count:  # 一次都没审 → 说明还没走到审核节点
        print("规划审核：未执行")  # 提示未执行
    elif not plan_feedback:  # 有次数且无意见 → 已通过
        print(f"规划审核：第 {plan_count} 次通过")  # 打印通过轮次
    elif plan_count >= MAX_REVIEWS:  # 达到上限仍有意见 → 被强制放行
        print(f"规划审核：第 {plan_count} 次仍未通过，达到上限，强制放行")  # 提示强制放行
        print(f"审核意见：{plan_feedback}")  # 打印残留意见
    else:  # 未达上限且未通过
        print(f"规划审核：第 {plan_count} 次未通过")  # 打印未通过轮次
        print(f"审核意见：{plan_feedback}")  # 打印审核意见

    for item in state["current_plan"].steps:  # 遍历每个步骤
        result = item.execution_res  # 该步骤的执行结果
        if result is None:  # 还没执行
            print(f"[{item.step_type.value}] {item.title}：待执行")  # 标记待执行
        else:  # 已执行
            print(f"[{item.step_type.value}] {item.title}：{result['status']}，证据 {len(result.get('evidence', []))} 条")  # 打印状态与证据数量
            summary = result.get("summary", "")  # 取该步骤摘要
            if summary:  # 有摘要才打印
                print("摘要", summary[:160] + ("..." if len(summary) > 160 else ""))  # 摘要截断到 160 字符，超出加省略号
            for row in result.get("evidence", []):  # 遍历证据
                print("已写回证据", row["id"], row["url"])  # 打印证据 ID 和 URL
            if "value" in result:  # 这是计算步骤
                print("计算值", result["value"])  # 打印计算值

    if not full:  # 暂停模式：用同一 thread_id 从断点继续，输入 None 表示接着上次状态往下跑
        state = await graph.ainvoke(None, config=cast(RunnableConfig, config))  # 继续执行 reporter → report_review，直到 END

    critic_round = state.get("critic_round", 0)
    if not critic_round:
        print("深度审核：未执行")
    elif state.get("critic_passed"):
        print(f"深度审核：第 {critic_round} 轮通过")
    elif critic_round >= MAX_CRITIC_ROUNDS:
        print(f"深度审核：第 {critic_round} 轮仍未通过，达到上限")
    else:
        print(f"深度审核：第 {critic_round} 轮未通过")
    critic_feedback = state.get("critic_feedback", "").strip()
    if critic_feedback:
        print(f"深度审核意见：{critic_feedback}")
    unresolved = state.get("critic_unresolved") or []
    if unresolved:
        print("未解决问题（不阻塞）：" + "；".join(unresolved)[:500])
    queries = state.get("critique_queries", [])
    if queries:
        print("待补查：" + "；".join(queries))

    if "final_report" in state:  # 已生成报告（续跑完成或 --full 模式）
        count = state.get("report_review_count", 0)  # 报告审核执行次数
        content_ok = state.get("report_content_ok")  # 内容是否通过
        style_ok = state.get("report_style_ok")  # 风格是否通过
        if content_ok is None:  # 没有任何审核结论 → 报告审核未执行
            print("报告审核：未执行")  # 提示未执行
        else:  # 有审核结论
            print(f"报告审核：{count} 次，内容{'通过' if content_ok else '未通过'}，风格{'通过' if style_ok else '未通过'}")  # 打印次数与两项结论
        content_feedback = (state.get("report_content_feedback") or "").strip()
        if content_feedback:
            print(f"内容审核意见：{content_feedback}")
        style_feedback = (state.get("report_feedback") or "").strip()
        if style_feedback:
            print(f"风格审核意见：{style_feedback}")
        print("\n" + state["final_report"])  # 打印最终报告正文
        if output:
            output.write_text(state["final_report"] + "\n", encoding="utf-8")
            print(f"\n报告已写入 {output}")


if __name__ == "__main__":  # 直接运行时
    asyncio.run(inspect())  # 运行检查流程
