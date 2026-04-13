# Safe Tx Service & LangGraph HITL Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a Safe deployment guide, prepare the frontend for real Safe Tx Service API integration, and build a stateful LangGraph demo that gracefully interrupts on policy limit violations to wait for human approval.

**Architecture:** 
1. `DEPLOY_SAFE.md` will explain how to run Safe Infrastructure via Docker.
2. The frontend will accept `NEXT_PUBLIC_SAFE_TX_SERVICE_URL`.
3. A new `langgraph_demo.py` will use LangGraph's `StateGraph`, `MemorySaver`, and `NodeInterrupt` to pause execution when the `pay_for_service` tool raises a `PolicyLimitExceededError`. The script will prompt the console for `Y/n`, and then resume the graph with the injected human approval.

**Tech Stack:** Markdown, React/Next.js, Python 3, langgraph, langchain-openai

---

### Task 1: Create Safe Deployment Guide

**Files:**
- Create: `docs/guides/DEPLOY_SAFE.md`

- [ ] **Step 1: Write the deployment guide**

```markdown
# Deploying Safe Transaction Service on Custom EVM Chains

If you are running Monad Mainnet or a custom testnet without official Safe infrastructure, you must deploy your own Safe Transaction Service to enable "One-Click Propose" features in the Agentic Payment frontend.

## Architecture
The Safe infrastructure consists of several microservices:
1. **PostgreSQL**: Database for storing transactions and indexer states.
2. **Redis**: Caching and task queues.
3. **Safe Config Service**: Manages chain configurations.
4. **Safe Transaction Service**: The core API for proposing and indexing transactions.
5. **Safe Events Service** (Optional): For webhook notifications.

## Deployment via Docker Compose
The easiest way to run the stack is using the official `safe-infrastructure` repository.

```bash
git clone https://github.com/safe-global/safe-infrastructure.git
cd safe-infrastructure
```

Modify the `.env` file to point to your Monad RPC:
```env
RPC_NODE_URL=https://testnet-rpc.monad.xyz
CHAIN_ID=10143
```

Start the stack:
```bash
docker-compose up -d
```

## Updating the Frontend
Once your Safe Transaction Service is running (e.g., at `http://localhost:8000`), update your frontend configuration:

1. Copy `.env.local.example` to `.env.local`
2. Set `NEXT_PUBLIC_SAFE_TX_SERVICE_URL=http://localhost:8000`
3. Restart the Next.js development server.

The frontend will now automatically route proposals to your local Safe infrastructure instead of the placeholder URL.
```

- [ ] **Step 2: Commit**

```bash
mkdir -p docs/guides
git add docs/guides/DEPLOY_SAFE.md
git commit -m "docs: add guide for deploying custom safe transaction service"
```

### Task 2: Prepare Frontend Env Configuration

**Files:**
- Create: `frontend/.env.local.example`
- Modify: `frontend/src/lib/safe.ts`

- [ ] **Step 1: Create .env.local.example**

```text
NEXT_PUBLIC_SAFE_TX_SERVICE_URL=https://transaction.safe.monad-testnet.xyz
```

- [ ] **Step 2: Update safe.ts**

Update `frontend/src/lib/safe.ts` to use the environment variable instead of the hardcoded placeholder.
Modify lines 26-28 in `frontend/src/lib/safe.ts` to:

```typescript
  // 3. Initialize Safe API Kit for Monad
  const txServiceUrl = process.env.NEXT_PUBLIC_SAFE_TX_SERVICE_URL || 'https://transaction.safe.monad-testnet.xyz';
  const safeService = new SafeApiKit({
```

- [ ] **Step 3: Commit**

```bash
git add frontend/.env.local.example frontend/src/lib/safe.ts
git commit -m "feat: use env var for safe tx service url"
```

### Task 3: Create LangGraph HITL Demo

**Files:**
- Create: `python_backend/langgraph_demo.py`

- [ ] **Step 1: Write the LangGraph script**

```python
import os
import sys
import asyncio
from typing import Annotated, TypedDict, List
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import NodeInterrupt
from langgraph.prebuilt import ToolNode

from mock_api import fetch_premium_weather
from agent_wallet import AgentWalletClient
from exceptions import PolicyLimitExceededError, AgentNotActiveError

load_dotenv()

# 1. Define State
class State(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    human_approved: bool

# 2. Define Tools
@tool
def get_weather(tx_hash: str = None) -> str:
    """Fetches premium weather data. Returns 402 if unpaid. Pass tx_hash after payment."""
    return fetch_premium_weather(tx_hash)

@tool
async def pay_for_service(to: str, amount: str, reason: str) -> str:
    """Executes a payment on the blockchain. Returns tx_hash."""
    private_key = os.getenv("AGENT_PRIVATE_KEY")
    module_address = os.getenv("MODULE_ADDRESS")
    safe_address = os.getenv("SAFE_ADDRESS")
    
    client = AgentWalletClient(private_key)
    try:
        tx_hash = await client.pay(module_address, safe_address, to, amount, reason)
        return f"Success. Hash: {tx_hash}"
    except PolicyLimitExceededError:
        # Returning a specific string that the agent logic will catch to trigger interrupt
        return "APPROVAL_REQUIRED: Payment exceeds autonomous limits."
    except Exception as e:
        return f"Error: {str(e)}"

tools = [get_weather, pay_for_service]
tool_node = ToolNode(tools)

# 3. Define Agent Node
async def call_model(state: State):
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    llm_with_tools = llm.bind_tools(tools)
    
    # If human approved is injected, we append a system instruction to tell the LLM
    messages = state["messages"]
    if state.get("human_approved"):
        messages.append(HumanMessage(content="The human has approved the transaction. You may proceed or inform the user it is proposed."))
        
    response = await llm_with_tools.ainvoke(messages)
    return {"messages": [response]}

# 4. Define Routing Logic
def should_continue(state: State):
    messages = state["messages"]
    last_message = messages[-1]
    
    if not last_message.tool_calls:
        return END
        
    return "tools"

def check_approval(state: State):
    messages = state["messages"]
    last_message = messages[-1]
    
    # If the last message is a tool response saying APPROVAL_REQUIRED, interrupt
    if isinstance(last_message, ToolMessage) and "APPROVAL_REQUIRED" in last_message.content:
        # We only interrupt if the human hasn't already approved it in this state
        if not state.get("human_approved"):
            return "human_approval"
            
    return "agent"

# 5. Define Human Node
def human_approval_node(state: State):
    # This node raises an interrupt. The graph stops here.
    raise NodeInterrupt("Transaction exceeds limit. Human approval required.")

# 6. Build Graph
workflow = StateGraph(State)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)
workflow.add_node("human_approval", human_approval_node)

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
workflow.add_conditional_edges("tools", check_approval, {"human_approval": "human_approval", "agent": "agent"})
workflow.add_edge("human_approval", "agent")

memory = MemorySaver()
app = workflow.compile(checkpointer=memory)

# 7. Execution Logic
async def main():
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY is not set.")
        sys.exit(1)
        
    thread = {"configurable": {"thread_id": "1"}}
    
    print("\n🤖 Agent: Starting task: Fetch weather data (Cost > limit to trigger HITL)")
    # We ask for a weather fetch that requires a large payment to trigger the limit
    initial_input = {"messages": [HumanMessage(content="Please fetch the premium weather data. If it requires payment, pay up to 10 MON.")]}
    
    try:
        async for event in app.astream(initial_input, thread, stream_mode="values"):
            message = event["messages"][-1]
            if isinstance(message, AIMessage) and message.content:
                print(f"🤖 AI: {message.content}")
            elif isinstance(message, ToolMessage):
                print(f"🛠️ Tool: {message.content}")
    except NodeInterrupt as e:
        print(f"\n⏸️ GRAPH PAUSED: {e}")
        
        # Simulating console input for HITL
        user_input = input("\n⚠️ The payment exceeds autonomous limits. Do you approve this transaction? [Y/n]: ")
        
        if user_input.lower() == 'y':
            print("✅ Human approved. Resuming graph...")
            # Resume graph with injected state
            async for event in app.astream({"human_approved": True}, thread, stream_mode="values"):
                message = event["messages"][-1]
                if isinstance(message, AIMessage) and message.content:
                    print(f"🤖 AI: {message.content}")
        else:
            print("❌ Human rejected. Aborting.")

if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/langgraph_demo.py
git commit -m "feat: add langgraph human-in-the-loop demo for limit exceeded"
```