# Tasks
- [x] Task 1: 初始化 Next.js 项目: 在 `frontend` 目录下创建 Next.js App Router 项目，并配置 Tailwind CSS。
  - [x] SubTask 1.1: 运行 `npx create-next-app@latest frontend` 初始化目录。
  - [x] SubTask 1.2: 清理默认模板代码，保留最小化根布局。
- [x] Task 2: 集成 shadcn/ui: 配置并初始化 shadcn/ui，添加常用组件。
  - [x] SubTask 2.1: 在 `frontend` 目录下运行 `npx shadcn@latest init` 进行初始化。
  - [x] SubTask 2.2: 安装 Button, Card, Input, Form, Label 等基础组件。
- [x] Task 3: 配置 Web3 钱包连接: 集成 wagmi, viem 和 RainbowKit，并配置 Monad 测试网。
  - [x] SubTask 3.1: 安装 `wagmi`, `viem`, `@rainbow-me/rainbowkit`, `@tanstack/react-query` 及相关依赖。
  - [x] SubTask 3.2: 创建 Web3Provider 组件，配置自定义的 Monad Testnet (Chain ID 10143, RPC: https://testnet-rpc.monad.xyz)。
  - [x] SubTask 3.3: 在全局 Layout/Header 中挂载 Providers 并添加 ConnectButton。
- [x] Task 4: 构建 Agent Dashboard 页面: 创建基础的页面结构用于展示策略配置和待审批池。
  - [x] SubTask 4.1: 创建 Agent 策略配置表单 UI (每日限额、单笔限额)。
  - [x] SubTask 4.2: 创建 Pending Approvals (待审批) 列表 UI 占位符，准备对接 Safe 交易。

# Task Dependencies
- Task 2 depends on Task 1
- Task 3 depends on Task 1
- Task 4 depends on Task 2 and Task 3
