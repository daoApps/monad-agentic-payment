# Smart Contract & Frontend Optimization Spec

## 1. Overview
This specification covers the second phase of optimization for the Monad Agentic Payment project: optimizing the Solidity smart contract for gas and security (A), and upgrading the Next.js frontend to integrate robustly with the Safe API and display real on-chain data (B).

## 2. Goals
### 2.1 Smart Contract (Gas & Security)
- **Gas Optimization**: Replace `require` strings with Custom Errors to save deployment and execution gas.
- **Security**: Ensure state updates happen before external calls (Checks-Effects-Interactions pattern).
- **Whitelist Enhancements**: Refine the `allowedRecipients` logic so that the `requireWhitelist` flag in the policy properly gates whether the whitelist check is bypassed or enforced.

### 2.2 Frontend Dashboard (UI/UX & Safe Integration)
- **Real On-Chain Data**: Update `wagmi` hooks (`useReadContract`) to fetch live `policies` and `allowedRecipients` data.
- **Full Whitelist Management UI**: Add a section to view, add, and remove whitelisted addresses.
- **Safe API Integration**: Instead of direct `useWriteContract` calls (which fail due to `onlySafe` modifier), the "Save Policy" and "Add Whitelist" buttons will generate Safe transactions and propose them directly to the Safe Transaction Service API (or use the Safe Apps SDK). This allows the user to sign the proposal and view it in their Safe queue.

## 3. Component Design

### 3.1 Contract: `AgentPolicyModule.sol`
- Define custom errors: `error Unauthorized()`, `error NotWhitelisted(address to)`, `error ExceedsSingleLimit()`, `error ExceedsDailyLimit()`, `error SafeExecutionFailed()`.
- Update `executePayment`:
  ```solidity
  if (policy.requireWhitelist && !allowedRecipients[safe][msg.sender][to]) {
      revert NotWhitelisted(to);
  }
  ```

### 3.2 Frontend: Safe Integration Service
- Add `@safe-global/api-kit` and `@safe-global/protocol-kit` dependencies.
- Create `src/lib/safe.ts` to encapsulate Safe API calls:
  - `proposeTransaction(safeAddress, to, value, data)`
  - Uses the connected wallet's Ethers.js/Viem signer to authenticate with the Safe Transaction Service for Monad Testnet (if available, otherwise fallback to EIP-712 offline signing or WalletConnect Safe App mode).
  - *Note: Monad Testnet might not have a fully hosted Safe Transaction Service. If the API is unavailable, the fallback is to use the `Safe Apps SDK` so the frontend can be loaded directly inside the Safe Web UI as an iframe, communicating via `window.parent.postMessage`.*

### 3.3 Frontend: UI Components
- **Policy Card**: Displays current `dailyLimit` and `singleLimit` fetched from the contract. Form inputs to update these limits.
- **Whitelist Card**: Displays a list of whitelisted addresses (requires an indexer or events fetching, or just a simple input to check status). Since mapping iteration is not possible on-chain, we will fetch `RecipientWhitelisted` events using viem's `getLogs` to build the list.
- **Action Buttons**: "Propose Policy Update" and "Propose Whitelist Addition".

## 4. Execution Plan
1. **Contract Refactor**: Update Solidity, compile, run tests, and deploy the new module.
2. **Update Addresses**: Update Python backend and Frontend with the new `MODULE_ADDRESS`.
3. **Safe SDK Setup**: Implement Safe transaction proposing logic in the frontend.
4. **UI Overhaul**: Build the new React components for Policy and Whitelist management.
5. **Testing**: Manually propose a transaction from the frontend and approve it in the Safe UI.