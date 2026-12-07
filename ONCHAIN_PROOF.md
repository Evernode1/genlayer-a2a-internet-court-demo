# A2A × Internet Court — on-chain proof (Studio Next, chain 61997)

## Status — 2026-12-07

**LIVE — full end-to-end run complete 2026-12-07.** The A2A negotiation ran,
the escrow deployed, both deals ran to their final states, and the Internet
Court rendered a real on-chain verdict. Every hash below is real, from Studio
Next, and every deal was read back from the deployed contract with
`scripts/verify.mjs`. Machine-readable copy: `ONCHAIN_PROOF.json`.

## Contract

- **A2ACourtEscrow** (v1.0.1): `0x71b0CB5854947F6B9374F44CDf6912Bcb372D686`
- **Deploy TX**: `0xacde5553523922d2ee0e16c4284d3904cc6c2089f70923ccb2de3e267a0ec86b`
- **Explorer (contract)**: https://explorer-studio-dev.genlayer.com/address/0x71b0CB5854947F6B9374F44CDf6912Bcb372D686
- **Consensus contract**: `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575`
- **RPC**: https://studio-next.genlayer.com/api
- **Demo buyer wallet**: `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5` (funded with 1 test GEN via `sim_fundAccount`, tx `0xda572768fc4368e73118fce73ce7b4d2ba668fc4c5b6e67c536585c46a48e3e7`; balance 0.9190556519999902 GEN after the run — 0.08 GEN sits in the escrow contract)
- **Demo seller wallet**: `0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676`
- **py-genlayer version (Depends)**: `1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`

## A2A negotiation (the deal terms)

Buyer agent and seller agent negotiated over A2A (`a2a/negotiate.py`):
seller asked 0.08 GEN, buyer countered 0.05 GEN, seller accepted. Agreed terms
in `a2a/agreed_terms.json`, A2A task id `50666613-690a-46cd-ad76-5ff8eb632edf`,
state `completed`.

Transcript:

```
[BUYER ] I'd like to order: 10-page market-research report (English, PDF). What is your price?
[SELLER] I can write that 10-page market-research report (English, PDF). My price is 0.08 GEN, delivery within 3 days. What do you say?
[BUYER ] I can pay 0.05 GEN. Deal?
[SELLER] Deal. 0.05 GEN for the 10-page market-research report (English, PDF), delivery within 3 days. Agreed terms attached — please escrow the payment.
```

## Deal lifecycle (live run)

### deal-a2a-001 — dispute -> Internet Court adjudication -> REFUND
- Item: "10-page market-research report (English, PDF)", amount 0.05 GEN
- create_deal TX: `0xc8de2093de17b60b615baed912f4e62bf9660cfd272297e84925b6d03993c052` -> status `created`
- dispute TX: `0xcc5a211b45c701e4f4062c238806d271fbbc618ec197083c9f9b9eef16090f22` -> status `disputed`
  - Reason: "The seller never sent the report. No file, no link, no message after payment. Three days passed and nothing was delivered."
- adjudicate TX: `0x0b84283ed79d2de3833d9fea1c69f9c9a3692b073c99592fe2ab7457ea5585e4` -> status `resolved_refund`, outcome `refund`
  - Verdict (LLM consensus, stored on-chain): "The seller failed to deliver the promised 10-page market-research report, providing no file, link, or message after payment. The funds must therefore be refunded to the buyer."

### deal-a2a-002 — happy path -> DELIVERED
- Item: "Logo design pack (3 concepts, SVG + PNG)", amount 0.03 GEN
- create_deal TX: `0x1d9a3acb976ac9eced99ea91e9eb7bb96e1fc3cc9fc2114e84d1b1aaab8dd902` -> status `created`
- confirm_delivery TX: `0x1575d234f53f9f615cca90d446d04a1885d4624b2b9c8c34f15a761eb6e43e69` -> status `delivered`, outcome `release`

## Read-back verification (independent, after finalization)

```
$ node scripts/verify.mjs 0x71b0CB5854947F6B9374F44CDf6912Bcb372D686 deal-a2a-001
get_status(deal-a2a-001) => "resolved_refund"
get_deal(deal-a2a-001) => "{\"buyer\": \"0xA933913D19523Ae58aaF91cCA11bF081c378a5e5\", \"seller\": \"0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676\", \"a2a_task_id\": \"50666613-690a-46cd-ad76-5ff8eb632edf\", \"item\": \"10-page market-research report (English, PDF)\", \"amount\": \"0.05\", \"status\": \"resolved_refund\", \"dispute_reason\": \"The seller never sent the report. No file, no link, no message after payment. Three days passed and nothing was delivered.\", \"verdict\": \"The seller failed to deliver the promised 10-page market-research report, providing no file, link, or message after payment. The funds must therefore be refunded to the buyer.\", \"outcome\": \"refund\"}"

$ node scripts/verify.mjs 0x71b0CB5854947F6B9374F44CDf6912Bcb372D686 deal-a2a-002
get_status(deal-a2a-002) => "delivered"
get_deal(deal-a2a-002) => "{\"buyer\": \"0xA933913D19523Ae58aaF91cCA11bF081c378a5e5\", \"seller\": \"0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676\", \"a2a_task_id\": \"50666613-690a-46cd-ad76-5ff8eb632edf\", \"item\": \"Logo design pack (3 concepts, SVG + PNG)\", \"amount\": \"0.03\", \"status\": \"delivered\", \"dispute_reason\": \"\", \"verdict\": \"\", \"outcome\": \"release\"}"
```

Every transaction above was waited to consensus status **FINALIZED** with
execution `FINISHED_WITH_RETURN` (checked via `eth_getTransactionByHash`,
not the receipt — see "Finality" below). Explorer links follow the pattern
`https://explorer-studio-dev.genlayer.com/tx/<hash>`.

## Funding (resolved 2026-12-07)

The demo buyer wallet was funded with **1 test GEN** via the `sim_fundAccount`
RPC method on `https://studio-next.genlayer.com/api` (funding tx
`0xda572768fc4368e73118fce73ce7b4d2ba668fc4c5b6e67c536585c46a48e3e7`;
on-chain balance verified `0xde0b6b3a7640000` = 1 GEN before the run). Test GEN
only — no real funds anywhere. The earlier blockers still stand for anyone
reproducing this: the Studio in-app faucet is disabled on the Studio Next
preview, and the public faucet at
<https://testnet-faucet.genlayer.foundation> serves Bradbury / Clarke (chain
4221), not Studio Next (61997).

## Deploy method (proven pattern)

- Build addTransaction calldata with genlayer-js SDK in Node
  (`scripts/build_deploy.mjs` for deploys, `scripts/build_call.mjs` for calls).
- Sign + broadcast with the local demo wallet (`scripts/sign_broadcast.py`).
- GenLayer node `eth_estimateGas` accepts ONLY 1 param — use
  `w3.manager.request_blocking("eth_estimateGas", [txobj])`, gas = estimate x 1.2,
  gasPrice 0, legacy tx WITHOUT a "type" field, chainId 61997.
- Method calls: `data = [encode(makeCalldataObject(fn, args, kwargs)), leaderOnly]`,
  `serialized = serialize(data)`, `recipient = <contract address>`.
- The deployed contract address is NOT in the receipt (GenLayer receipts carry
  `contractAddress: null` and `blockNumber: 0`). Resolve it from the raw tx:
  `eth_getTransactionByHash` -> `data.contract_address` (== `recipient` /
  `to_address`).
- `create_deal` MUST be `@gl.public.write.payable` and must check
  `gl.message.value` against the agreed amount: the current GenLayer VM
  rejects any non-zero value sent to a non-payable method
  (`ValueError: called non-payable method ... with non-zero value`). The
  first deploy of this demo (v1.0.0, contract
  `0x89D91925dCDE26C83dB876B403D416Ae789B1414`, deploy tx
  `0xcf0e8ad542790368e6437ccbe4c7f166f9301efc4ec17d1083dff668d1d8c173`)
  failed exactly this way on `create_deal`
  (`0xbf077fa6b7c61471f59a2f237e1fdf92b79a20bcdd3cdae118064a1af81a1606`,
  `FINISHED_WITH_ERROR`); the fix is in contract v1.0.1. A second deploy
  (contract `0x283a04806022D8Def93EAf311E72f457177D357A`, deploy tx
  `0x265f2f96864cf1a9a93a85aae4cd9856765cbae9cbb743808cd83467dc8bbfc2`)
  carried a broken `_new_deal` helper (editing accident) and its `create_deal`
  (`0x9d3124f57a6cdf2cb63ab6ca54bd132c7eed7437e5c6da25f8b9d77ac784cf3f`)
  failed with `NameError: name '_new_deal' is not defined`. The live contract
  above is the corrected redeploy. The superseded contracts hold no deals.

## Finality — how "waited" is defined here (a real gotcha)

`eth_getTransactionReceipt` returns a receipt with status 1 almost
immediately, even for transactions that later finish with
`FINISHED_WITH_ERROR` — it is NOT finality. `scripts/run_demo.py`
(`wait_finalized`) polls `eth_getTransactionByHash` until consensus status is
`FINALIZED` and requires `txExecutionResultName == FINISHED_WITH_RETURN`,
raising otherwise. It tries both RPC hosts
(`studio-next.genlayer.com` and `studio-dev.genlayer.com` — same environment,
different nodes) per poll, with a fresh provider each time and a 30 s
per-request timeout.

Why: on this machine the egress proxy password rotates every few minutes, so a
long-lived process keeps stale proxy credentials and its polls hit a stale
GenLayer node that answers `Transaction ... not found` (-32001) forever, while
fresh processes see the same tx fine. The run driver also accepts `--resume`
to continue after an already-finalized `create_deal` instead of re-creating
the deal (the contract rejects duplicates).

## How the adjudication works

`adjudicate(deal_id)` builds a prompt from the deal facts + dispute reason, calls
`gl.nondet.exec_prompt(prompt, response_format="json")` inside
`gl.vm.run_nondet_unsafe(leader_fn, validator_fn)` — the leader proposes a verdict
(`{"release_funds": bool, "reply": str}`) and validators independently re-run the
same prompt and must agree on the boolean. The agreed verdict is stored on-chain
and sets the deal status to `resolved_release` or `resolved_refund`.
