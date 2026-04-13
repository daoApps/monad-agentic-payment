# README.md Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the root `README.md` with a comprehensive, architect-focused guide detailing the system's architecture, security model, and AI Agent integrations.

**Architecture:** A single Markdown file at the root of the repository.

**Tech Stack:** Markdown

---

### Task 1: Write Root README.md

**Files:**
- Modify: `README.md` (Create or overwrite in the root directory)

- [ ] **Step 1: Write the README content**

Overwrite `/workspace/monad-agentic-payment/README.md` with the following content:

```markdown
# Monad Agentic Payment 🧠💸

**A secure, programmable payment gateway for autonomous AI Agents on the Monad blockchain.**

## 📖 The Problem
As AI agents (like AutoGPT, LangChain Agents, or Claude) become more autonomous, they increasingly encounter the **402 Payment Required** hurdle. They need to pay for API calls, compute resources, or premium data. However, handing over a funded private key directly to an LLM is a massive security risk—hallucinations or prompt injections could drain the wallet instantly.

## 💡 The Solution
Monad Agentic Payment solves this by introducing a **Safe Multisig Module** that decouples funding from execution. 
- **The Human** controls the Safe (the vault) and sets strict daily limits, single transaction limits, and whitelists.
- **The AI Agent** is given an EOA (Externally Owned Account) private key with *zero* actual funds. It uses this key to sign transactions via our custom module.
- **The Contract** verifies the Agent's signature against the Human's policy. If it passes, the funds are routed directly from the Safe to the destination.

## 🏗️ System Architecture

This project is a full-stack Web3 application comprising three pillars:

### 1. Smart Contract (`/contracts`)
- **`AgentPolicyModule.sol`**: A highly gas-optimized Solidity contract.
- **Features**: Enforces limits and whitelists using the Checks-Effects-Interactions (CEI) pattern. Uses `Custom Errors` instead of `require` strings to minimize execution cost on the high-performance Monad network.

### 2. Human Control Panel (`/frontend`)
- **Tech Stack**: Next.js, React, Wagmi, viem, `@safe-global` SDK.
- **Features**: A dashboard where the human owner can view live on-chain policies. Instead of executing direct writes (which would fail due to module permissions), the frontend acts as a **Proposer**, pushing policy updates and whitelist additions directly to the Safe Transaction Service for multisig approval.

### 3. AI Agent Backend (`/python_backend`)
- **Tech Stack**: Python 3, `AsyncWeb3`, `mcp`, `langgraph`, `langchain-openai`.
- **Agent Wallet SDK**: An asynchronous Python client (`agent_wallet.py`) that handles policy evaluation and transaction signing.
- **MCP Server**: Exposes the wallet logic as a Model Context Protocol (MCP) tool (`pay_agent_transaction`), making it instantly compatible with Claude Desktop or Cursor.
- **Human-in-the-loop (HITL)**: Powered by **LangGraph**. If an agent attempts a payment that exceeds its limit, the `PolicyLimitExceededError` triggers a `NodeInterrupt`. The state graph pauses, waits for human approval via the console, and resumes execution seamlessly.

## 🚀 Core Workflows

### 1. Autonomous 402 Handling
1. Agent attempts to fetch premium data and receives `402 Payment Required`.
2. Agent reads the required amount and destination address.
3. Agent autonomously decides to call the MCP tool `pay_agent_transaction`.
4. Python SDK verifies limits via `AsyncWeb3` and executes the payment on-chain.
5. Agent receives the transaction hash and retrieves the premium data.

### 2. Human-in-the-loop (HITL) Fallback
1. Agent attempts a massive payment (e.g., 1000 MON).
2. Python SDK detects the breach of `singleLimit` or `dailyLimit`.
3. LangGraph intercepts the error and suspends the Agent's thread.
4. Human reviews the request on the console and types `Y`.
5. The Graph resumes, and the Agent continues its workflow.

## 📂 Repository Navigation

- [`/contracts`](./contracts/): Hardhat environment and Solidity source code.
- [`/frontend`](./frontend/): The Next.js Web3 Control Panel.
- [`/python_backend`](./python_backend/): Async Python SDK, CLI, MCP Server, and LangGraph demo scripts.
- [`/docs/superpowers/specs`](./docs/superpowers/specs/): Detailed architectural design documents and implementation plans.
- [`/docs/guides/DEPLOY_SAFE.md`](./docs/guides/DEPLOY_SAFE.md): Guide for deploying your own Safe Transaction Service infrastructure on Monad.
- [`/docs/reviews`](./docs/reviews/): Project development review reports.

## 🛠️ Quick Start (Agent Demo)

To see the autonomous agent in action:

1. Navigate to the backend: `cd python_backend`
2. Configure `.env`:
   ```env
   AGENT_PRIVATE_KEY=0x...
   MODULE_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3
   SAFE_ADDRESS=0x...
   OPENAI_API_KEY=sk-...
   ```
3. Install dependencies: `pip install -r requirements.txt`
4. Run the LangGraph HITL demo: `python3 langgraph_demo.py`
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: update root README with comprehensive architecture and workflow guide"
```