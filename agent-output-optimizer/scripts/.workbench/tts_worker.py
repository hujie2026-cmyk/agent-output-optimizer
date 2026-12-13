# -*- coding: utf-8 -*-
"""edge-tts 合成 worker：由 .workbench/server.py 用主环境 Python 调用（本地服务自带
runtime 的 asyncio 有缺陷，同进程 loopback 连接会挂起，故放在主环境跑）。
用法: python tts_worker.py --text-file in.txt --out out.mp3 --voice zh-CN-XiaoxiaoNeural --rate +0%
"""
import argparse
import asyncio
import sys

import edge_tts


import os

async def _do_synth(text: str, voice: str, rate: str, out_path: str) -> None:
    t = edge_tts.Communicate(text, voice=voice, rate=rate)
    with open(out_path, "wb") as f:
        has_audio = False
        async for chunk in t.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
                has_audio = True
        if not has_audio:
            raise RuntimeError("No audio chunks received")

async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default="zh-CN-XiaoxiaoNeural")
    ap.add_argument("--rate", default="+0%")
    a = ap.parse_args()

    try:
        with open(a.text_file, encoding="utf-8") as f:
            text = f.read().strip()
    except OSError as e:
        print("worker: 读文本失败 %s" % e, file=sys.stderr)
        raise SystemExit(2)

    if not text:
        raise SystemExit(3)

    # 优先直连：清空容易导致 Bing WebSocket 403 / 丢包的代理变量
    saved_proxies = {}
    for k in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]:
        if k in os.environ:
            saved_proxies[k] = os.environ.pop(k)

    try:
        await _do_synth(text, a.voice, a.rate, a.out)
    except Exception as first_err:
        # 直连若不通，再恢复代理重试
        os.environ.update(saved_proxies)
        try:
            await _do_synth(text, a.voice, a.rate, a.out)
        except Exception:
            raise first_err


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("worker: 合成失败 %s: %s" % (type(e).__name__, str(e)[:200]), file=sys.stderr)
        raise SystemExit(1)
