# Agent Output Optimizer 发布约定

开发目录下的 agent-output-optimizer 是唯一 Skill 源。页面逻辑改 scripts/.workbench/page-script.js，版式改 scripts/客户工作页-模板.html。模板正文仅含示例占位，用户成品只更新外壳，保留主文和版本哈希。保持中性页面、普通窗口最大化、独立窗口路由和静默验收。

本机发布须先执行 python -B release.py build，然后运行 tests 下相关用例，在隔离目录试装并验证。用 local 目录中的同步入口核验各 Agent 的真实指向、更新历史文件和本机运行版本，再同步飞书原文档的 Skill 附件和提示词。下载附件核对 SHA-256。任一环节失败均记为待同步。禁止用上次成功记录代替当前核对。用户当次要求暂停外部同步时只执行本地部分。

GitHub 仅在明确要求时发布。local、dist、.private 以及个人样本和启动配置只供本机使用。
