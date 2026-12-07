// Read a deal back from the deployed A2ACourtEscrow contract (Studio Next).
// Usage: node verify.mjs [contractAddress] [dealId]
// Defaults to the live deployment + deal-a2a-001.
import { createClient } from 'genlayer-js';
import { studioDevnet } from 'genlayer-js/chains';
import { http } from 'viem';
import fs from 'fs';

const chain = { ...studioDevnet, id: 61997, rpcUrls: { default: { http: ['https://studio-next.genlayer.com/api'] } } };
const client = createClient({ chain, transport: http(chain.rpcUrls.default.http[0]) });

let addr = process.argv[2];
let dealId = process.argv[3] || 'deal-a2a-001';
if (!addr) {
  try {
    const proof = JSON.parse(fs.readFileSync(new URL('../ONCHAIN_PROOF.json', import.meta.url), 'utf8'));
    addr = proof.contract;
  } catch {
    console.error('usage: node verify.mjs <contractAddress> [dealId]');
    process.exit(1);
  }
}
const s = await client.readContract({ address: addr, functionName: 'get_status', args: [dealId] });
console.log(`get_status(${dealId}) =>`, JSON.stringify(s));
const d = await client.readContract({ address: addr, functionName: 'get_deal', args: [dealId] });
console.log(`get_deal(${dealId}) =>`, JSON.stringify(d));
