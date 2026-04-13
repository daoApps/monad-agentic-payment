"use client";

import { useState } from "react";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { useAccount, useReadContract } from "wagmi";
import { parseEther, formatEther, encodeFunctionData } from "viem";
import { proposeTransactionToSafe } from "@/lib/safe";

const MODULE_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3";
const SAFE_ADDRESS = "0x9D79f42346C545EE4e2232F501085065B7D16C48";
const AGENT_ADDRESS = "0x67Afec06e5bfD9d9F6EBd32c72a4FFCfa5443900";

const AgentPolicyModuleABI = [
  { "inputs": [], "name": "ExceedsDailyLimit", "type": "error" },
  { "inputs": [], "name": "ExceedsSingleLimit", "type": "error" },
  { "inputs": [ { "internalType": "address", "name": "to", "type": "address" } ], "name": "NotWhitelisted", "type": "error" },
  { "inputs": [], "name": "SafeExecutionFailed", "type": "error" },
  { "inputs": [], "name": "Unauthorized", "type": "error" },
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
        <h1 className="text-3xl font-bold tracking-tight">Agent 控制面板</h1>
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
                <Input id="dailyLimit" type="number" value={dailyLimitInput} onChange={e => setDailyLimitInput(e.target.value)} placeholder="e.g. 10" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="singleLimit">Single Tx Limit (MON)</Label>
                <Input id="singleLimit" type="number" value={singleLimitInput} onChange={e => setSingleLimitInput(e.target.value)} placeholder="e.g. 2" />
              </div>
              <Button type="submit" className="w-full" disabled={!isConnected || isProposing}>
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
              <Button type="submit" className="w-full" disabled={!isConnected || isProposing} variant="secondary">
                {isProposing ? "Proposing..." : "Propose Whitelist Add"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
