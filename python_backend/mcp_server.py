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
