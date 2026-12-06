#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai-api-probe：探测 OpenAI 兼容 API 端点的小工具（仅用 Python 标准库，无第三方依赖）。

功能：
  models  列出端点可用模型
  chat    发一条最小对话请求做冒烟测试，打印回复、耗时与 token 用量
  bench   连续发 N 次小请求，统计成功率与延迟分位数（p50 / p95）

用法示例：
  export PROBE_API_KEY=sk-xxxx
  python3 probe.py models --base-url https://api.example.com/v1
  python3 probe.py chat   --base-url https://api.example.com/v1 --model gpt-4o-mini
  python3 probe.py bench  --base-url https://api.example.com/v1 --model gpt-4o-mini -n 20
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request


def normalize_base_url(url):
    """规范化 base URL：去掉结尾的斜杠，避免拼出双斜杠。"""
    return url.rstrip("/")


def build_headers(api_key):
    """组装请求头；没有 key 时只带 Content-Type（部分本地端点不需要鉴权）。"""
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    return headers


def percentile(values, pct):
    """计算分位数（线性插值），values 为空时返回 0.0。"""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] * (1 - frac) + ordered[high] * frac


def http_json(method, url, headers, payload=None, timeout=60):
    """发送一次 HTTP 请求并解析 JSON 响应，返回 (状态码, 响应对象, 耗时秒)。"""
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(body) if body else {}, time.time() - start
    except urllib.error.HTTPError as exc:
        # 服务端返回了错误状态码：把响应体也读出来，方便定位问题
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return exc.code, parsed, time.time() - start


def resolve_api_key(args):
    """key 的优先级：命令行参数 > 环境变量 PROBE_API_KEY > OPENAI_API_KEY。"""
    return args.api_key or os.environ.get("PROBE_API_KEY") or os.environ.get("OPENAI_API_KEY")


def cmd_models(args):
    """列出端点的模型清单。"""
    base = normalize_base_url(args.base_url)
    status, body, elapsed = http_json("GET", base + "/models", build_headers(resolve_api_key(args)))
    if status != 200:
        print(f"[FAIL] GET /models -> HTTP {status}: {json.dumps(body, ensure_ascii=False)[:300]}")
        return 1
    models = [item.get("id", "?") for item in body.get("data", [])]
    print(f"[OK] {base}  ({elapsed:.2f}s)  共 {len(models)} 个模型")
    for model_id in models:
        print("  -", model_id)
    return 0


def chat_once(args, prompt):
    """发一次最小对话请求，返回 (状态码, 响应对象, 耗时秒)。"""
    base = normalize_base_url(args.base_url)
    payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 16,
        "temperature": 0,
    }
    return http_json("POST", base + "/chat/completions", build_headers(resolve_api_key(args)), payload)


def cmd_chat(args):
    """冒烟测试：发一条 'ping'，打印模型回复与用量。"""
    status, body, elapsed = chat_once(args, "ping")
    if status != 200:
        print(f"[FAIL] POST /chat/completions -> HTTP {status}: {json.dumps(body, ensure_ascii=False)[:300]}")
        return 1
    reply = body["choices"][0]["message"].get("content", "")
    usage = body.get("usage", {})
    print(f"[OK] {args.model} 回复: {reply!r}  耗时 {elapsed:.2f}s  用量 {usage}")
    return 0


def cmd_bench(args):
    """连发 N 次小请求，统计成功率与延迟分布，用来快速判断一条线路稳不稳。"""
    latencies = []
    failures = 0
    for i in range(args.count):
        status, _body, elapsed = chat_once(args, "ping")
        if status == 200:
            latencies.append(elapsed)
            print(f"  #{i + 1:<3} OK    {elapsed:.2f}s")
        else:
            failures += 1
            print(f"  #{i + 1:<3} FAIL  HTTP {status}  {elapsed:.2f}s")
    total = args.count
    ok = total - failures
    print(f"\n成功率 {ok}/{total} ({ok / total * 100:.0f}%)")
    if latencies:
        print(f"延迟 p50 {percentile(latencies, 50):.2f}s  p95 {percentile(latencies, 95):.2f}s  "
              f"最快 {min(latencies):.2f}s  最慢 {max(latencies):.2f}s")
    return 0 if failures == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="探测 OpenAI 兼容 API 端点的小工具")
    parser.add_argument("--base-url", required=True, help="端点地址，如 https://api.example.com/v1")
    parser.add_argument("--api-key", default=None, help="API key（也可走环境变量 PROBE_API_KEY）")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("models", help="列出可用模型")

    chat_parser = sub.add_parser("chat", help="发一条最小对话做冒烟测试")
    chat_parser.add_argument("--model", required=True, help="模型名")

    bench_parser = sub.add_parser("bench", help="连续请求测成功率与延迟")
    bench_parser.add_argument("--model", required=True, help="模型名")
    bench_parser.add_argument("-n", "--count", type=int, default=10, help="请求次数（默认 10）")

    args = parser.parse_args(argv)
    if args.command == "models":
        return cmd_models(args)
    if args.command == "chat":
        return cmd_chat(args)
    if args.command == "bench":
        return cmd_bench(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
