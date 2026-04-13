import { createWalletClient, createPublicClient, http, parseEther, encodeFunctionData, Address, parseAbiItem } from 'viem';
import { privateKeyToAccount } from 'viem/accounts';
import { monadTestnet } from 'viem/chains';
import * as dotenv from 'dotenv';
dotenv.config();

// ABI for the AgentPolicyModule
export const AgentPolicyModuleABI = [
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
      { "internalType": "bool", "name": "isActive", "type": "bool" }
    ],
    "stateMutability": "view",
    "type": "function"
  },
  {
    "inputs": [
      { "internalType": "address", "name": "safe", "type": "address" },
      { "internalType": "address", "name": "to", "type": "address" },
      { "internalType": "uint256", "name": "value", "type": "uint256" },
      { "internalType": "bytes", "name": "data", "type": "bytes" },
      { "internalType": "string", "name": "reason", "type": "string" }
    ],
    "name": "executePayment",
    "outputs": [],
    "stateMutability": "nonpayable",
    "type": "function"
  }
] as const;

export class AgentWalletClient {
  private publicClient;
  private walletClient;
  private account;

  constructor(privateKey: `0x${string}`, rpcUrl: string = 'https://testnet-rpc.monad.xyz') {
    this.account = privateKeyToAccount(privateKey);
    this.publicClient = createPublicClient({
      chain: monadTestnet,
      transport: http(rpcUrl)
    });
    this.walletClient = createWalletClient({
      account: this.account,
      chain: monadTestnet,
      transport: http(rpcUrl)
    });
  }

  async getPolicy(moduleAddress: Address, safeAddress: Address, agentAddress: Address) {
    const policy = await this.publicClient.readContract({
      address: moduleAddress,
      abi: AgentPolicyModuleABI,
      functionName: 'policies',
      args: [safeAddress, agentAddress]
    });
    return {
      dailyLimit: policy[0],
      singleLimit: policy[1],
      spentToday: policy[2],
      lastResetDay: policy[3],
      isActive: policy[4]
    };
  }

  async pay(moduleAddress: Address, safeAddress: Address, to: Address, amountEth: string, reason: string) {
    const amountWei = parseEther(amountEth);
    const policy = await this.getPolicy(moduleAddress, safeAddress, this.account.address);

    if (!policy.isActive) {
      throw new Error("Agent is not active or authorized for this Safe.");
    }

    const currentDay = Math.floor(Date.now() / 1000 / 86400);
    let spentToday = policy.spentToday;
    if (currentDay > Number(policy.lastResetDay)) {
      spentToday = 0n;
    }

    console.log(`[Agent Wallet] Policy Check: Single Limit=${policy.singleLimit}, Daily Limit=${policy.dailyLimit}, Spent Today=${spentToday}`);

    // Check if we need Human-in-the-loop approval
    if (amountWei > policy.singleLimit || (spentToday + amountWei) > policy.dailyLimit) {
      console.warn(`[Agent Wallet] ⚠️ Payment of ${amountEth} MON exceeds Agent limits!`);
      console.warn(`[Agent Wallet] 🔄 Initiating Human-in-the-loop approval flow (propose to Safe)...`);
      return this.proposeToSafe(safeAddress, to, amountWei, reason);
    }

    console.log(`[Agent Wallet] ✅ Limits check passed. Executing autonomous payment...`);
    const { request } = await this.publicClient.simulateContract({
      account: this.account,
      address: moduleAddress,
      abi: AgentPolicyModuleABI,
      functionName: 'executePayment',
      args: [safeAddress, to, amountWei, '0x', reason]
    });

    const hash = await this.walletClient.writeContract(request);
    console.log(`[Agent Wallet] 💸 Payment executed autonomously! Tx Hash: ${hash}`);
    return hash;
  }

  private async proposeToSafe(safeAddress: Address, to: Address, value: bigint, reason: string) {
    // In a real implementation, this would use Safe's Transaction Service API
    // Similar to the propose.mjs script in MonSkill.
    console.log(`[Safe Proposal] Reason: ${reason}`);
    console.log(`[Safe Proposal] Target: ${to}`);
    console.log(`[Safe Proposal] Value: ${value.toString()} wei`);
    console.log(`Please run the propose.mjs script with TX_TO=${to} and TX_VALUE=${value.toString()} to ask the user for approval.`);
    return null;
  }
}
