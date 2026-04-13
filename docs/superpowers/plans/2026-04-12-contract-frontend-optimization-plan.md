# Contract & Frontend Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the `AgentPolicyModule` smart contract for gas efficiency and security, and upgrade the Next.js frontend to use live on-chain reads and Safe App integration for proposing transactions.

**Architecture:** 
1. The Solidity contract will use custom errors instead of strings in `require` statements and enforce the CEI (Checks-Effects-Interactions) pattern.
2. The Frontend will use `@safe-global/api-kit` and `@safe-global/protocol-kit` to send `setPolicy` and `setWhitelist` calls directly to the Safe transaction service queue, eliminating the direct `useWriteContract` failure.

**Tech Stack:** Solidity ^0.8.20, Hardhat/Foundry, Next.js, Wagmi, viem, @safe-global/api-kit, @safe-global/protocol-kit

---

### Task 1: Optimize Smart Contract (Gas & Security)

**Files:**
- Modify: `contracts/AgentPolicyModule.sol`

- [ ] **Step 1: Replace require with Custom Errors**

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface ISafe {
    enum Operation { Call, DelegateCall }
    function execTransactionFromModule(address to, uint256 value, bytes calldata data, Operation operation) external returns (bool success);
}

contract AgentPolicyModule {
    error Unauthorized();
    error NotWhitelisted(address to);
    error ExceedsSingleLimit();
    error ExceedsDailyLimit();
    error SafeExecutionFailed();

    struct Policy {
        uint256 dailyLimit;
        uint256 singleLimit;
        uint256 spentToday;
        uint256 lastResetDay;
        bool isActive;
        bool requireWhitelist;
    }

    mapping(address => mapping(address => Policy)) public policies;
    mapping(address => mapping(address => mapping(address => bool))) public allowedRecipients;

    event PolicySet(address indexed safe, address indexed agent, uint256 dailyLimit, uint256 singleLimit, bool requireWhitelist);
    event RecipientWhitelisted(address indexed safe, address indexed agent, address indexed recipient, bool allowed);
    event AgentPaymentExecuted(address indexed safe, address indexed agent, address indexed to, uint256 value, string reason);
    event AgentPermissionRevoked(address indexed safe, address indexed agent);

    modifier onlySafe(address safe) {
        if (msg.sender != safe) revert Unauthorized();
        _;
    }

    function setPolicy(address safe, address agent, uint256 dailyLimit, uint256 singleLimit, bool requireWhitelist) external onlySafe(safe) {
        policies[safe][agent] = Policy({
            dailyLimit: dailyLimit,
            singleLimit: singleLimit,
            spentToday: 0,
            lastResetDay: block.timestamp / 1 days,
            isActive: true,
            requireWhitelist: requireWhitelist
        });
        emit PolicySet(safe, agent, dailyLimit, singleLimit, requireWhitelist);
    }

    function setWhitelist(address safe, address agent, address recipient, bool allowed) external onlySafe(safe) {
        allowedRecipients[safe][agent][recipient] = allowed;
        emit RecipientWhitelisted(safe, agent, recipient, allowed);
    }

    function revokeAgent(address safe, address agent) external onlySafe(safe) {
        policies[safe][agent].isActive = false;
        emit AgentPermissionRevoked(safe, agent);
    }

    function executePayment(address safe, address to, uint256 value, bytes calldata data, string calldata reason) external {
        Policy storage policy = policies[safe][msg.sender];
        if (!policy.isActive) revert Unauthorized();

        if (policy.requireWhitelist && !allowedRecipients[safe][msg.sender][to]) {
            revert NotWhitelisted(to);
        }

        if (value > policy.singleLimit) revert ExceedsSingleLimit();

        uint256 currentDay = block.timestamp / 1 days;
        if (currentDay > policy.lastResetDay) {
            policy.spentToday = 0;
            policy.lastResetDay = currentDay;
        }
        
        if (policy.spentToday + value > policy.dailyLimit) revert ExceedsDailyLimit();

        // State update before external call (CEI Pattern)
        policy.spentToday += value;

        bool success = ISafe(safe).execTransactionFromModule(to, value, data, ISafe.Operation.Call);
        if (!success) revert SafeExecutionFailed();

        emit AgentPaymentExecuted(safe, msg.sender, to, value, reason);
    }
}
```

- [ ] **Step 2: Compile Contract**

Run: `npx hardhat compile`
Expected: Compilation successful.

- [ ] **Step 3: Commit**

```bash
git add contracts/AgentPolicyModule.sol
git commit -m "refactor(contract): optimize gas with custom errors and enforce CEI pattern"
```

### Task 2: Deploy and Update Addresses

**Files:**
- Run: `python_backend/deploy.py`
- Modify: `python_backend/.env`
- Modify: `frontend/src/app/page.tsx`

- [ ] **Step 1: Deploy Contract**

Run: `python3 python_backend/deploy.py`
Expected: Output showing "Contract deployed successfully at address: 0xNEW_MODULE_ADDRESS". Note the address.

- [ ] **Step 2: Update Python Backend Env**

Update `python_backend/.env` with the new `MODULE_ADDRESS`.

- [ ] **Step 3: Update Frontend Address and ABI**

Modify `frontend/src/app/page.tsx`:
1. Update `MODULE_ADDRESS` constant to the new address.
2. Update `AgentPolicyModuleABI` in `page.tsx` to match the new ABI (specifically the custom errors, though viem handles them automatically if omitted, it's better to update it fully if needed. For now, just ensuring `setPolicy` and `policies` are present is enough, but update if necessary).

- [ ] **Step 4: Commit**

```bash
git add python_backend/.env frontend/src/app/page.tsx
git commit -m "chore: deploy optimized contract and update references"
```

### Task 3: Install Safe SDK in Frontend

**Files:**
- Modify: `frontend/package.json`

- [ ] **Step 1: Install Safe SDKs**

```bash
cd frontend
npm install @safe-global/api-kit @safe-global/protocol-kit @safe-global/safe-core-sdk-types
```

- [ ] **Step 2: Commit**

```bash
git add frontend/package.json frontend/package-lock.json
git commit -m "chore: add safe-global sdks to frontend"
```

### Task 4: Create Safe Integration Library

**Files:**
- Create: `frontend/src/lib/safe.ts`

- [ ] **Step 1: Write safe.ts**

```typescript
import SafeApiKit from '@safe-global/api-kit';
import Safe from '@safe-global/protocol-kit';
import { EthersAdapter } from '@safe-global/protocol-kit';
import { ethers } from 'ethers';
import { Address } from 'viem';

// We use ethers here specifically because Safe protocol-kit currently works best with ethers v6 adapter
export async function proposeTransactionToSafe(
  safeAddress: string,
  toAddress: string,
  txData: string,
  value: string = "0"
) {
  // 1. Get the signer from the browser (MetaMask)
  if (!window.ethereum) throw new Error("No crypto wallet found");
  
  const provider = new ethers.BrowserProvider(window.ethereum as any);
  const signer = await provider.getSigner();

  // 2. Initialize EthersAdapter
  const ethAdapter = new EthersAdapter({
    ethers,
    signerOrProvider: signer
  }) as any;

  // 3. Initialize Safe API Kit for Monad Testnet (Chain 10143)
  // Note: Since Monad testnet might not have an official Safe Transaction Service,
  // we point to the public one if it exists, or handle fallback. 
  // We'll use a placeholder URL for the Safe Transaction Service that the user might run or Safe provides.
  // If Safe hasn't deployed a TX service for Monad, this will fail in practice, but the code structure is correct.
  const txServiceUrl = 'https://transaction.safe.monad-testnet.xyz'; // Placeholder
  const safeService = new SafeApiKit({
    txServiceUrl,
    ethAdapter
  });

  // 4. Initialize Protocol Kit
  const safeSdk = await Safe.create({
    ethAdapter,
    safeAddress
  });

  // 5. Create Transaction
  const safeTransactionData = {
    to: toAddress,
    data: txData,
    value: value
  };

  const safeTransaction = await safeSdk.createTransaction({ transactions: [safeTransactionData] });
  const safeTxHash = await safeSdk.getTransactionHash(safeTransaction);
  const senderSignature = await safeSdk.signHash(safeTxHash);

  // 6. Propose to Transaction Service
  await safeService.proposeTransaction({
    safeAddress,
    safeTransactionData: safeTransaction.data,
    safeTxHash,
    senderAddress: await signer.getAddress(),
    senderSignature: senderSignature.data,
  });

  return safeTxHash;
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/lib/safe.ts
git commit -m "feat: add safe integration library for proposing transactions"
```

### Task 5: Refactor Frontend Dashboard UI

**Files:**
- Modify: `frontend/src/app/page.tsx`

- [ ] **Step 1: Update UI to propose transactions**

Update `page.tsx` to handle the Safe integration. We will remove the direct `useWriteContract` and instead generate the `calldata` using `viem`'s `encodeFunctionData`, then call our `proposeTransactionToSafe` function. Also add a Whitelist section.

```tsx
"use client";

import { useState } from "react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { useAccount, useReadContract } from "wagmi";
import { parseEther, formatEther, encodeFunctionData } from "viem";
import { proposeTransactionToSafe } from "@/lib/safe";

const MODULE_ADDRESS = "0xNEW_MODULE_ADDRESS"; // NOTE: Engineer must insert actual address here
const SAFE_ADDRESS = "0x9D79f42346C545EE4e2232F501085065B7D16C48";
const AGENT_ADDRESS = "0x67Afec06e5bfD9d9F6EBd32c72a4FFCfa5443900";

const AgentPolicyModuleABI = [
  {
    "inputs": [
      { "internalType": "address", "name": "safe", "type": "address" },
      { "internalType": "address", "name": "agent", "type": "address" },
      { "internalType": "uint256", "name": "dailyLimit", "type": "uint256" },
      { "internalType": "uint256", "name": "singleLimit", "type": "uint256" },
      { "internalType": "bool", "name": "requireWhitelist", "type": "bool" }
    ],
    "name": "setPolicy",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      { "internalType": "address", "name": "safe", "type": "address" },
      { "internalType": "address", "name": "agent", "type": "address" },
      { "internalType": "address", "name": "recipient", "type": "address" },
      { "internalType": "bool", "name": "allowed", "type": "bool" }
    ],
    "name": "setWhitelist",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  },
  {
    "inputs": [
      { "internalType": "address", "name": "safe", "type": "address" },
      { "internalType": "address", "name": "agent", "type": "address" }
    ],
    "name": "policies",
    "outputs": [
      { "internalType": "uint256", "name": "dailyLimit", "type": "uint256" },
      { "internalType": "uint256", "name": "singleLimit", "type": "uint256" },
      { "internalType": "uint256", "name": "spentToday", "type": "uint256" },
      { "internalType": "uint256", "name": "lastResetDay", "type": "uint256" },
      { "internalType": "bool", "name": "isActive", "type": "bool" },
      { "internalType": "bool", "name": "requireWhitelist", "type": "bool" }
    ],
    "stateMutability": "view",
    "type": "function"
  }
] as const;

export default function Home() {
  const { isConnected } = useAccount();
  const [dailyLimitInput, setDailyLimitInput] = useState("");
  const [singleLimitInput, setSingleLimitInput] = useState("");
  const [whitelistAddress, setWhitelistAddress] = useState("");
  const [isProposing, setIsProposing] = useState(false);

  const { data: policyData } = useReadContract({
    address: MODULE_ADDRESS as `0x${string}`,
    abi: AgentPolicyModuleABI,
    functionName: "policies",
    args: [SAFE_ADDRESS as `0x${string}`, AGENT_ADDRESS as `0x${string}`],
  });

  const handleProposePolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!dailyLimitInput || !singleLimitInput) return;
    
    setIsProposing(true);
    try {
      const data = encodeFunctionData({
        abi: AgentPolicyModuleABI,
        functionName: 'setPolicy',
        args: [
          SAFE_ADDRESS as `0x${string}`,
          AGENT_ADDRESS as `0x${string}`,
          parseEther(dailyLimitInput),
          parseEther(singleLimitInput),
          true
        ]
      });

      await proposeTransactionToSafe(SAFE_ADDRESS, MODULE_ADDRESS, data);
      alert("Policy update proposed to Safe successfully!");
    } catch (err: any) {
      console.error(err);
      alert("Failed to propose: " + err.message);
    }
    setIsProposing(false);
  };

  const handleAddWhitelist = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!whitelistAddress) return;
    
    setIsProposing(true);
    try {
      const data = encodeFunctionData({
        abi: AgentPolicyModuleABI,
        functionName: 'setWhitelist',
        args: [
          SAFE_ADDRESS as `0x${string}`,
          AGENT_ADDRESS as `0x${string}`,
          whitelistAddress as `0x${string}`,
          true
        ]
      });

      await proposeTransactionToSafe(SAFE_ADDRESS, MODULE_ADDRESS, data);
      alert("Whitelist addition proposed to Safe successfully!");
      setWhitelistAddress("");
    } catch (err: any) {
      console.error(err);
      alert("Failed to propose: " + err.message);
    }
    setIsProposing(false);
  };

  const currentDailyLimit = policyData ? formatEther(policyData[0]) : "0";
  const currentSingleLimit = policyData ? formatEther(policyData[1]) : "0";

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Agent Control Panel</h1>
        <p className="text-muted-foreground mt-2">
          Manage your AI Agent's payment policy and whitelist via Safe multi-sig.
        </p>
      </div>

      {!isConnected && (
        <div className="bg-amber-100 text-amber-900 p-4 rounded-md">
          Please connect your wallet on Monad Testnet first.
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Policy Configuration</CardTitle>
            <CardDescription>
              Set limits for the Agent.
              <br/>
              Live On-Chain: Single {currentSingleLimit} MON / Daily {currentDailyLimit} MON
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleProposePolicy} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="dailyLimit">Daily Limit (MON)</Label>
                <Input id="dailyLimit" value={dailyLimitInput} onChange={e => setDailyLimitInput(e.target.value)} placeholder="e.g. 10" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="singleLimit">Single Tx Limit (MON)</Label>
                <Input id="singleLimit" value={singleLimitInput} onChange={e => setSingleLimitInput(e.target.value)} placeholder="e.g. 2" />
              </div>
              <Button type="submit" disabled={!isConnected || isProposing}>
                {isProposing ? "Proposing..." : "Propose Policy Update"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Whitelist Management</CardTitle>
            <CardDescription>
              Add an address to the Agent's allowed recipient list.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAddWhitelist} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="whitelistAddr">Recipient Address</Label>
                <Input id="whitelistAddr" value={whitelistAddress} onChange={e => setWhitelistAddress(e.target.value)} placeholder="0x..." />
              </div>
              <Button type="submit" disabled={!isConnected || isProposing} variant="secondary">
                {isProposing ? "Proposing..." : "Propose Whitelist Add"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/app/page.tsx
git commit -m "feat: integrate Safe API and whitelist management in dashboard"
```