# ai-api-probe

A tiny, dependency-free CLI for probing **OpenAI-compatible API endpoints** —
the kind of quick checks you need when you self-host models or switch between
API gateways and relay providers.

Pure Python 3 standard library. No `pip install` needed.

## What it does

| Command  | Purpose |
|----------|---------|
| `models` | List the models an endpoint serves |
| `chat`   | Send one minimal chat completion as a smoke test; prints the reply, latency and token usage |
| `bench`  | Fire N small requests and report success rate plus latency p50 / p95 — the fastest way to tell whether a route is stable or flaky |

## Usage

```bash
export PROBE_API_KEY=sk-xxxx        # or pass --api-key

# 1) What models does this endpoint have?
python3 probe.py models --base-url https://api.example.com/v1

# 2) Does chat actually work?
python3 probe.py chat --base-url https://api.example.com/v1 --model gpt-4o-mini

# 3) Is the route stable? 20 tiny requests, success rate + latency spread
python3 probe.py bench --base-url https://api.example.com/v1 --model gpt-4o-mini -n 20
```

Example `bench` output:

```
  #1   OK    0.42s
  #2   OK    0.39s
  ...
成功率 19/20 (95%)
延迟 p50 0.44s  p95 1.87s  最快 0.36s  最慢 2.10s
```

## Why

When you evaluate a new model provider, three questions matter first:
*Is it up? Does chat complete? How often does it fail, and how slow is the tail?*
`ai-api-probe` answers exactly those, in one file, on any machine with Python 3.

## Tests

```bash
python3 -m unittest test_probe.py
```

## 中文说明

一个零依赖的小工具，用来快速探测 OpenAI 兼容接口：列模型、发一条最小对话做
冒烟测试、连发多次统计成功率与延迟分位数。自托管模型或切换 API 网关/中转站时，
先用它判断线路通不通、稳不稳。

## License

MIT
