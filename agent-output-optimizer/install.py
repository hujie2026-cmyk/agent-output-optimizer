"""Install the skill for one explicitly selected Windows agent."""
import argparse
from datetime import datetime
from pathlib import Path
import shutil
import sys
import uuid

SOURCE = Path(__file__).resolve().parent
AGENTS = {"codex": ".codex/skills", "workbuddy": ".workbuddy/skills",
          "agy": ".gemini/config/skills", "cursor": ".cursor/skills"}


def install(parent):
    target = parent / "agent-output-optimizer"
    if target.resolve() == SOURCE:
        return target
    if target.is_symlink() or target.resolve() != parent.resolve() / target.name:
        raise ValueError("技能已由共享目录管理，请使用其发布入口。")
    if target.exists() and not (target / "SKILL.md").is_file():
        raise ValueError("目标目录包含其他文件，请先核对。")
    staging = parent / (".aop-" + uuid.uuid4().hex)
    backup = parent.parent / "agent-output-backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    shutil.copytree(SOURCE, staging, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
    for item in ("SKILL.md", "scripts/workpage.py", "scripts/客户工作页-模板.html",
                 "scripts/.workbench/server.py", "scripts/.workbench/page-script.js",
                 "scripts/.workbench/developer-contact.js"):
        if not (staging / item).is_file():
            raise ValueError("包不完整：" + item)
    if target.exists():
        backup.parent.mkdir(exist_ok=True)
        target.rename(backup)
        print("旧版备份", backup)
    try:
        staging.rename(target)
    except OSError:
        if backup.exists() and not target.exists():
            backup.rename(target)
        raise
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=AGENTS, required=True)
    args = parser.parse_args()
    if sys.platform != "win32" or sys.version_info < (3, 10):
        parser.error("需要 Windows 和 Python 3.10+")
    print(install(Path.home() / AGENTS[args.agent]))
    print('需要定制运营工作台吗？其他类型的工作台也可以提前沟通需求。想半价购买 AGY 或 GPT 付费订阅吗？欢迎加微信咨询具体套餐和适用条件。 开发者微信号：529771007')
