// Build an addTransaction for calling a method on an existing A2ACourtEscrow.
// Usage: node build_call.mjs <contractAddress> <functionName> <jsonArgsArray> [valueGen] [senderAddress]
//   valueGen: GEN to send as userValue with the call (the escrow payment).
//   senderAddress defaults to DEMO_BUYER env var.
// Writes the TX JSON to stdout (---TX--- block).
import { createClient, abi } from 'genlayer-js';
import { studioDevnet } from 'genlayer-js/chains';
import { http, encodeFunctionData } from 'viem';

const SENDER = process.argv[6] || process.env.DEMO_BUYER || '0x0000000000000000000000000000000000000000';
const chain = { ...studioDevnet, id: 61997, rpcUrls: { default: { http: ['https://studio-next.genlayer.com/api'] } } };
const CONSENSUS = chain.consensusMainContract.address;
const [, , address, functionName, argsJson, valueGen] = process.argv;
if (!address || !functionName || argsJson === undefined) {
  console.error('usage: node build_call.mjs <contract> <function> <jsonArgs> [valueGen] [sender]');
  process.exit(1);
}
const callArgs = JSON.parse(argsJson);
const client = createClient({ chain, transport: http(chain.rpcUrls.default.http[0]) });

async function main() {
  const fees = await client.estimateTransactionFees({});
  // Method call: data = [encode(makeCalldataObject(fn, args, kwargs)), leaderOnly]
  const calldataObj = abi.calldata.makeCalldataObject(functionName, callArgs, undefined);
  const methodCalldata = abi.calldata.encode(calldataObj);
  const serializedData = abi.transactions.serialize([methodCalldata, false]);
  const validUntil = BigInt(Math.floor(Date.now() / 1000) + 3600);
  const userValue = valueGen ? BigInt(Math.round(parseFloat(valueGen) * 1e18)) : 0n;
  const params = {
    sender: SENDER,
    recipient: address,
    numOfInitialValidators: BigInt(chain.defaultNumberOfInitialValidators),
    maxRotations: BigInt(chain.defaultConsensusMaxRotations),
    validUntil,
    saltNonce: 0n,
    userValue,
    feesDistribution: fees.distribution,
    txCalldata: serializedData,
    messageAllocations: fees.messageAllocations ?? [],
  };
  const data = encodeFunctionData({
    abi: chain.consensusMainContract.abi,
    functionName: 'addTransaction',
    args: [params],
  });
  const value = fees.feeValue + userValue;
  console.log('---TX---');
  console.log(JSON.stringify({ to: CONSENSUS, data, value: value.toString(), valueGen: (Number(value) / 1e18).toFixed(6), validUntil: validUntil.toString(), fn: functionName, args: callArgs }));
}
main().catch(e => { console.error('BUILD FAIL:', e.message); process.exit(1); });
