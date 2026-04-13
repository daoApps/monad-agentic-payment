# Python Backend Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the Python backend to use AsyncWeb3, add structured logging, implement robust error handling, and add unit tests with mocked contracts.

**Architecture:** We will replace the synchronous `Web3` client in `agent_wallet.py` with `AsyncWeb3`. `cli.py` and `mcp_server.py` will be updated to handle `async` calls. We will introduce custom exceptions in `exceptions.py`. Finally, we will write `pytest` tests using `unittest.mock` to verify the logic without network dependency.

**Tech Stack:** Python 3, web3.py (AsyncWeb3), pytest, pytest-asyncio, logging

---

### Task 1: Setup Testing Environment and Exceptions

**Files:**
- Modify: `python_backend/requirements.txt`
- Create: `python_backend/exceptions.py`

- [ ] **Step 1: Add pytest dependencies**

```text
web3>=6.15.0
python-dotenv>=1.0.1
mcp>=1.0.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
```

- [ ] **Step 2: Create exceptions.py**

```python
class AgentWalletError(Exception):
    """Base exception for Agent Wallet."""
    pass

class PolicyLimitExceededError(AgentWalletError):
    """Raised when a payment exceeds single or daily limits."""
    pass

class AgentNotActiveError(AgentWalletError):
    """Raised when the agent is not active or authorized for the Safe."""
    pass

class TransactionFailedError(AgentWalletError):
    """Raised when the transaction fails to broadcast or revert on chain."""
    pass
```

- [ ] **Step 3: Commit**

```bash
git add python_backend/requirements.txt python_backend/exceptions.py
git commit -m "chore: add pytest dependencies and custom exceptions"
```

### Task 2: Refactor AgentWalletClient to AsyncWeb3 and Logging

**Files:**
- Modify: `python_backend/agent_wallet.py`

- [ ] **Step 1: Update AgentWalletClient**

Replace the contents of `python_backend/agent_wallet.py` with the following async implementation:

```python
import json
import os
import time
import logging
from web3 import AsyncWeb3, AsyncHTTPProvider
from eth_account import Account
from exceptions import PolicyLimitExceededError, AgentNotActiveError

ARTIFACT_PATH = os.path.join(
    os.path.dirname(__file__), 
    "../artifacts/contracts/AgentPolicyModule.sol/AgentPolicyModule.json"
)

def load_abi():
    with open(ARTIFACT_PATH, "r") as f:
        data = json.load(f)
        return data["abi"]

class AgentWalletClient:
    def __init__(self, private_key: str, rpc_url: str = "https://testnet-rpc.monad.xyz"):
        self.logger = logging.getLogger(__name__)
        self.w3 = AsyncWeb3(AsyncHTTPProvider(rpc_url))
        self.account = Account.from_key(private_key)
        self.abi = load_abi()

    async def check_connection(self):
        is_connected = await self.w3.is_connected()
        if not is_connected:
            raise ConnectionError("Failed to connect to Monad RPC")

    async def get_policy(self, module_address: str, safe_address: str, agent_address: str):
        contract = self.w3.eth.contract(address=module_address, abi=self.abi)
        policy = await contract.functions.policies(safe_address, agent_address).call()
        
        return {
            "dailyLimit": policy[0],
            "singleLimit": policy[1],
            "spentToday": policy[2],
            "lastResetDay": policy[3],
            "isActive": policy[4],
            "requireWhitelist": policy[5]
        }

    async def pay(self, module_address: str, safe_address: str, to: str, amount_eth: str, reason: str):
        await self.check_connection()
        amount_wei = self.w3.to_wei(amount_eth, 'ether')
        
        self.logger.info(f"Fetching policy for Agent {self.account.address} on Safe {safe_address}")
        policy = await self.get_policy(module_address, safe_address, self.account.address)

        if not policy["isActive"]:
            self.logger.error("Agent is not active.")
            raise AgentNotActiveError("Agent is not active or authorized for this Safe.")

        current_day = int(time.time() / 86400)
        spent_today = policy["spentToday"]
        
        if current_day > policy["lastResetDay"]:
            spent_today = 0

        self.logger.info(f"Policy Check: Single Limit={policy['singleLimit']}, Daily Limit={policy['dailyLimit']}, Spent Today={spent_today}")

        if amount_wei > policy["singleLimit"] or (spent_today + amount_wei) > policy["dailyLimit"]:
            self.logger.warning(f"Payment of {amount_eth} MON exceeds Agent limits! Initiating Human-in-the-loop approval.")
            raise PolicyLimitExceededError("Payment exceeds single or daily limits.")

        self.logger.info("Limits check passed. Executing autonomous payment...")
        contract = self.w3.eth.contract(address=module_address, abi=self.abi)
        
        nonce = await self.w3.eth.get_transaction_count(self.account.address)
        gas_price = await self.w3.eth.gas_price
        
        tx = await contract.functions.executePayment(
            safe_address,
            to,
            amount_wei,
            b"",
            reason
        ).build_transaction({
            'chainId': 10143,
            'gas': 500000,
            'gasPrice': gas_price,
            'nonce': nonce,
        })

        signed_tx = self.w3.eth.account.sign_transaction(tx, private_key=self.account.key)
        tx_hash = await self.w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        
        return self.w3.to_hex(tx_hash)
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/agent_wallet.py
git commit -m "refactor: convert AgentWalletClient to AsyncWeb3 and add logging"
```

### Task 3: Update CLI to Support Async

**Files:**
- Modify: `python_backend/cli.py`

- [ ] **Step 1: Update cli.py**

Replace `python_backend/cli.py` contents with:

```python
import argparse
import os
import sys
import asyncio
import logging
from dotenv import load_dotenv
from agent_wallet import AgentWalletClient
from exceptions import PolicyLimitExceededError, AgentNotActiveError

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def run_pay(to: str, amount: str, reason: str):
    private_key = os.getenv("AGENT_PRIVATE_KEY")
    module_address = os.getenv("MODULE_ADDRESS")
    safe_address = os.getenv("SAFE_ADDRESS")
    
    if not private_key or not module_address or not safe_address:
        logger.error("Missing env vars: AGENT_PRIVATE_KEY, MODULE_ADDRESS, SAFE_ADDRESS")
        sys.exit(1)
        
    client = AgentWalletClient(private_key)
    
    try:
        tx_hash = await client.pay(module_address, safe_address, to, amount, reason)
        logger.info(f"Transaction successful! Hash: {tx_hash}")
    except PolicyLimitExceededError as e:
        logger.warning(f"Transaction requires human approval: {e}")
    except AgentNotActiveError as e:
        logger.error(f"Authorization error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error executing payment: {e}")
        sys.exit(1)

def main():
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="Monad Agentic Payment CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    pay_parser = subparsers.add_parser("pay", help="Execute a payment")
    pay_parser.add_argument("to", type=str, help="Recipient address")
    pay_parser.add_argument("amount", type=str, help="Amount in MON")
    pay_parser.add_argument("reason", type=str, help="Reason for payment")
    
    args = parser.parse_args()
    
    if args.command == "pay":
        asyncio.run(run_pay(args.to, args.amount, args.reason))

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/cli.py
git commit -m "refactor: update CLI to support async wallet client"
```

### Task 4: Update MCP Server to Support Async

**Files:**
- Modify: `python_backend/mcp_server.py`

- [ ] **Step 1: Update mcp_server.py**

Replace `python_backend/mcp_server.py` contents with:

```python
import os
import logging
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from agent_wallet import AgentWalletClient
from exceptions import PolicyLimitExceededError, AgentNotActiveError

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

mcp = FastMCP("monad-agentic-payment")

@mcp.tool()
async def pay_agent_transaction(to: str, amount: str, reason: str) -> str:
    """
    Executes a payment on Monad via Agent Wallet. Evaluates policy, limits, and human-in-the-loop fallback automatically.
    
    Args:
        to: The recipient's Monad address (0x...)
        amount: The amount in MON to send (e.g. '0.01')
        reason: The reason or context for this payment (for audit logging)
    """
    private_key = os.getenv("AGENT_PRIVATE_KEY")
    module_address = os.getenv("MODULE_ADDRESS")
    safe_address = os.getenv("SAFE_ADDRESS")
    
    if not private_key or not module_address or not safe_address:
        return "Error: Missing env vars: AGENT_PRIVATE_KEY, MODULE_ADDRESS, SAFE_ADDRESS"
        
    try:
        client = AgentWalletClient(private_key)
        tx_hash = await client.pay(module_address, safe_address, to, amount, reason)
        return f"Payment executed successfully! Transaction Hash: {tx_hash}"
    except PolicyLimitExceededError:
        return "Payment exceeds limits. Initiated human-in-the-loop approval flow."
    except AgentNotActiveError as e:
        return f"Authorization error: {str(e)}"
    except Exception as e:
        logger.error(f"Failed to execute payment: {str(e)}")
        return f"Failed to execute payment: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport='stdio')
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/mcp_server.py
git commit -m "refactor: update MCP server to support async wallet client"
```

### Task 5: Write Unit Tests for Agent Wallet

**Files:**
- Create: `python_backend/tests/test_agent_wallet.py`
- Create: `python_backend/tests/__init__.py`

- [ ] **Step 1: Create test directory**

```bash
mkdir -p python_backend/tests
touch python_backend/tests/__init__.py
```

- [ ] **Step 2: Write tests**

```python
import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch
from agent_wallet import AgentWalletClient
from exceptions import PolicyLimitExceededError, AgentNotActiveError

# Mock Private Key for testing
TEST_PRIVATE_KEY = "0x0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

@pytest.fixture
def mock_client():
    with patch("agent_wallet.AsyncWeb3") as mock_w3_class:
        mock_w3 = AsyncMock()
        mock_w3_class.return_value = mock_w3
        mock_w3.is_connected.return_value = True
        mock_w3.to_wei.return_value = 10000000000000000  # 0.01 ETH in Wei
        
        # Mock load_abi inside the constructor context
        with patch("agent_wallet.load_abi", return_value=[]):
            client = AgentWalletClient(TEST_PRIVATE_KEY)
            client.w3 = mock_w3
            yield client

@pytest.mark.asyncio
async def test_pay_success(mock_client):
    # Mock get_policy to return an active policy within limits
    mock_client.get_policy = AsyncMock(return_value={
        "dailyLimit": 20000000000000000, # 0.02
        "singleLimit": 20000000000000000,
        "spentToday": 0,
        "lastResetDay": int(time.time() / 86400),
        "isActive": True,
        "requireWhitelist": False
    })
    
    mock_client.w3.eth.get_transaction_count = AsyncMock(return_value=1)
    
    # Mock the gas_price property correctly
    type(mock_client.w3.eth).gas_price = pytest.PropertyMock(return_value=1000000000)
    
    # Mock contract transaction building
    mock_contract = MagicMock()
    mock_func = MagicMock()
    mock_func.build_transaction = AsyncMock(return_value={"mock": "tx"})
    mock_contract.functions.executePayment.return_value = mock_func
    mock_client.w3.eth.contract.return_value = mock_contract
    
    # Mock signing and sending
    mock_client.w3.eth.account.sign_transaction.return_value = MagicMock(raw_transaction=b"signed")
    mock_client.w3.eth.send_raw_transaction = AsyncMock(return_value=b"hash")
    mock_client.w3.to_hex.return_value = "0xhash"
    
    result = await mock_client.pay("0xModule", "0xSafe", "0xTo", "0.01", "Test")
    assert result == "0xhash"

@pytest.mark.asyncio
async def test_pay_exceeds_limit(mock_client):
    # Mock get_policy to return an active policy but EXCEEDS limit
    mock_client.get_policy = AsyncMock(return_value={
        "dailyLimit": 5000000000000000, # 0.005 (less than the 0.01 we are sending)
        "singleLimit": 20000000000000000,
        "spentToday": 0,
        "lastResetDay": int(time.time() / 86400),
        "isActive": True,
        "requireWhitelist": False
    })
    
    with pytest.raises(PolicyLimitExceededError):
        await mock_client.pay("0xModule", "0xSafe", "0xTo", "0.01", "Test")

@pytest.mark.asyncio
async def test_pay_inactive_agent(mock_client):
    mock_client.get_policy = AsyncMock(return_value={
        "isActive": False,
    })
    
    with pytest.raises(AgentNotActiveError):
        await mock_client.pay("0xModule", "0xSafe", "0xTo", "0.01", "Test")
```

- [ ] **Step 3: Run Tests**

Run: `PYTHONPATH=python_backend pytest python_backend/tests/ -v`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add python_backend/tests/
git commit -m "test: add unit tests for agent wallet"
```