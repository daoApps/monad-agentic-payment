# 迁移后端到 Python (Migrate Backend to Python) Spec

## Why
当前项目的后端和 SDK 使用 Node.js/TypeScript 编写。为了更好的扩展性和利用 Python 生态（例如 AI 和数据分析工具），需要将所有的后端逻辑、MCP 服务器、命令行工具和智能合约部署脚本转换为纯 Python 实现，同时保持现有的 Next.js React 前端不变。此外，为了监控进度和保证项目质量，需要不定期复盘并将报告存储到专门的目录。

## What Changes
- 在 `python_backend/` 目录下创建 Python 运行环境和依赖配置。
- 使用 `web3.py` 重写 `AgentWalletClient`。
- 使用官方的 `mcp` SDK 重写 MCP Server。
- 使用 `argparse` 提供 Python 版本的命令行工具 `cli.py`。
- 使用 `web3.py` 重写部署脚本 `deploy.py`。
- 增加不定期复盘机制，生成的报告将保存在 `docs/reviews/` 目录下。

## Impact
- Affected specs: 后端执行逻辑，部署流程。
- Affected code: `python_backend/*`, `docs/reviews/*`。

## ADDED Requirements
### Requirement: Python Backend Migration
The system SHALL provide a fully functional Python backend that mirrors the functionality of the existing TypeScript backend without requiring any changes to the Next.js frontend.

#### Scenario: Success case
- **WHEN** the user runs the Python CLI or MCP server
- **THEN** it successfully connects to the Monad Testnet, evaluates policies, and executes payments via the agent wallet.

### Requirement: Periodic Review Reports
The system SHALL generate periodic review reports during the implementation process to track progress, challenges, and architectural decisions.

#### Scenario: Success case
- **WHEN** a major milestone is reached
- **THEN** a review report is saved to `docs/reviews/`.