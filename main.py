"""运行真实通用 Deep Research。"""  # 模块说明：命令行入口
import argparse  # 解析命令行参数
import asyncio  # 运行异步主流程
from pathlib import Path  # 处理输出文件路径与 .env 位置
import sys  # 调整标准输出 / 错误输出编码

from dotenv import load_dotenv  # 从 .env 加载环境变量

from llm import create_model  # 创建模型客户端
from tools import TavilyWeb  # 创建联网工具
from workflow import build_graph  # 构建研究工作流


def main():  # 同步入口：解析参数、跑流程、输出结果
    parser = argparse.ArgumentParser(description=__doc__)  # 用模块文档作为帮助描述
    parser.add_argument("question", help="要研究的问题。")  # 位置参数：研究问题
    parser.add_argument("--output", type=Path)  # 可选参数：把报告写入文件
    args = parser.parse_args()  # 解析命令行
    try:  # 捕获配置类错误
        result = asyncio.run(run(args.question))  # 运行异步研究流程并等待结果
    except ValueError as exc:  # 环境变量缺失等配置错误
        parser.exit(2, f"{exc}\n")  # 打印错误并以退出码 2 结束
    if result.get("report_content_ok") is False or result.get("report_style_ok") is False:
        print("警告：报告未通过报告审核，以下为兜底稿。", file=sys.stderr)
        content_feedback = (result.get("report_content_feedback") or "").strip()
        if content_feedback:
            print(f"内容审核意见：{content_feedback}", file=sys.stderr)
        style_feedback = (result.get("report_feedback") or "").strip()
        if style_feedback:
            print(f"风格审核意见：{style_feedback}", file=sys.stderr)
    elif result.get("critic_passed") is False:
        print("警告：报告未通过深度审核，以下为兜底稿。", file=sys.stderr)
        critic_feedback = (result.get("critic_feedback") or "").strip()
        if critic_feedback:
            print(f"深度审核意见：{critic_feedback}", file=sys.stderr)
    unresolved = result.get("critic_unresolved") or []
    if unresolved:
        print("提示：深度审核记录了未解决问题（不阻塞）：" + "；".join(unresolved)[:500],
              file=sys.stderr)
    downgraded = result.get("critic_downgraded") or []
    if downgraded:
        print(f"提示：深度审核有 {len(downgraded)} 条意见无法被程序锚定到原文，"
              "已降级为建议（不阻塞）。", file=sys.stderr)
    if args.output:  # 指定了输出文件
        args.output.write_text(result["final_report"] + "\n", encoding="utf-8")  # 把报告写入文件
    print("\n" + result["final_report"])  # 同时打印到控制台


async def run(question, trace=print):  # 异步核心流程：装配图并运行
    load_dotenv(Path(__file__).with_name(".env"))  # 加载与本文件同目录的 .env
    graph = build_graph(create_model(), TavilyWeb(), trace)  # 组装图：模型 + 联网工具 + trace
    return await graph.ainvoke({"question": question}, config={"recursion_limit": 200})  # 以初始状态运行，限制整图递归步数


if __name__ == "__main__":  # 仅在直接运行脚本时执行
    # stdout/stderr 可能是 None（pythonw）或被替换成没有 reconfigure 的对象，
    # 用 getattr 取方法既能避开 TextIO 的类型告警，也能避免直接调用时崩溃。
    for stream in (sys.stdout, sys.stderr):  # 分别处理标准输出和错误输出
        reconfigure = getattr(stream, "reconfigure", None)  # 有方法才取到，否则为 None
        if reconfigure is not None:  # 确实有 reconfigure 才调用
            reconfigure(encoding="utf-8")  # 强制 UTF-8，避免中文乱码
    main()  # 进入主流程
