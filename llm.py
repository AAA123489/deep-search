"""为三个模型节点创建同一个 OpenAI 兼容客户端。"""  # 模块说明：统一的模型工厂
import json  # 解析 OPENAI_EXTRA_BODY 里的 JSON 配置
import os  # 读取环境变量

from langchain_openai import ChatOpenAI  # OpenAI 兼容的聊天模型封装


def create_model():  # 按环境变量创建一个 ChatOpenAI 实例
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("OPENAI_MODEL"):  # 必需的两个环境变量缺失
        raise ValueError("请设置 OPENAI_API_KEY 和 OPENAI_MODEL。")  # 直接报错提示
    # 模型配置由环境变量提供，多个节点可以共用这个客户端。
    return ChatOpenAI(  # 创建客户端
        model=os.environ["OPENAI_MODEL"],  # 模型名
        base_url=os.getenv("OPENAI_BASE_URL") or None,  # 自定义网关地址；空串转 None
        extra_body=json.loads(os.getenv("OPENAI_EXTRA_BODY") or "{}"),  # 额外请求体参数，缺省为空字典
        temperature=0,  # 固定温度，降低同一问题的输出随机性
        timeout=60,  # 单次请求 60 秒超时
        max_retries=2,  # 失败自动重试 2 次
    )
