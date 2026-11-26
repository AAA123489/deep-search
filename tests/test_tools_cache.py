"""Tavily 结果缓存的回归测试；使用假客户端，不访问网络。"""
import asyncio
import time
import unittest

from tools import TavilyWeb


class FakeClient:
    def __init__(self):
        self.search_calls = 0
        self.extract_calls = 0

    def search(self, query, max_results=4, timeout=25):
        self.search_calls += 1
        return {"results": [{"title": "t", "url": "https://example.com", "content": "摘要"}]}

    def extract(self, urls, extract_depth="basic", timeout=25):
        self.extract_calls += 1
        return {"results": [{"raw_content": "正文" * 10}]}


def make_web(ttl=60):
    web = TavilyWeb.__new__(TavilyWeb)  # 绕过构造函数，避免读取 API Key
    web.client = FakeClient()
    web._cache = {}
    web._ttl = ttl
    web.cache_hits = 0
    web.cache_misses = 0
    return web


class CacheTest(unittest.TestCase):
    def test_search_is_cached(self):
        web = make_web()
        first = asyncio.run(web.search("q"))
        second = asyncio.run(web.search("q"))
        self.assertEqual(web.client.search_calls, 1)
        self.assertEqual(first, second)
        self.assertEqual(web.cache_hits, 1)

    def test_read_is_cached(self):
        web = make_web()
        asyncio.run(web.read("https://example.com"))
        asyncio.run(web.read("https://example.com"))
        self.assertEqual(web.client.extract_calls, 1)

    def test_cached_value_is_deep_copied(self):
        web = make_web()
        first = asyncio.run(web.search("q"))
        first[0]["title"] = "changed"
        second = asyncio.run(web.search("q"))
        self.assertEqual(second[0]["title"], "t")

    def test_expired_entry_is_refreshed(self):
        web = make_web()
        asyncio.run(web.search("q"))
        web._cache[("search", "q")] = (time.monotonic() - 1, [{"title": "old"}])
        asyncio.run(web.search("q"))
        self.assertEqual(web.client.search_calls, 2)

    def test_ttl_zero_disables_cache(self):
        web = make_web(ttl=0)
        asyncio.run(web.search("q"))
        asyncio.run(web.search("q"))
        self.assertEqual(web.client.search_calls, 2)
        self.assertEqual(web.stats()["entries"], 0)

    def test_stats_reports_hits_and_misses(self):
        web = make_web()
        asyncio.run(web.search("q"))
        asyncio.run(web.search("q"))
        stats = web.stats()
        self.assertEqual(stats["hits"], 1)
        self.assertEqual(stats["misses"], 1)
        self.assertEqual(stats["entries"], 1)


if __name__ == "__main__":
    unittest.main()
