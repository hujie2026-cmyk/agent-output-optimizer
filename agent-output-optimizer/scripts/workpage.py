"""Windows workpage entry point. Run from the installed skill folder."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

HERE = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:18790"
HTTP = build_opener(ProxyHandler({}))
VERSION = "1.0.0"


def health():
    try:
        with HTTP.open(BASE + "/health", timeout=2) as response:
            info = json.load(response)
    except (OSError, ValueError):
        return None
    if info.get("service") != "ai-talkie-receiver" or not info.get("ok"):
        raise RuntimeError("端口 18790 已有其他服务，请检查本机配置。")
    if info.get("build") != VERSION:
        raise RuntimeError("正在运行旧版工作页服务。保存已打开的文档，重启电脑后再试。")
    return info


def ensure_service():
    if health():
        return
    server = HERE / ".workbench" / "server.py"
    data = Path(os.environ["LOCALAPPDATA"]) / "AgentOutputOptimizer"
    data.mkdir(parents=True, exist_ok=True)
    python = Path(sys.executable).with_name("pythonw.exe")
    with (data / "startup.log").open("ab") as log:
        subprocess.Popen([str(python), "-B", str(server), "--data-dir", str(data),
                          "--first-port", "18790", "--last-port", "18790"],
                         cwd=server.parent, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(40):
        time.sleep(0.25)
        if health():
            return
    raise RuntimeError("工作页服务未启动，请检查 " + str(data / "startup.log"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("需要 Windows 10/11 和 Python 3.10 或更高版本。")
    if args.check:
        ensure_service()
        print("OK", VERSION)
        return
    if not args.source or not args.source.is_file():
        parser.error("请指定有效的源文件。")
    source = args.source.resolve()
    html = source.suffix.lower() in (".html", ".htm")
    if html and not args.out:
        target = source
        if 'data-workbench-id="customer-workpage-v1"' not in source.read_text(encoding="utf-8-sig"):
            parser.error("普通 HTML 需通过 --out 指定新文件。")
    else:
        if not args.out or args.out.suffix.lower() not in (".html", ".htm"):
            parser.error("请用 --out 指定 HTML 文件。")
        target = args.out.resolve()
        if target.exists():
            parser.error("目标已存在。打开已有工作页，或为新版本选择其他文件名。")
        command = [sys.executable, "-B", str(HERE / "md2workpage.py"), str(source),
                   "--out", str(target), "--no-open"]
        if html:
            command.append("--from-html")
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    ensure_service()
    url = BASE + "/view?" + urlencode({"file": str(target)})
    with HTTP.open(url, timeout=10) as response:
        if b"window.__workbenchPath=" not in response.read():
            raise RuntimeError("工作页地址校验失败。")
    print(url)


if __name__ == "__main__":
    main()
