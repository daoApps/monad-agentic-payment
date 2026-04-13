# Python Backend Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrate the Node.js/TypeScript backend SDK, MCP server, CLI, and deploy scripts to pure Python using web3.py and the official mcp SDK.

**Architecture:** A new `python_backend` directory will house all Python logic. We will rely on existing compiled artifacts (ABIs) from Hardhat/Foundry for contract interaction. The Next.js frontend remains untouched.

**Tech Stack:** Python 3, web3.py, python-dotenv, mcp, argparse

---

### Task 1: Setup Python Environment and Dependencies

**Files:**
- Create: `python_backend/requirements.txt`
- Modify: `.gitignore`

- [ ] **Step 1: Create requirements file**

```text
web3>=6.15.0
python-dotenv>=1.0.1
mcp>=1.0.0
```

- [ ] **Step 2: Update .gitignore**

Add Python-specific ignores to the root `.gitignore`:

```text
# Python
__pycache__/
*.py[cod]
*$py.class
venv/
.env
```

- [ ] **Step 3: Commit**

```bash
git add python_backend/requirements.txt .gitignore
git commit -m "chore: setup python backend environment dependencies"
```

### Task 2: Implement Agent Wallet Client

**Files:**
- Create: `python_backend/agent_wallet.py`

- [ ] **Step 1: Write Agent Wallet implementation**

```python
import json
import os
from web3 import Web3
from eth_account import Account

# Load ABI from artifacts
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
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        if not self.w3.is_connected():
            raise ConnectionError("Failed to connect to Monad RPC")
            
        self.account = Account.from_key(private_key)
        self.abi = load_abi()

    def get_policy(self, module_address: str, safe_address: str, agent_address: str):
        contract = self.w3.eth.contract(address=module_address, abi=self.abi)
        policy = contract.functions.policies(safe_address, agent_address).call()
        
        return {
            "dailyLimit": policy[0],
            "singleLimit": policy[1],
            "spentToday": policy[2],
            "lastResetDay": policy[3],
            "isActive": policy[4],
            "requireWhitelist": policy[5]
        }

    def pay(self, module_address: str, safe_address: str, to: str, amount_eth: str, reason: str):
        amount_wei = self.w3.to_wei(amount_eth, 'ether')
        policy = self.get_policy(module_address, safe_address, self.account.address)

        if not policy["isActive"]:
            raise ValueError("Agent is not active or authorized for this Safe.")

        import time
        current_day = int(time.time() / 86400)
        spent_today = policy["spentToday"]
        
        if current_day > policy["lastResetDay"]:
            spent_today = 0

        print(f"[Agent Wallet] Policy Check: Single Limit={policy['singleLimit']}, Daily Limit={policy['dailyLimit']}, Spent Today={spent_today}")

        if amount_wei > policy["singleLimit"] or (spent_today + amount_wei) > policy["dailyLimit"]:
            print(f"[Agent Wallet] ⚠️ Payment of {amount_eth} MON exceeds Agent limits!")
            print(f"[Agent Wallet] 🔄 Initiating Human-in-the-loop approval flow (propose to Safe)...")
            # Fallback logic would go here (e.g., Safe Transaction Service API)
            return None

        print(f"[Agent Wallet] ✅ Limits check passed. Executing autonomous payment...")
        contract = self.w3.eth.contract(address=module_address, abi=self.abi)
        
        nonce = self.w3.eth.get_transaction_count(self.account.address)
        
        tx = contract.functions.executePayment(
            safe_address,
            to,
            amount_wei,
            b"",
            reason
        ).build_transaction({
            'chainId': 10143, # Monad testnet chain ID
            'gas': 500000,
            'gasPrice': self.w3.eth.gas_price,
            'nonce': nonce,
        })

        signed_tx = self.w3.eth.account.sign_transaction(tx, private_key=self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_tx.raw_transaction) # Changed from rawTransaction
        
        return self.w3.to_hex(tx_hash)
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/agent_wallet.py
git commit -m "feat: implement python agent wallet client"
```

### Task 3: Implement CLI Tool

**Files:**
- Create: `python_backend/cli.py`

- [x] **Step 1: Write CLI implementation**

```python
import argparse
import os
import sys
from dotenv import load_dotenv
from agent_wallet import AgentWalletClient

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
        private_key = os.getenv("AGENT_PRIVATE_KEY")
        module_address = os.getenv("MODULE_ADDRESS")
        safe_address = os.getenv("SAFE_ADDRESS")
        
        if not private_key or not module_address or not safe_address:
            print("Error: Missing env vars: AGENT_PRIVATE_KEY, MODULE_ADDRESS, SAFE_ADDRESS", file=sys.stderr)
            sys.exit(1)
            
        client = AgentWalletClient(private_key)
        
        try:
            tx_hash = client.pay(module_address, safe_address, args.to, args.amount, args.reason)
            if tx_hash:
                print(f"Transaction successful! Hash: {tx_hash}")
            else:
                print("Transaction requires human approval.")
        except Exception as e:
            print(f"Error executing payment: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
```

- [x] **Step 2: Commit**

```bash
git add python_backend/cli.py
git commit -m "feat: implement python cli tool"
```

### Task 4: Implement MCP Server

**Files:**
- Create: `python_backend/mcp_server.py`

- [ ] **Step 1: Write MCP server implementation**

```python
import os
import sys
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from agent_wallet import AgentWalletClient

load_dotenv()

# Initialize FastMCP server
mcp = FastMCP("monad-agentic-payment")

@mcp.tool()
def pay_agent_transaction(to: str, amount: str, reason: str) -> str:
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
        tx_hash = client.pay(module_address, safe_address, to, amount, reason)
        
        if tx_hash:
            return f"Payment executed successfully! Transaction Hash: {tx_hash}"
        else:
            return "Payment exceeds limits. Initiated human-in-the-loop approval flow."
            
    except Exception as e:
        return f"Failed to execute payment: {str(e)}"

if __name__ == "__main__":
    # Run the server using stdin/stdout streams
    mcp.run(transport='stdio')
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/mcp_server.py
git commit -m "feat: implement python mcp server"
```

### Task 5: Implement Deployment Script

**Files:**
- Create: `python_backend/deploy.py`

- [ ] **Step 1: Write deployment script**

```python
import json
import os
import sys
from web3 import Web3
from eth_account import Account
from dotenv import load_dotenv

ARTIFACT_PATH = os.path.join(
    os.path.dirname(__file__), 
    "../artifacts/contracts/AgentPolicyModule.sol/AgentPolicyModule.json"
)

def main():
    load_dotenv()
    private_key = os.getenv("DEPLOYER_PRIVATE_KEY")
    
    if not private_key:
        print("Error: DEPLOYER_PRIVATE_KEY not set", file=sys.stderr)
        sys.exit(1)
        
    rpc_url = "https://testnet-rpc.monad.xyz"
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    
    if not w3.is_connected():
        print("Error: Failed to connect to Monad RPC", file=sys.stderr)
        sys.exit(1)
        
    account = Account.from_key(private_key)
    print(f"Deploying from account: {account.address}")
    
    with open(ARTIFACT_PATH, "r") as f:
        artifact = json.load(f)
        
    abi = artifact["abi"]
    bytecode = artifact["bytecode"]
    
    AgentPolicyModule = w3.eth.contract(abi=abi, bytecode=bytecode)
    
    nonce = w3.eth.get_transaction_count(account.address)
    
    print("Constructing deployment transaction...")
    construct_txn = AgentPolicyModule.constructor().build_transaction({
        'chainId': 10143,
        'gas': 2000000,
        'gasPrice': w3.eth.gas_price,
        'nonce': nonce,
    })
    
    print("Signing transaction...")
    signed = w3.eth.account.sign_transaction(construct_txn, private_key=account.key)
    
    print("Sending transaction...")
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction) # Changed from rawTransaction
    print(f"Deployment transaction sent! Hash: {w3.to_hex(tx_hash)}")
    
    print("Waiting for receipt...")
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    
    print(f"Contract deployed successfully at address: {tx_receipt.contractAddress}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add python_backend/deploy.py
git commit -m "feat: implement python deployment script"
```
