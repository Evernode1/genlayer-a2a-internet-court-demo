// Build an addTransaction for DEPLOYING A2ACourtEscrow on Studio Next.
// Usage: node build_deploy.mjs [senderAddress]
//   senderAddress defaults to the DEMO_BUYER env var or the placeholder below.
// Prints the TX JSON in the ---TX--- block; pipe it to sign_broadcast.py.
//   node build_deploy.mjs 0xYourAddress > /tmp/deploy_tx.json
import { createClient, abi } from 'genlayer-js';
import { studioDevnet } from 'genlayer-js/chains';
import { http, encodeFunctionData, zeroAddress } from 'viem';
import fs from 'fs';

const SENDER = process.argv[2] || process.env.DEMO_BUYER || '0x0000000000000000000000000000000000000000';
// Studio Next = studioDevnet chain definition with the Studio Next RPC.
const chain = { ...studioDevnet, id: 61997, rpcUrls: { default: { http: ['https://studio-next.genlayer.com/api'] } } };
const CONSENSUS = chain.consensusMainContract.address;
const CODE = fs.readFileSync(new URL('../contracts/A2ACourtEscrow.py', import.meta.url), 'utf8');

const client = createClient({ chain, transport: http(chain.rpcUrls.default.http[0]) });

async function main() {
  const fees = await client.estimateTransactionFees({});
  console.log('feeValue (wei):', fees.feeValue.toString());
  console.log('feeValue (GEN):', (Number(fees.feeValue) / 1e18).toFixed(6));
  // Deploy: __init__(name: str) — one constructor arg.
  const calldataObj = abi.calldata.makeCalldataObject(undefined, ['A2A Internet Court Escrow'], undefined);
  const constructorCalldata = abi.calldata.encode(calldataObj);
  const serializedData = abi.transactions.serialize([CODE, constructorCalldata, false]);
  console.log('serialized deploy data len:', serializedData.length);
  const validUntil = BigInt(Math.floor(Date.now() / 1000) + 3600);
  const params = {
    sender: SENDER,
    recipient: zeroAddress,
    numOfInitialValidators: BigInt(chain.defaultNumberOfInitialValidators),
    maxRotations: BigInt(chain.defaultConsensusMaxRotations),
    validUntil,
    saltNonce: 0n,
    userValue: 0n,
    feesDistribution: fees.distribution,
    txCalldata: serializedData,
    messageAllocations: fees.messageAllocations ?? [],
  };
  const data = encodeFunctionData({
    abi: chain.consensusMainContract.abi,
    functionName: 'addTransaction',
    args: [params],
  });
  const value = fees.feeValue;
  console.log('---TX---');
  console.log(JSON.stringify({ to: CONSENSUS, data, value: value.toString(), valueGen: (Number(value) / 1e18).toFixed(6), validUntil: validUntil.toString() }));
}
main().catch(e => { console.error('BUILD FAIL:', e.message); process.exit(1); });
