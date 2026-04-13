import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import { AgentWalletClient } from "./agentWallet.js";
import * as dotenv from "dotenv";

dotenv.config();

const server = new Server(
  {
    name: "monad-agentic-payment",
    version: "1.0.0",
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Define tools
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "pay_agent_transaction",
        description: "Executes a payment on Monad via Agent Wallet. Evaluates policy, limits, and human-in-the-loop fallback automatically.",
        inputSchema: {
          type: "object",
          properties: {
            to: {
              type: "string",
              description: "The recipient's Monad address (0x...)",
            },
            amount: {
              type: "string",
              description: "The amount in MON to send (e.g. '0.01')",
            },
            reason: {
              type: "string",
              description: "The reason or context for this payment (for audit logging)",
            },
          },
          required: ["to", "amount", "reason"],
        },
      },
    ],
  };
});

// Handle tools
server.setRequestHandler(CallToolRequestSchema, async (request) => {
  if (request.params.name === "pay_agent_transaction") {
    const args = request.params.arguments as any;
    const to = args.to as string;
    const amount = args.amount as string;
    const reason = args.reason as string;

    const privateKey = process.env.AGENT_PRIVATE_KEY as `0x${string}`;
    const moduleAddress = process.env.MODULE_ADDRESS as `0x${string}`;
    const safeAddress = process.env.SAFE_ADDRESS as `0x${string}`;

    if (!privateKey || !moduleAddress || !safeAddress) {
      throw new Error("Missing env vars: AGENT_PRIVATE_KEY, MODULE_ADDRESS, SAFE_ADDRESS");
    }

    const client = new AgentWalletClient(privateKey);
    try {
      const txHash = await client.pay(moduleAddress, safeAddress, to as `0x${string}`, amount, reason);
      
      if (txHash) {
         return {
          content: [
            {
              type: "text",
              text: `Payment executed successfully! Transaction Hash: ${txHash}`,
            },
          ],
        };
      } else {
        return {
          content: [
            {
              type: "text",
              text: `Payment exceeds agent policy limits. A proposal has been submitted to the Safe Multisig for human approval. Reason: ${reason}, Target: ${to}, Amount: ${amount} MON.`,
            },
          ],
        };
      }
    } catch (error: any) {
      return {
        isError: true,
        content: [
          {
            type: "text",
            text: `Payment failed: ${error.message}`,
          },
        ],
      };
    }
  }
  throw new Error(`Tool not found: ${request.params.name}`);
});

// Run server
async function run() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Monad Agentic Payment MCP server running on stdio");
}

run().catch((error) => {
  console.error("MCP Server error:", error);
  process.exit(1);
});
