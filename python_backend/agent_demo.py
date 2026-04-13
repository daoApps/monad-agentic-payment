import os
import sys
import asyncio
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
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
    
    system_message = (
        "You are a helpful autonomous agent. You can fetch weather data and make payments if required. "
        "If an API requires payment, extract the 'payTo', 'amount', and 'reason', and use the pay_for_service tool to pay for it. "
        "Once you have the transaction hash, call the API again with the tx_hash to get the data. "
        "Always explain what you are doing to the user."
    )
    
    agent = create_react_agent(llm, tools, state_modifier=system_message)
    
    print("\\n🗣️  User: Please get me the premium weather data for today.")
    print("-" * 50)
    
    # We invoke the agent with the user's input
    messages = {"messages": [("user", "Please get me the premium weather data for today.")]}
    response = await agent.ainvoke(messages)
    
    print("-" * 50)
    print(f"\\n🎉 Final Result:\\n{response['messages'][-1].content}")

if __name__ == "__main__":
    asyncio.run(main())