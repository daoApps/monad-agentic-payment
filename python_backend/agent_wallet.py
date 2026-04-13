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
