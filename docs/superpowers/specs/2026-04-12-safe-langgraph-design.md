# Safe Tx Service & LangGraph Human-in-the-loop Design

## 1. Overview
This specification addresses two advanced features from our roadmap:
1. **Safe Transaction Service Integration**: Documenting the deployment of a Safe Transaction Service on a new EVM chain (like Monad) and preparing the frontend configuration.
2. **LangGraph Human-in-the-loop (HITL)**: Upgrading our autonomous agent demo to a stateful LangGraph application that gracefully interrupts and waits for human approval when the `PolicyLimitExceededError` is triggered.

## 2. Safe Transaction Service Guidelines
We will create a comprehensive guide (`DEPLOY_SAFE.md`) explaining the architecture of Safe's backend services (Transaction Service, Events Service, Postgres, Redis).
We will also update `frontend/.env.local.example` and `frontend/src/lib/safe.ts` to consume a `NEXT_PUBLIC_SAFE_TX_SERVICE_URL` variable, ensuring it is a one-line change to activate the feature on Monad Mainnet.

## 3. LangGraph HITL Implementation
We will create a new Python script `langgraph_demo.py` in `python_backend`.

### 3.1 Architecture
- **State Graph**: We will define a `StateGraph` containing an `agent` node and a `tools` node.
- **Checkpointer**: We will use a `MemorySaver` to persist graph state, which is mandatory for pausing and resuming (interrupts).
- **Tool Error Handling**: We will modify the `pay_for_service` tool. Instead of silently returning a string when `PolicyLimitExceededError` occurs, it will raise a specific error or return a structured response indicating "APPROVAL_REQUIRED".
- **Conditional Edges**: After the tool node executes, if the output indicates an approval is required, the graph will route to a `human_approval` node.
- **Interrupts**: The `human_approval` node will call `interrupt()` (or the LangGraph equivalent `NodeInterrupt`), suspending the agent.
- **Resumption**: The console script will prompt the user (e.g., `[Y/n]`). If approved, the script will inject the state `{"approved": True}` into the graph and resume execution. The agent will then generate the fallback action (e.g., proposing the transaction to Safe instead of executing it autonomously).

### 3.2 Flow Diagram
```
User Request
  |
  v
[ Agent Node ] ---> decides to pay
  |
  v
[ Tool Node ] ---> tries `pay_for_service`
  |
  +-- Success -> [ Agent Node ] -> Final Answer
  |
  +-- Limit Exceeded -> [ Human Approval Node (INTERRUPT) ]
                              |
                     (Script waits for CLI input)
                              |
                      (User inputs "Y")
                              |
                      [ Resume Agent ] ---> creates Safe Proposal instead of direct payment -> Final Answer
```

## 4. Execution Plan
1. Create `docs/guides/DEPLOY_SAFE.md`.
2. Update `frontend/.env.local.example` and `safe.ts` to use `NEXT_PUBLIC_SAFE_TX_SERVICE_URL`.
3. Implement `python_backend/langgraph_demo.py`.
4. Test the graph by intentionally requesting a high payment amount to trigger the interrupt.