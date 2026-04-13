import { AgentWalletClient } from './agentWallet';
import * as dotenv from 'dotenv';
dotenv.config();

async function main() {
  const [, , command, to, amount, reason] = process.argv;
  
  if (command !== 'pay') {
    console.log('Usage: npx ts-node src/cli.ts pay <to_address> <amount_in_mon> <reason>');
    process.exit(1);
  }

  const privateKey = process.env.AGENT_PRIVATE_KEY as `0x${string}`;
  const moduleAddress = process.env.MODULE_ADDRESS as `0x${string}`;
  const safeAddress = process.env.SAFE_ADDRESS as `0x${string}`;

  if (!privateKey || !moduleAddress || !safeAddress) {
    console.error('Missing env vars: AGENT_PRIVATE_KEY, MODULE_ADDRESS, SAFE_ADDRESS');
    process.exit(1);
  }

  const client = new AgentWalletClient(privateKey);
  await client.pay(moduleAddress, safeAddress, to as `0x${string}`, amount, reason);
}

main().catch(console.error);
