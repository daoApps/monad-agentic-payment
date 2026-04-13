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
