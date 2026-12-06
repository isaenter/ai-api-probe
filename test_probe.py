# -*- coding: utf-8 -*-
"""probe.py 的单元测试：只测纯函数，不发真实网络请求。"""

import unittest

from probe import build_headers, normalize_base_url, percentile


class TestHelpers(unittest.TestCase):
    def test_normalize_base_url(self):
        # 结尾斜杠应被去掉，中间内容保持不变
        self.assertEqual(normalize_base_url("https://api.example.com/v1/"), "https://api.example.com/v1")
        self.assertEqual(normalize_base_url("https://api.example.com/v1"), "https://api.example.com/v1")

    def test_build_headers_with_key(self):
        headers = build_headers("sk-test")
        self.assertEqual(headers["Authorization"], "Bearer sk-test")
        self.assertEqual(headers["Content-Type"], "application/json")

    def test_build_headers_without_key(self):
        # 无 key 时不应出现 Authorization 头
        self.assertNotIn("Authorization", build_headers(None))
        self.assertNotIn("Authorization", build_headers(""))

    def test_percentile(self):
        self.assertEqual(percentile([], 50), 0.0)
        self.assertEqual(percentile([2.0], 95), 2.0)
        self.assertAlmostEqual(percentile([1.0, 2.0, 3.0, 4.0], 50), 2.5)


if __name__ == "__main__":
    unittest.main()
