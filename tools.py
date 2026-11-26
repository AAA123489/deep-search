"""网页工具接收公开 URL，计算工具只运行已有课堂 Python 子集。"""  # 模块说明：联网工具 + 受限计算工具
import asyncio  # 用 to_thread / wait_for 把同步 SDK 调用转异步并加超时
import copy  # 缓存返回前深拷贝，避免调用方改动缓存内容
import json  # 序列化计算结果，检查是否可 JSON 化
import os  # 读取环境变量里的 API Key 与缓存 TTL
import time  # 缓存过期判断
from datetime import date  # 提供给计算工具的日期差函数
from statistics import median  # 提供给计算工具的中位数函数
from urllib.parse import urlsplit  # 拆解 URL，校验协议和主机名

from langchain_core.tools import tool  # 把普通函数装饰成 agent 可调用的工具

from python_subset import run_python, safe_list, safe_range, safe_set, safe_sorted, safe_tuple  # 受限的 Python 子集解释器与有界序列函数


class TavilyWeb:  # 封装 Tavily 搜索 / 抓取 SDK
    """Tavily 网页搜索工具。"""
    def __init__(self):  # 构造时校验 Key 并创建客户端
        from tavily import TavilyClient  # 延迟导入，不用联网功能时不必装包
        if not os.getenv("TAVILY_API_KEY"):  # 没配置 Key 就直接报错
            raise ValueError("请设置 TAVILY_API_KEY。")  # 提示用户配置
        self.client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])  # 创建 SDK 客户端
        self._cache = {}  # (kind, key) → (过期时间, 结果)
        self._ttl = float(os.getenv("TAVILY_CACHE_TTL", "900"))  # 默认 15 分钟；设为 0 关闭缓存
        self.cache_hits = 0
        self.cache_misses = 0

    def _cached(self, kind, key):  # 命中且未过期时返回深拷贝
        if self._ttl <= 0:
            return None
        item = self._cache.get((kind, key))
        if item is None:
            self.cache_misses += 1
            return None
        expires, value = item
        if expires < time.monotonic():  # 过期条目顺手清掉
            self._cache.pop((kind, key), None)
            self.cache_misses += 1
            return None
        self.cache_hits += 1
        return copy.deepcopy(value)

    def _store(self, kind, key, value):  # 写入带过期时间的缓存
        if self._ttl > 0:
            self._cache[(kind, key)] = (time.monotonic() + self._ttl, copy.deepcopy(value))

    def stats(self):  # 供运行器记录缓存命中情况
        return {"hits": self.cache_hits, "misses": self.cache_misses, "entries": len(self._cache), "ttl_sec": self._ttl}

    async def search(self, query):  #搜索网页，返回最多 4 条结果，每条只保留标题、链接和摘要
        cached = self._cached("search", query)
        if cached is not None:
            return cached
        found = await asyncio.wait_for(  # 外层再包 30 秒兜底超时
            asyncio.to_thread(self.client.search, query=query, max_results=4, timeout=25),  # 同步 SDK 丢线程执行，SDK 自身 25 秒超时
            timeout=30,  # 整体超时
        )
        rows = [{k: row.get(k, "") for k in ("title", "url", "content")}  # 每条只保留 title / url / content
                for row in found.get("results", [])]  # 缺字段给空串；无结果返回空列表
        self._store("search", query, rows)
        return rows

    async def read(self, url):  #抓取单个网页正文，截取前 7000 字符返回。
        cached = self._cached("read", url)
        if cached is not None:
            return cached
        result = await asyncio.to_thread(self.client.extract, urls=[url], extract_depth="basic", timeout=25)  # 同步抓取转线程，basic 深度、25 秒超时
        content = next((row.get("raw_content", "")[:7000] for row in result.get("results", [])), "")  # 取第一条正文截断 7000 字，没有则空串
        self._store("read", url, content)
        return content


def web_tools(web, sources, searched, trace):  # 构造本步骤的联网工具列表，闭包共享 sources / searched
    """把搜索能力包装成 agent 可调用的工具，闭包持有本次运行的共享状态。"""
    @tool  # 装饰成 LangChain 工具
    async def web_search(query: str) -> dict:  # 工具 1：搜索网页
        """搜索公开网页。摘要是线索，重要事实需用 read_page 核对原文。"""  # 工具描述，模型据此决定是否调用
        query = query.strip()  # 去掉首尾空白
        if not query or query in searched["queries"]:  # 空查询或重复查询
            return {"results": [], "error": "请输入不同的查询，或根据已有资料继续。"}  # 让模型换个关键词
        trace(f"web_search {query}")  # 打印本次查询
        searched["queries"].add(query)  # 记下已查询词，用于去重
        try:  # 搜索可能抛网络异常
            rows = await web.search(query)  # 真正调用搜索
        except Exception as exc:  # 捕获异常转成工具返回值
            error = f"搜索失败（{type(exc).__name__}）"  # 只暴露异常类型，不泄露细节
            trace(error)  # 打印错误
            return {"results": [], "error": error}  # 返回错误让模型自行调整
        # 保存本次搜索证实存在的 URL，读页工具用这组链接确定范围。
        searched["urls"].update(row["url"] for row in rows if row.get("url"))  # 把结果 URL 加入可读白名单
        return {"results": rows}  # 返回搜索摘要
    

    @tool  # 装饰成 LangChain 工具
    async def read_page(url: str) -> dict:  # 工具 2：读原文
        """用搜索返回的 URL 读原文，成功时返回可引用的 source_id。"""  # 工具描述，强调只能用搜索返回的 URL
        trace(f"read_page {url}")  # 打印本次读页
        address = urlsplit(url)  # 拆解 URL
        if address.scheme not in {"https", "http"} or not address.hostname:  # 非 HTTP(S) 或无主机名
            return {"error": "只接受当前步骤搜索返回的 HTTP(S) 链接。"}  # 拒绝
        if url not in searched["urls"]:  # 不在本步骤搜索返回的白名单里
            # 兼容模型补上或省略末尾斜杠，实际读取搜索结果里的原链接。
            path = address.path.removesuffix("/") if address.path.endswith("/") else address.path + "/"  # 生成"末尾斜杠相反"的写法
            url = address._replace(path=path).geturl()  # 用替换后的 path 重组 URL
            if url not in searched["urls"]:  # 另一种写法仍不匹配 → 确实不在白名单
                return {"error": "只接受当前步骤搜索返回的 HTTP(S) 链接。"}  # 拒绝
        try:  # 抓取可能失败
            content = await web.read(url)  # 抓取正文
        except Exception as exc:  # 网络 / 服务异常
            error = f"读取失败（{type(exc).__name__}）"  # 只暴露异常类型
            trace(error)  # 打印错误
            return {"error": error}  # 返回错误
        if not content:  # 抓到空正文
            return {"error": "未取得可用原文。"}  # 让模型换来源
        source_id = next((key for key, row in sources.items() if row["url"] == url),  # 同一 URL 复用已有证据 ID
                         f'{searched["prefix"]}-{len(sources)+1}')  # 否则按"步骤号-序号"生成新 ID
        trace(f"read_page ← {source_id}")  # 打印证据 ID
        sources[source_id] = {"url": url, "content": content, "source": "联网原文"}  # 写入证据表
        return {"source_id": source_id, "url": url, "content": content}  # 返回给模型，供后续引用

    return [web_search, read_page]  # 返回工具列表给 create_agent

def date_diff(y1, m1, d1, y2, m2, d2):  # 安全的日期差：第一个日期到第二个日期的天数
    """返回两个日期之间的天数差，日期非法时抛 ValueError 交给工具兜底。"""
    return (date(y2, m2, d2) - date(y1, m1, d1)).days


def python_tool(values, results, trace):  #给 agent 一个安全的计算器，让它可以做算术、统计和数据处理，并能拿到结构化结果 。
    """把本步骤可用数据交给工具，结果回到 ReAct 消息和外层步骤。"""
    @tool  # 装饰成 LangChain 工具
    def python_repl_tool(code: str) -> dict:  # 工具：执行受限的 Python 片段
        """运行数据表达式。允许局部赋值、四则/整除/取模、比较、and/or/not、三元表达式、
        下标与切片、列表/元组/字典字面量、单层列表推导，以及白名单函数：
        round/sum/len/min/max/median/abs/int/float/str/bool/sorted/list/tuple/set/range，
        日期差 date_diff(年,月,日,年,月,日)。输入变量见当前任务。
        最后用 result = ... 交回可 JSON 序列化的结果；不要单独写一行 result。
        """  # 工具描述：告诉模型可用语法和取值约定
        trace(f"python_repl_tool {code}")  # 打印即将执行的代码
        try:  # 执行可能抛各种异常
            scope = run_python(code, values, {  # 在受限解释器中执行
                "round": round, "sum": sum, "len": len, "min": min,  # 白名单函数
                "max": max, "median": median, "abs": abs,  # 白名单函数
                "int": int, "float": float, "str": str, "bool": bool,  # 类型转换，便于解析年份和日期
                "sorted": safe_sorted, "list": safe_list, "tuple": safe_tuple,  # 有界序列操作
                "set": safe_set, "range": safe_range,  # 有界集合与 range
                "date_diff": date_diff,  # 日期差，避免模型手写序数公式算错
            })
            if "result" not in scope:  # 模型忘了赋值时给明确提示
                raise ValueError("缺少 result；请用 result = ... 交回最终结果")
            result = scope["result"]  # 取模型写入的 result
            if isinstance(result, set):
                raise ValueError("result 不能是 set；请用 sorted(...) 转成列表")
            if isinstance(result, range):
                raise ValueError("result 不能是 range；请用 list(range(...)) 转成列表")
            json.dumps(result, ensure_ascii=False, allow_nan=False)  # 校验结果可 JSON 序列化（NaN / Inf 也会被拒）
        except (SyntaxError, ValueError, KeyError, IndexError, TypeError, ArithmeticError, RecursionError) as exc:  # 已知会被拒的异常类型
            error = f"{type(exc).__name__}：{exc}"  # 拼出错误信息
            trace(f"python_repl_tool ← {error}")  # 打印错误
            return {"error": error}  # 返回给模型，让它改代码
        # 工具值同时回到子图的工具消息和外图可读取的结果列表。
        results.append(result)  # 记录结果，外层用 results[-1] 作为计算值
        trace(f"python_repl_tool ← {json.dumps(result, ensure_ascii=False)}")  # 打印计算结果
        return {"result": result}  # 返回给模型
    return python_repl_tool  # 返回工具函数
    
