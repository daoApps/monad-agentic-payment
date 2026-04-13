# Monad Agentic Payment 🧠💸

[English](README.md) | [中文](README_CN.md)

**在 Monad 区块链上为自主 AI 代理 (AI Agents) 提供安全、可编程的支付网关。**

## 📖 问题背景
随着 AI 代理（如 AutoGPT、LangChain Agents 或 Claude）变得越来越独立，它们在执行任务时不可避免地会遇到 **402 Payment Required (需要付费)** 的障碍，比如需要调用付费 API 或购买计算资源。然而，直接将存有大量资金的私钥交给大语言模型 (LLM) 是极其危险的——因为模型幻觉或提示词注入攻击可能会在瞬间清空钱包。

## 💡 解决方案
Monad Agentic Payment 通过引入一个 **Safe 多签模块 (Safe Multisig Module)**，将“资金存储”与“执行权限”解耦，完美解决了这个痛点。
- **人类 (The Human)** 掌控 Safe 多签钱包（即金库），并在其中设置严格的单笔限额、每日限额和收款白名单。
- **AI 代理 (The AI Agent)** 会获得一个全新的外部账户 (EOA) 私钥，但这个账户里*没有*任何实际资金。它只能使用这个私钥通过我们定制的模块对交易进行签名。
- **智能合约 (The Contract)** 负责验证代理的签名是否符合人类预设的策略。如果校验通过，资金将直接从 Safe 多签钱包中转出至目标地址。

## 🏗️ 系统架构

本项目是一个全栈 Web3 应用，主要由三大支柱构成：

### 1. 智能合约层 (`/contracts`)
- **`AgentPolicyModule.sol`**: 高度优化 Gas 的 Solidity 合约。
- **特性**: 遵循 Checks-Effects-Interactions (CEI) 模式，强制执行支付限额与白名单校验。由于 Monad 网络的高性能特性，我们全面使用了 `Custom Errors` 取代传统的 `require` 字符串，以最大程度降低执行成本。

### 2. 人类控制台 (`/frontend`)
- **技术栈**: Next.js, React, Wagmi, viem, `@safe-global` SDK.
- **特性**: 为人类管理员提供的可视化仪表盘。管理员可以实时查看链上策略状态。前端并不是粗暴地直接发起写入交易（因为模块权限限制），而是作为一个 **提案机 (Proposer)**，直接将策略更新或白名单添加操作推送到 Safe Transaction Service，等待人类进行多签授权。

### 3. AI 代理后端 (`/python_backend`)
- **技术栈**: Python 3, `AsyncWeb3`, `mcp`, `langgraph`, `langchain-openai`.
- **代理钱包 SDK**: 异步 Python 客户端 (`agent_wallet.py`)，负责在链下预先评估策略并生成交易签名。
- **MCP 服务器**: 将钱包逻辑封装为 Model Context Protocol (MCP) 工具 (`pay_agent_transaction`)，使其能无缝对接 Claude Desktop 或 Cursor 等 AI 助手。
- **人类在环审批 (HITL)**: 基于 **LangGraph** 驱动。如果 Agent 试图发起的支付超出了限额，SDK 抛出的 `PolicyLimitExceededError` 异常将触发图节点中断 (`NodeInterrupt`)。此时，状态图暂停执行，在控制台等待人类批准后，即可无缝恢复后续流程。

## 🚀 核心工作流

### 1. 自动处理 402 付费墙
1. Agent 尝试获取高级数据，收到 `402 Payment Required` 报错。
2. Agent 自主解析出需要支付的金额和收款地址。
3. Agent 决定调用 MCP 工具 `pay_agent_transaction`。
4. Python SDK 通过 `AsyncWeb3` 验证额度策略并在链上执行支付。
5. Agent 拿到交易哈希 (Transaction Hash)，并拿着凭证重新请求数据。

### 2. 人类在环 (HITL) 审批流
1. Agent 试图发起一笔巨额支付（例如 1000 MON）。
2. Python SDK 检测到这违反了 `singleLimit` 或 `dailyLimit`。
3. LangGraph 拦截该错误，并冻结 Agent 的运行线程。
4. 控制台弹出提示，人类管理员审查后输入 `Y`。
5. 图节点恢复运行，Agent 带着“已获批准”的上下文继续完成任务。

## 📂 仓库导航

- [`/contracts`](./contracts/): Hardhat 开发环境与 Solidity 源码。
- [`/frontend`](./frontend/): 基于 Next.js 开发的 Web3 控制台。
- [`/python_backend`](./python_backend/): 异步 Python SDK、命令行工具、MCP 服务器以及 LangGraph 演示脚本。
- [`/docs/superpowers/specs`](./docs/superpowers/specs/): 详尽的系统架构设计文档与实施计划。
- [`/docs/guides/DEPLOY_SAFE.md`](./docs/guides/DEPLOY_SAFE.md): 在 Monad 等定制 EVM 链上部署 Safe Transaction Service 基础设施的指南。
- [`/docs/reviews`](./docs/reviews/): 项目开发过程中的复盘与审查报告。

## 🛠️ 快速启动 (Agent Demo)

体验能够自主决策与付费的 AI Agent：

1. 进入后端目录: `cd python_backend`
2. 配置 `.env` 环境变量:
   ```env
   AGENT_PRIVATE_KEY=0x...
   MODULE_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3
   SAFE_ADDRESS=0x...
   OPENAI_API_KEY=sk-...
   ```
3. 使用 PDM 安装依赖: `pdm install`
4. 运行带有中断机制的 LangGraph 演示: `pdm run python langgraph_demo.py`

## 📦 依赖管理 (PDM)

本项目使用现代化的 [PDM](https://pdm-project.org/) 作为 Python 依赖管理工具，取代了传统的 `requirements.txt`。

- **安装依赖**: `pdm install` (将读取 `pdm.lock` 文件，确保环境完全一致)
- **运行脚本**: 在执行命令前加上 `pdm run` 即可 (例如: `pdm run python cli.py pay ...`)
- **添加新包**: `pdm add <包名>`
- **添加开发依赖**: `pdm add -dG test <包名>`
- **运行单元测试**: `pdm run pytest tests/`
