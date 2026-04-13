# AI Agent Integration Demo Spec

## 1. Overview
The final phase of the Monad Agentic Payment project is to build an end-to-end Python AI Agent demo. This script will demonstrate how an autonomous agent powered by LangChain and an LLM can encounter a paywall (HTTP 402), parse the cost, autonomously execute a payment using our custom MCP tool, and then successfully retrieve the paid data.

## 2. Goals
- **LangChain Integration**: Connect the Python MCP Server tool (`pay_agent_transaction`) to a LangChain agent.
- **Autonomous Handling**: Implement a mock scenario where the agent encounters an `x402 Payment Required` header and resolves it without human intervention (as long as it falls within the policy limits set on the Safe).
- **Extensibility**: Serve as a reference implementation for future agentic workflows built on top of the `AgentPolicyModule`.

## 3. Architecture & Tech Stack
- **AI Framework**: LangChain (specifically `langchain-openai` or `langchain-anthropic` depending on user's API key availability).
- **Tooling**: `@modelcontextprotocol/sdk` (Python client) to interface with the `mcp_server.py` we built earlier.
- **Mock Service**: A simple Python function simulating a paid API endpoint that returns 402 if unpaid, and 200 with data if paid.

## 4. Components

### 4.1 Mock Paid API (`mock_api.py`)
A simulated endpoint function `fetch_premium_data(tx_hash: str = None)`:
- If `tx_hash` is not provided or invalid: Raises a custom exception or returns a JSON string indicating `402 Payment Required`, including the required `amount` (e.g., 0.001 MON) and `payTo` address.
- If `tx_hash` is valid: Returns the "Premium Weather Data".

### 4.2 MCP Client Wrapper (`mcp_client.py`)
A LangChain-compatible Tool wrapper that:
- Starts the `mcp_server.py` process via stdio.
- Parses the tools exposed by the server.
- Registers `pay_agent_transaction` as a `StructuredTool` in LangChain.

### 4.3 Agent Script (`run_agent.py`)
- Initializes an LLM (e.g., `ChatOpenAI`).
- Creates an agent equipped with two tools:
  1. `fetch_premium_data` (The API it wants to call)
  2. `pay_agent_transaction` (The MCP tool to pay for things)
- **Prompt**: "Please get the premium weather data. If it requires payment, you are authorized to pay up to 0.01 MON using your payment tool."
- **Expected Flow**:
  - Agent calls `fetch_premium_data()`.
  - Receives `402` with required amount and address.
  - Agent decides to call `pay_agent_transaction(to, amount, reason)`.
  - Tool returns a transaction hash.
  - Agent calls `fetch_premium_data(tx_hash="0x...")`.
  - Receives the data and outputs the final result.

## 5. Security & Edge Cases
- The LLM will be instructed to only pay if the requested amount is below a certain threshold.
- The underlying `AgentWalletClient` will still enforce the hard on-chain limits (single/daily) defined in the Safe, providing a hardware-level safety net even if the LLM hallucinates or goes rogue.