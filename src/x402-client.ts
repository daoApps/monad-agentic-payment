import { AgentWalletClient } from "./agentWallet";

export async function fetchWithAgentPayment(
  url: string,
  options: RequestInit,
  agentWallet: AgentWalletClient,
  moduleAddress: `0x${string}`,
  safeAddress: `0x${string}`
): Promise<Response> {
  // First, make the request
  const response = await fetch(url, options);

  // If 402 Payment Required, parse x402 requirements and pay
  if (response.status === 402) {
    const paymentHeader = response.headers.get("payment-required");
    if (!paymentHeader) {
      throw new Error("402 response missing payment-required header");
    }

    let requirements;
    try {
      requirements = JSON.parse(atob(paymentHeader));
    } catch (e) {
      throw new Error("Failed to parse payment-required header");
    }

    const { payTo, amount, asset, network } = requirements;
    
    console.log(`[x402] Intercepted 402 Payment Required. Requirement: ${amount} to ${payTo} on ${network}`);
    console.log(`[x402] Requesting Agent Wallet to pay...`);

    try {
      // In a full implementation, we would verify asset (e.g. USDC address) and network.
      // Here we assume it's for Monad testnet native token for demonstration.
      const txHash = await agentWallet.pay(
        moduleAddress,
        safeAddress,
        payTo,
        amount, // This should be formatted properly based on the scheme
        `x402 payment for resource: ${url}`
      );

      console.log(`[x402] Payment successful. Retrying request with proof...`);

      // Add the payment proof to headers (MPP push mode: just provide tx hash)
      const newHeaders = new Headers(options.headers);
      newHeaders.set("payment-signature", btoa(JSON.stringify({ txHash })));

      const retryOptions = { ...options, headers: newHeaders };
      return fetch(url, retryOptions);

    } catch (e: any) {
      console.error(`[x402] Agent payment failed or requires human approval: ${e.message}`);
      throw e;
    }
  }

  return response;
}
