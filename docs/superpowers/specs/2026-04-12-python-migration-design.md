# 后端 Python 迁移设计文档

## 1. 概述
本设计的目标是将 Monad Agentic Payment 项目中所有基于 TypeScript 的后端和工具链迁移到纯 Python 实现，同时保留现有的 Next.js (React) 前端。新的 Python 后端将负责与智能合约交互、运行 MCP 服务器、执行命令行 (CLI) 操作以及部署智能合约。

## 2. 架构与技术栈
- **区块链交互:** `web3.py` (替代 Node.js 环境下的 `viem` 和 `ethers.js`)
- **MCP 服务器:** 官方的 `mcp` Python SDK (替代 Node.js 环境下的 `@modelcontextprotocol/sdk`)
- **环境变量管理:** `python-dotenv` (替代 Node.js 的 `dotenv`)
- **CLI 框架:** `argparse` (替代原生的 `process.argv` 参数处理)
- **合约编译/部署:** 结合 Foundry (`forge` / `cast`) 或标准 `solc` 编译产物，使用 `web3.py` 脚本完成部署 (替代现有的 Hardhat 部署脚本)

## 3. 目录结构变更
新编写的 Python 文件将统一放置在新建的 `python_backend` 目录中（或者也可以直接替换 `src/` 目录中的文件，但在过渡期间保持目录分离会更清晰）。
- `python_backend/agent_wallet.py`: 等同于原 `AgentWalletClient` 的 Python 类
- `python_backend/mcp_server.py`: Python 版的 MCP 服务器实现
- `python_backend/cli.py`: 用于执行支付测试的 Python 命令行工具
- `python_backend/deploy.py`: 用于部署 `AgentPolicyModule.sol` 的 Python 部署脚本
- `python_backend/requirements.txt` (或 `pyproject.toml`): 记录 Python 依赖项

## 4. 核心组件设计
### 4.1. Agent 钱包 (`agent_wallet.py`)
定义一个 `AgentWalletClient` 类，初始化时需传入 Agent 的私钥和 RPC 节点 URL。
- **`get_policy(module_address, safe_address, agent_address)`**: 调用智能合约上的 `policies` 视图函数，读取当前策略状态。
- **`pay(module_address, safe_address, to, amount_eth, reason)`**: 
  - 将输入的以太币数量转换为 Wei。
  - 检查策略限制（包括是否激活、单笔限额、每日剩余限额）。
  - 如果超出限额，进行优雅降级（打印警告或建议采用人类参与的二次审批流程，这与当前 TypeScript 版本的行为保持一致）。
  - 如果在限额范围内，则构建并使用 Agent 私钥签名 `executePayment` 交易，然后发送上链。

### 4.2. MCP 服务器 (`mcp_server.py`)
- 初始化一个 FastMCP 服务器（或直接使用底层的 MCP SDK）。
- 注册一个名为 `pay_agent_transaction` 的工具，接收参数包括 `to`（接收地址）、`amount`（金额）和 `reason`（支付原因）。
- 从环境变量中读取 `AGENT_PRIVATE_KEY`、`MODULE_ADDRESS` 和 `SAFE_ADDRESS`。
- 调用 `AgentWalletClient.pay` 方法，并返回交易哈希或错误信息。
- 服务器运行在 `stdio`（标准输入输出）传输层上。

### 4.3. 命令行工具 (`cli.py`)
- 使用 `argparse` 提供简单的命令行入口。
- 命令格式: `python python_backend/cli.py pay <接收方地址> <MON金额> <原因>`
- 读取环境变量，并通过实例化 `AgentWalletClient` 执行支付操作。

### 4.4. 部署脚本 (`deploy.py`)
- 动态读取已编译好的合约 ABI 和 Bytecode（可以从 Hardhat 的 artifacts 目录中读取，或通过执行 `forge build` 后读取其输出的 JSON 文件）。
- 使用 `web3.py` 并结合部署者的私钥，将智能合约一键部署到 Monad 测试网。

## 5. 数据流与接口交互
- **合约 ABI:** Python 脚本需要能访问到 `AgentPolicyModule` 的 ABI，我们将通过动态加载编译生成的 JSON 产物来实现。
- **前端兼容性:** Python 后端是直接与区块链网络通信的，而前端应用也是独立向区块链读取数据的。因此，Python 代码与 Next.js 前端之间不需要直接进行 API 集成，这保证了现有用户界面可以“零感知”地继续正常工作。

## 6. 错误处理与边界情况
- **缺失环境变量:** `mcp_server.py` 和 `cli.py` 必须在初始化 `web3.py` 前，严格校验必需的环境变量是否已配置。
- **RPC 节点故障:** `web3.py` 的调用必须捕获网络超时和合约 Revert 错误，并在 CLI 或 MCP 的返回结果中提供清晰的错误提示。
- **Nonce 管理:** 发送交易时，`web3.py` 必须准确追踪当前账户的 Nonce，以避免出现“nonce too low”等常见错误。

## 7. 测试方案
- 手动测试 CLI 工具，验证其是否能正确读取链上策略并成功执行支付交易。
- 验证 Python 版的 MCP 服务器是否能够正确地向兼容的客户端（例如 Claude 桌面端应用程序或自定义的测试脚本）注册并暴露支付工具。