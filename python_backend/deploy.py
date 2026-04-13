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
        
    rpc_url = os.getenv("RPC_URL", "https://testnet-rpc.monad.xyz")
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
        'chainId': int(os.getenv("CHAIN_ID", 10143)),
        'gas': 2000000,
        'gasPrice': w3.eth.gas_price,
        'nonce': nonce,
    })
    
    print("Signing transaction...")
    signed = w3.eth.account.sign_transaction(construct_txn, private_key=account.key)
    
    print("Sending transaction...")
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    print(f"Deployment transaction sent! Hash: {w3.to_hex(tx_hash)}")
    
    print("Waiting for receipt...")
    tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    
    print(f"Contract deployed successfully at address: {tx_receipt.contractAddress}")

if __name__ == "__main__":
    main()
