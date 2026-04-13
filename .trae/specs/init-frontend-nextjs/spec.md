# Init Frontend with Next.js, wagmi, and shadcn/ui Spec

## Why
目前 Monad Agentic Payment 的核心合约和 SDK 已经就绪，需要一个面向用户的 Dashboard 来处理人机协同审批（Human-in-the-loop）、配置 Agent 权限策略和 Session Key。选用 Next.js + wagmi + shadcn/ui 是目前 Web3 领域兼顾开发效率、安全性与交互体验的最佳实践。

## What Changes
- 在根目录新增 `frontend` 目录，初始化 Next.js (App Router) 前端项目。
- 集成 Tailwind CSS 作为基础样式引擎。
- 集成 shadcn/ui 组件库，快速构建现代科技感 Dashboard 界面。
- 集成 viem, wagmi, 和 RainbowKit 用于 Monad 测试网的钱包连接和链上交互。
- 构建基础的 Agent Dashboard 页面，包括策略配置面板和待审批交易池。

## Impact
- Affected specs: 无（全新引入的前端工程）。
- Affected code: 新增 `frontend/` 目录结构及其配置，不影响原有 `contracts/` 和 `src/` (SDK) 目录。

## ADDED Requirements
### Requirement: Frontend Infrastructure
The system SHALL provide a Next.js based web application configured with Tailwind CSS and shadcn/ui components.

#### Scenario: Success case
- **WHEN** user starts the development server
- **THEN** the Next.js app loads successfully with Tailwind styles applied.

### Requirement: Web3 Integration
The system SHALL provide wallet connection capabilities using RainbowKit and wagmi, configured specifically for the Monad Testnet (Chain ID 10143).

#### Scenario: Success case
- **WHEN** user clicks "Connect Wallet"
- **THEN** RainbowKit modal opens, allows connection, and switches to Monad Testnet.

### Requirement: Agent Dashboard
The system SHALL provide a basic dashboard UI to display agent policies and pending human-in-the-loop approvals.

#### Scenario: Success case
- **WHEN** user navigates to the dashboard
- **THEN** they see panels for configuring Agent limits and viewing pending transactions waiting for Safe execution.
