# Tasks
- [x] Task 1: 初始化 Python 运行环境
  - [x] SubTask 1.1: 创建 `python_backend/requirements.txt` 并包含 web3, python-dotenv, mcp 等依赖。
  - [x] SubTask 1.2: 更新项目根目录的 `.gitignore` 忽略 Python 生成的临时文件和虚拟环境。
- [x] Task 2: 实现 Agent 钱包客户端 (Agent Wallet Client)
  - [x] SubTask 2.1: 在 `python_backend/agent_wallet.py` 中编写 `AgentWalletClient` 类，实现 `get_policy` 和 `pay` 方法。
  - [x] SubTask 2.2: 编写复盘报告并存储到 `docs/reviews/review-task2.md`。
- [x] Task 3: 实现命令行工具 (CLI Tool)
  - [x] SubTask 3.1: 在 `python_backend/cli.py` 中使用 `argparse` 实现命令行接口，调用钱包执行支付。
- [x] Task 4: 实现 MCP 服务器 (MCP Server)
  - [x] SubTask 4.1: 在 `python_backend/mcp_server.py` 中使用 `mcp` SDK 提供 `pay_agent_transaction` 工具。
  - [x] SubTask 4.2: 编写复盘报告并存储到 `docs/reviews/review-task4.md`。
- [x] Task 5: 实现部署脚本 (Deployment Script)
  - [x] SubTask 5.1: 在 `python_backend/deploy.py` 中实现合约的一键部署逻辑。
- [x] Task 6: 最终复盘报告
  - [x] SubTask 6.1: 总结整个 Python 迁移过程并生成 `docs/reviews/final-migration-report.md`。

# Task Dependencies
- [Task 2] depends on [Task 1]
- [Task 3] depends on [Task 2]
- [Task 4] depends on [Task 2]
- [Task 5] depends on [Task 1]
- [Task 6] depends on [Task 2], [Task 3], [Task 4], [Task 5]