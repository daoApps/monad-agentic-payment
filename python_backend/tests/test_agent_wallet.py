import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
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
        mock_w3.to_wei = MagicMock(return_value=10000000000000000)  # 0.01 ETH in Wei
        mock_w3.to_hex = MagicMock(return_value="0xhash")
        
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
    async def mock_gas_price():
        return 1000000000
    type(mock_client.w3.eth).gas_price = PropertyMock(return_value=mock_gas_price())
    
    # Mock contract transaction building
    mock_contract = MagicMock()
    mock_func = MagicMock()
    mock_func.build_transaction = AsyncMock(return_value={"mock": "tx"})
    mock_contract.functions.executePayment.return_value = mock_func
    mock_client.w3.eth.contract = MagicMock(return_value=mock_contract)
    
    # Mock signing and sending
    mock_client.w3.eth.account.sign_transaction = MagicMock(return_value=MagicMock(raw_transaction=b"signed"))
    mock_client.w3.eth.send_raw_transaction = AsyncMock(return_value=b"hash")
    mock_client.w3.to_hex = MagicMock(return_value="0xhash")
    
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
