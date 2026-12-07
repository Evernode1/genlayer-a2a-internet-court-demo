# A2A × Internet Court — on-chain proof (Studio Next, chain 61997)

## Status — 2026-12-07

**PENDING FUNDING.** The contract is not yet deployed: the fresh demo wallet
holds 0 GEN and there is no working scriptable faucet for Studio Next (see
"Funding blocker" below). Everything that can be verified without funds IS
verified; nothing here is faked — no address or tx hash is claimed until it
exists. This file will be updated with the real hashes the moment
`scripts/run_demo.py` completes.

## Contract

- **A2ACourtEscrow**: *pending deployment*
- **Deploy TX**: *pending*
- **Explorer (contract)**: *pending*
- **Consensus contract**: `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575`
- **RPC**: https://studio-next.genlayer.com/api
- **Demo buyer wallet**: `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5` (balance 0 GEN, verified on-chain 2026-12-07)
- **Demo seller wallet**: `0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676`
- **py-genlayer version (Depends)**: `1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`

## Verified WITHOUT funds (2026-12-07)

- A2A negotiation runs end to end locally (`a2a/negotiate.py`): seller quotes
  0.08 GEN, buyer counters 0.05 GEN, seller accepts; agreed terms written to
  `a2a/agreed_terms.json` with task state `completed`.
  - A2A task id from the verified run: `c333ad86-3d7a-48b3-9940-347fe114872e`
- `scripts/build_deploy.mjs` builds a valid deploy addTransaction against live
  Studio Next RPC: fee deposit 0.100000 GEN, serialized data length 18600,
  target = consensus contract `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575`.
- `scripts/build_call.mjs` builds a valid `create_deal` addTransaction
  (0.05 GEN userValue) against live RPC.
- Live RPC check: chain id 61997, latest block 1796650501 (2026-12-07).

## Deal lifecycle (to be filled by the live run)

### deal-a2a-001 — dispute -> Internet Court adjudication -> REFUND
- Item: "10-page market-research report (English, PDF)", amount 0.05 GEN
- create_deal TX: *pending* -> status `created`
- dispute TX: *pending* -> status `disputed`
  - Reason: "The seller never sent the report. No file, no link, no message after payment. Three days passed and nothing was delivered."
- adjudicate TX: *pending* -> status `resolved_refund`, outcome `refund`
  - Verdict (LLM consensus): *pending*

### deal-a2a-002 — happy path -> DELIVERED
- Item: "Logo design pack (3 concepts, SVG + PNG)", amount 0.03 GEN
- create_deal TX: *pending* -> status `created`
- confirm_delivery TX: *pending* -> status `delivered`, outcome `release`

## Funding blocker (exact facts)

1. GenLayer Studio's in-app faucet is **disabled** on the Studio Next preview.
   Evidence: the Studio JS bundle (`studio-next.genlayer.com/assets/index-*.js`)
   renders "Testnet — Studio features (logs, validators, faucet) are disabled"
   and links out to the public faucet.
2. The public faucet <https://testnet-faucet.genlayer.foundation> serves
   **Bradbury / Clarke (chain 4221), not Studio Next (61997)**, requires
   **0.1 ETH on Ethereum, L2s or Sepolia**, and is a browser flow.
3. What unblocks the run: ~0.5 test GEN on Studio Next (chain 61997) sent to
   `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5` (deploy ~0.1 GEN fee deposit,
   mostly refunded on finalization; two deals 0.05 + 0.03 GEN; per-call fee
   deposits), OR a funded wallet's address passed as `--contract` after a
   manual deploy. After funding, `python3 scripts/run_demo.py` completes the
   run in one command and this file is updated with real hashes.

## Deploy method (proven pattern)

- Build addTransaction calldata with genlayer-js SDK in Node
  (`scripts/build_deploy.mjs` for deploys, `scripts/build_call.mjs` for calls).
- Sign + broadcast with the local demo wallet (`scripts/sign_broadcast.py`).
- GenLayer node `eth_estimateGas` accepts ONLY 1 param — use
  `w3.manager.request_blocking("eth_estimateGas", [txobj])`, gas = estimate x 1.2,
  gasPrice 0, legacy tx WITHOUT a "type" field, chainId 61997.
- Method calls: `data = [encode(makeCalldataObject(fn, args, kwargs)), leaderOnly]`,
  `serialized = serialize(data)`, `recipient = <contract address>`.

## How the adjudication works

`adjudicate(deal_id)` builds a prompt from the deal facts + dispute reason, calls
`gl.nondet.exec_prompt(prompt, response_format="json")` inside
`gl.vm.run_nondet_unsafe(leader_fn, validator_fn)` — the leader proposes a verdict
(`{"release_funds": bool, "reply": str}`) and validators independently re-run the
same prompt and must agree on the boolean. The agreed verdict is stored on-chain
and sets the deal status to `resolved_release` or `resolved_refund`.
