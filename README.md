# Agent Output Optimizer

把 Markdown、普通 HTML 和 Agent 输出整理成可继续编辑的本地工作页。适用于 Windows 10/11，需 Python 3.10+。打开独立窗口时需要 Microsoft Edge。客户端需要允许打开 127.0.0.1 的本机网址。

> **开发者服务 · 工作台定制与付费订阅**
>
> 需要定制运营工作台吗？其他类型的工作台也可以提前沟通需求。
>
> 想半价购买 AGY 或 GPT 付费订阅吗？欢迎加微信咨询具体套餐和适用条件。
>
> **开发者微信号：529771007**

## 安装

解压发行包，进入 agent-output-optimizer 目录，阅读安装提示词。将压缩包交给支持本地文件和命令的 Agent，或运行 python install.py --agent codex。其他参数可选 workbuddy、agy、cursor。更新前保存已打开的工作页。安装器先备份已有同名技能，随后切换目录。新开对话以加载技能。

## 使用

在已安装技能目录运行 python scripts/workpage.py --check，然后用 python scripts/workpage.py input.md --out output.html 生成新文件。把返回的网址交给当前对话的侧栏浏览器。重新打开时运行 python scripts/workpage.py output.html。生成器拒绝覆盖现有目标。编辑器停笔后自动写回，版本冲突时请核对原文件。

保存服务仅监听本机 18790，运行时数据位于 %LOCALAPPDATA%\AgentOutputOptimizer。不同 Agent 共享服务，升级后如果提示旧版仍在运行，保存文档后重启机器。在线朗读需要可选的 edge-tts 包和网络，会向语音服务发送所选文本。未安装时可选择系统音色。仅打开可信文档。

## 开发

工作页脚本以 `agent-output-optimizer/scripts/.workbench/page-script.js` 为准。运行 `python release.py build` 同步 HTML 模板并构建 ZIP。`tests` 中的 Python 测试使用独立端口和临时文档，浏览器测试需 Node.js、Playwright 和 Edge。

## 许可证

代码和文档以 [MIT](./LICENSE) 发布。主题图片随包提供，保留各自的权利归属。[首版发布说明](./RELEASE-NOTES.md)
