import { ethers } from "hardhat";

async function main() {
  console.log("Starting deployment...");

  const AgentPolicyModule = await ethers.getContractFactory("AgentPolicyModule");
  console.log("Deploying AgentPolicyModule...");
  
  const module = await AgentPolicyModule.deploy();
  await module.waitForDeployment();

  const moduleAddress = await module.getAddress();
  console.log(`AgentPolicyModule deployed to: ${moduleAddress}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
