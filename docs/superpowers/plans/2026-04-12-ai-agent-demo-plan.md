# AI Agent Integration Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a Python script that uses LangChain to create an autonomous agent that encounters a 402 Payment Required error, pays for it using our MCP tool, and successfully retrieves the data.

**Architecture:** We will create a mock API function that acts as a tool for the agent. The agent will also be equipped with the `pay_agent_transaction` tool directly from our Python codebase (no need for stdio pipes if we just import the FastMCP instance, but to be strictly "MCP", we'll just import the python function as a standard LangChain tool for simplicity in this demo, or we can use `langchain_mcp_adapters` if available. Since `langchain_mcp_adapters` might be bleeding edge, wrapping our python function directly as a `@tool` is the most robust way to demonstrate the logic).

**Tech Stack:** Python 3, langchain, langchain-openai, python-dotenv

---

### Task 1: Setup LangChain Environment

**Files:**
- Modify: `python_backend/requirements.txt`

- [ ] **Step 1: Add dependencies**

```text
web3>=6.15.0
python-dotenv>=1.0.1
mcp>=1.0.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
langchain>=0.1.0
langchain-openai>=0.0.2
langgraph>=0.0.20
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/requirements.txt
git commit -m "chore: add langchain dependencies for ai agent demo"
```

### Task 2: Create Mock API Tool

**Files:**
- Create: `python_backend/mock_api.py`

- [ ] **Step 1: Write the mock API**

```python
import json

class PaymentRequiredError(Exception):
    def __init__(self, message, requirements):
        super().__init__(message)
        self.requirements = requirements

def fetch_premium_weather(tx_hash: str = None) -> str:
    """
    Fetches the premium weather data. If you don't have a tx_hash, call it without arguments first.
    If it requires payment, it will raise an error with the payment details.
    Once you have paid, call this again passing the tx_hash.
    """
    if not tx_hash:
        # Simulate 402 Payment Required
        requirements = {
            "payTo": "0x5555555555555555555555555555555555555555",
            "amount": "0.001",
            "network": "Monad Testnet",
            "reason": "Premium Weather Data Access"
        }
        return json.dumps({
            "status": 402,
            "error": "Payment Required",
            "requirements": requirements,
            "message": "You must pay the required amount to the payTo address, then call this function again with the tx_hash."
        })
    
    # Simulate verification of tx_hash (in a real app, we'd check the blockchain)
    if tx_hash.startswith("0x") and len(tx_hash) > 10:
        return json.dumps({
            "status": 200,
            "data": {
                "location": "Monad City",
                "temperature": "72F",
                "condition": "Sunny with a chance of high TPS",
                "forecast": "Clear skies, low gas fees."
            }
        })
    else:
        return json.dumps({
            "status": 400,
            "error": "Invalid transaction hash provided."
        })
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/mock_api.py
git commit -m "feat: create mock premium API for agent testing"
```

### Task 3: Create the Agent Demo Script

**Files:**
- Create: `python_backend/agent_demo.py`

- [ ] **Step 1: Write the LangChain agent script**

```python
import os
import sys
import asyncio
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.prompts import ChatPromptTemplate
from langchain.tools import tool

from mock_api import fetch_premium_weather
from agent_wallet import AgentWalletClient
from exceptions import PolicyLimitExceededError, AgentNotActiveError

load_dotenv()

# Define tools for the agent
@tool
def get_weather(tx_hash: str = None) -> str:
    """
    Fetches the premium weather data. 
    If you don't have a tx_hash, call it without arguments first.
    If it returns a 402 Payment Required, you must pay the required amount to the payTo address, then call this again with the tx_hash.
    """
    return fetch_premium_weather(tx_hash)

@tool
async def pay_for_service(to: str, amount: str, reason: str) -> str:
    """
    Executes a payment on the blockchain. Use this when an API requires payment.
    Returns the transaction hash upon success.
    """
    private_key = os.getenv("AGENT_PRIVATE_KEY")
    module_address = os.getenv("MODULE_ADDRESS")
    safe_address = os.getenv("SAFE_ADDRESS")
    
    if not private_key or not module_address or not safe_address:
        return "Error: Missing wallet env vars."
        
    client = AgentWalletClient(private_key)
    try:
        tx_hash = await client.pay(module_address, safe_address, to, amount, reason)
        return tx_hash
    except PolicyLimitExceededError:
        return "Error: Payment exceeds your allowed limits. You cannot proceed."
    except AgentNotActiveError as e:
        return f"Error: Authorization failed: {str(e)}"
    except Exception as e:
        return f"Error: Transaction failed: {str(e)}"

async def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY is not set in .env")
        sys.exit(1)
        
    print("🤖 Initializing AI Agent...")
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    
    tools = [get_weather, pay_for_service]
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful autonomous agent. You can fetch weather data and make payments if required. "
                   "If an API requires payment, extract the 'payTo', 'amount', and 'reason', and use the pay_for_service tool to pay for it. "
                   "Once you have the transaction hash, call the API again with the tx_hash to get the data. "
                   "Always explain what you are doing to the user."),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ])
    
    agent = create_tool_calling_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
    
    print("\n🗣️  User: Please get me the premium weather data for today.")
    print("-" * 50)
    
    response = await agent_executor.ainvoke({"input": "Please get me the premium weather data for today."})
    
    print("-" * 50)
    print(f"\n🎉 Final Result:\n{response['output']}")

if __name__ == "__main__":
    asyncio.run(main())
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/agent_demo.py
git commit -m "feat: implement langchain agent demo for autonomous payment"
```