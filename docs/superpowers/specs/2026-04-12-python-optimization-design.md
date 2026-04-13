# Python Backend Optimization Spec

## 1. Overview
The newly migrated Python backend functions correctly, but requires optimization for production readiness. This spec outlines the enhancements to the Python Agent Wallet, CLI, and MCP Server to improve performance, reliability, error handling, and testability.

## 2. Goals
- **Async Implementation**: Migrate `web3.py` interactions from synchronous to asynchronous using `AsyncWeb3` to prevent blocking the MCP event loop.
- **Robust Logging**: Replace basic `print` statements with Python's standard `logging` module, allowing configurable log levels and structured output.
- **Error Handling**: Add custom exceptions and retry mechanisms for transient RPC errors or transaction failures (e.g., nonce mismatch).
- **Unit Testing**: Introduce `pytest` and mock the `AsyncWeb3` provider to verify policy logic without requiring a live network connection.

## 3. Architectural Changes
- `agent_wallet.py`: Will be refactored to use `AsyncWeb3` (`from web3 import AsyncWeb3, AsyncHTTPProvider`).
- `mcp_server.py`: The tool `pay_agent_transaction` will be updated to be an `async def` function.
- `cli.py`: Will use `asyncio.run(main())`.
- **New File**: `tests/test_agent_wallet.py` for `pytest`.

## 4. Detailed Component Updates

### 4.1 Asynchronous `AgentWalletClient`
- `__init__` will accept an async provider.
- `get_policy` becomes `async def get_policy(self, ...):` and awaits contract calls (`await contract.functions.policies(...).call()`).
- `pay` becomes `async def pay(self, ...):` and awaits transaction counts and raw transaction sending.

### 4.2 Logging Configuration
- Add a setup function in `cli.py` and `mcp_server.py` to initialize logging:
  ```python
  import logging
  logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
  logger = logging.getLogger(__name__)
  ```
- Replace `print` inside `AgentWalletClient` with `self.logger.info` or `self.logger.warning`.

### 4.3 Error Handling
- Define custom exceptions: `PolicyLimitExceededError`, `AgentNotActiveError`, `TransactionFailedError`.
- Wrap Web3 RPC calls in a `try...except` block, logging specific `web3.exceptions` (like `TimeExhausted` or `ContractLogicError`).

### 4.4 Unit Tests
- Use `pytest-asyncio`.
- Mock the contract's `policies` view function to return specific limits and test the human-in-the-loop fallback logic without hitting the testnet.

## 5. Success Criteria
- The MCP Server remains responsive under load (because I/O is async).
- CLI and MCP output clean, structured logs instead of standard print outputs.
- `pytest` passes and achieves >80% coverage on `agent_wallet.py` logic.