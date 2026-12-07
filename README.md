# A2A × Internet Court × GenLayer — Negotiate, escrow, adjudicate

**An agent negotiates. The escrow holds. The court decides.**

A buyer agent and a seller agent negotiate a service deal over Google's
**A2A protocol** (JSON-RPC, agent cards, task lifecycle). The agreed terms and
payment go into a **GenLayer intelligent escrow** on Studio Next. If the seller
does not deliver, the buyer disputes — and the **Internet Court** (GenLayer LLM
consensus) adjudicates on-chain and renders a verdict: **release** or **refund**.

Built for the GenLayer **"Internet Court: Partner Demo Lab"** (Mission 101).
Partner: **A2A** — the agent-to-agent protocol (Internet Court stack, layer 3).

## What is proven on-chain (not a mock)

> **Status 2026-12-07: LIVE — full end-to-end run complete.** The A2A
> negotiation ran, the escrow deployed, both deals ran to their final states,
> and the Internet Court rendered a real verdict on-chain. The demo wallet
> was funded with 1 test GEN via `sim_fundAccount` — see
> [Funding](#funding).

| | |
| --- | --- |
| **Contract** | `A2ACourtEscrow` v1.0.1 — `0x71b0CB5854947F6B9374F44CDf6912Bcb372D686` ([explorer](https://explorer-studio-dev.genlayer.com/address/0x71b0CB5854947F6B9374F44CDf6912Bcb372D686)) |
| **Deploy TX** | `0xacde5553523922d2ee0e16c4284d3904cc6c2089f70923ccb2de3e267a0ec86b` |
| **Chain** | GenLayer Studio Next · 61997 · RPC `https://studio-next.genlayer.com/api` |
| **Consensus** | `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575` |
| **Demo buyer wallet** | `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5` (test GEN only) |
| **Demo seller wallet** | `0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676` |

### deal-a2a-001 — disputed → REFUND (the court works)
- create `0xc8de2093de17b60b615baed912f4e62bf9660cfd272297e84925b6d03993c052` → dispute `0xcc5a211b45c701e4f4062c238806d271fbbc618ec197083c9f9b9eef16090f22` → adjudicate `0x0b84283ed79d2de3833d9fea1c69f9c9a3692b073c99592fe2ab7457ea5585e4`
- Status `resolved_refund`, outcome `refund`. Verdict: *"The seller failed to deliver the promised 10-page market-research report, providing no file, link, or message after payment. The funds must therefore be refunded to the buyer."*

### deal-a2a-002 — happy path → DELIVERED
- create `0x1d9a3acb976ac9eced99ea91e9eb7bb96e1fc3cc9fc2114e84d1b1aaab8dd902` → confirm_delivery `0x1575d234f53f9f615cca90d446d04a1885d4624b2b9c8c34f15a761eb6e43e69`
- Status `delivered`, outcome `release`.

Full proof (tx hashes, read-back output, method notes): `ONCHAIN_PROOF.md` (machine-readable: `ONCHAIN_PROOF.json`).

## Demo video

**44-second vertical demo video (9:16, YouTube Short format):**
[`video/a2a-internet-court-demo.mp4`](video/a2a-internet-court-demo.mp4) —
720×1280, H.264, 30 fps, ~0.6 MB. Title → A2A negotiation (0.08 → 0.05 GEN)
→ 0.05 GEN escrowed → dispute → on-chain verdict (REFUND) → happy-path
delivery (deal-a2a-002) → end card with repo + explorer links. Every number,
tx hash and the verdict text are the real values from `ONCHAIN_PROOF.json`;
the three marks are the official GenLayer wordmark, the official A2A colour
logo, and a styled "INTERNET COURT" text wordmark (no public Internet Court
logo file exists — none was invented).

Re-render it with:

```bash
cd video/src
python3 render.py   # Pillow + ffmpeg; writes ../a2a-internet-court-demo.mp4
```

See [`video/README.md`](video/README.md) for the scene-by-scene breakdown.
**Still to do for submission:** upload the mp4 as a YouTube Short and paste
its URL into `SUBMISSION.md` and the Portal (Mission 101).

## How it works

```
buyer agent ──A2A negotiate──► seller agent
     │  agree: 10-page market-research report, 0.05 GEN, 3 days
     ▼
A2ACourtEscrow (GenLayer intelligent contract)
     │  funds locked · deal facts stored · A2A task id on record
     ├─ confirm_delivery() ──► delivered → funds released
     └─ dispute(reason) ──► adjudicate()
                              Internet Court (LLM consensus) verdict:
                              release → seller · refund → buyer
```

The adjudication is the GenLayer-native pattern (same shape as the portal's
own WizardOfCoin contract): a leader LLM proposes
`{"release_funds": bool, "reply": "..."}` via `gl.nondet.exec_prompt` inside
`gl.vm.run_nondet_unsafe(leader_fn, validator_fn)`; validators independently
re-judge the same prompt and must agree on the boolean. The agreed verdict is
stored on-chain and settles the escrow.

A2A is Google's agent-to-agent protocol: agents discover each other through
agent cards (`/.well-known/agent-card.json`), exchange messages over JSON-RPC
2.0 (`message/send`, `tasks/get`), and track work through a task lifecycle
(`submitted → working → completed`). This demo uses the official `a2a-sdk`
1.4.0 (see `a2a/`).

## Repo layout

```
contracts/A2ACourtEscrow.py   intelligent escrow + Internet Court judge (py-genlayer)
a2a/
  seller_agent.py             A2A JSON-RPC server (agent card, message/send, tasks/get)
  buyer_agent.py              A2A JSON-RPC client
  negotiate.py                runs the negotiation, writes agreed_terms.json
scripts/
  build_deploy.mjs            build the deploy addTransaction (genlayer-js)
  build_call.mjs              build a method-call addTransaction (genlayer-js)
  sign_broadcast.py           sign + broadcast with the local demo wallet (web3.py)
  verify.mjs                  read a deal back from the contract
  run_demo.py                 end-to-end driver: negotiate → deploy → deal → dispute
                              → adjudicate → verify (+ happy path)
frontend/index.html           live deal view (reads Studio Next, falls back to snapshot)
video/
  a2a-internet-court-demo.mp4 44 s demo video (9:16 Short) — all data from ONCHAIN_PROOF.json
  src/render.py               Pillow + ffmpeg renderer (reproducible, no Node needed)
  assets/                     GenLayer + A2A logo files (Internet Court = text wordmark)
```

## Reproduce it

### 1. Run the A2A negotiation (no wallet needed)

```
cd a2a
python3 negotiate.py
# transcript prints; agreed terms land in a2a/agreed_terms.json
```

### 2. Open the demo page

Open `frontend/index.html` in a browser (or serve the folder). It re-reads both
deals live from Studio Next and falls back to the verified on-chain snapshot if
the RPC is unreachable.

### 3. Deploy your own copy (needs a wallet with test GEN on Studio Next)

```
cd scripts
npm install
pip install -r requirements.txt
# create the demo wallet (fresh key, chmod 600, NEVER commit it):
python3 -c "from eth_account import Account; a=Account.create(); print(a.address); print(a.key.hex())"
# save {"address": ..., "private_key": "0x..."} to ~/.internet-court-demo/demo_wallet.json
# fund it — see Funding below — then:
python3 run_demo.py
```

`run_demo.py` runs the whole story: negotiate → deploy → `create_deal` (0.05 GEN
escrowed) → `dispute` → `adjudicate` (court verdicts REFUND) → verify → happy
path deal (`confirm_delivery` → delivered / release). It prints every tx hash
and writes `ONCHAIN_PROOF.json`.

### 4. Drive a deal by hand

```
cd scripts
node build_deploy.mjs <yourAddress> > /tmp/deploy_tx.json
python3 sign_broadcast.py /tmp/deploy_tx.json
node build_call.mjs <contract> create_deal '["deal-a2a-001","<seller>","<a2aTaskId>","<item>","0.05"]' 0.05 <yourAddress> > /tmp/call_tx.json
python3 sign_broadcast.py /tmp/call_tx.json
node verify.mjs <contract> deal-a2a-001
```

## Funding

**Resolved 2026-12-07.** The demo buyer wallet
`0xA933913D19523Ae58aaF91cCA11bF081c378a5e5` was funded with **1 test GEN**
via the `sim_fundAccount` RPC method on
`https://studio-next.genlayer.com/api` (funding tx
`0xda572768fc4368e73118fce73ce7b4d2ba668fc4c5b6e67c536585c46a48e3e7`).
Test GEN only — no real funds anywhere.

For anyone reproducing this from scratch, the blockers still stand: the
GenLayer Studio in-app faucet is **disabled** on the Studio Next preview (the
Studio UI itself says: "Testnet — Studio features (logs, validators, faucet)
are disabled"), and the public faucet at
<https://testnet-faucet.genlayer.foundation> serves **Bradbury / Clarke (chain
4221), not Studio Next (61997)**, requires **0.1 ETH on Ethereum, L2s or
Sepolia**, and is a browser flow (captcha). ~0.5 test GEN covers deploy + both
deals; or set `DEMO_CONTRACT` to an already-deployed `A2ACourtEscrow` and run
`python3 run_demo.py --contract 0x...`.

Then `python3 run_demo.py` completes the end-to-end run. If a run is
interrupted after `create_deal` finalizes, resume it with
`python3 run_demo.py --contract 0x... --resume` instead of re-running (the
contract rejects duplicate deal ids).

## Gotchas (proven, do not "fix")

- The GenLayer node rejects 2-param `eth_estimateGas`. `web3.py` and `viem`
  both send 2 params and fail. `sign_broadcast.py` uses a 1-param call:
  `w3.manager.request_blocking("eth_estimateGas", [txobj])`, gas = estimate × 1.2.
- Gas price is 0 on this testnet; send a **legacy tx with no `type` field**.
- Transactions go to the **consensus contract**
  `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575`, not directly to the intelligent
  contract.
- The py-genlayer version header matters — use
  `# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }`
  (the version supporting TreeMap and the `from genlayer import *` +
  `gl.Contract` pattern). The Storage-template version does NOT support
  TreeMap; contracts deployed with it finalize but are unreadable.
- Deploy fee deposit is ~0.1 GEN; most of it is refunded when the transaction
  finalizes. Reads are free.
- `create_deal` must be `@gl.public.write.payable` and check
  `gl.message.value` against the agreed amount — the current GenLayer VM
  rejects non-zero value to a non-payable method. See `ONCHAIN_PROOF.md`
  "Deploy method" for the two failed deploys that proved this.
- The deployed contract address is NOT in the receipt (`contractAddress:
  null`). Resolve it from `eth_getTransactionByHash` ->
  `data.contract_address`.
- A receipt with status 1 is NOT finality on Studio Next. Wait for consensus
  status `FINALIZED` with `txExecutionResultName == FINISHED_WITH_RETURN`
  via `eth_getTransactionByHash` (`scripts/run_demo.py` does this).

## Testnet only

Everything here runs on GenLayer Studio Next testnet with test GEN. No real
funds. The demo wallet private key lives only in
`~/.internet-court-demo/demo_wallet.json` (chmod 600) and is never committed,
printed, or shared.

## License

MIT — see `LICENSE`.
