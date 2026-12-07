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

> **Status 2026-12-07: the A2A negotiation runs end to end locally and both
> transaction builders are verified against live Studio Next RPC. The on-chain
> deployment is PENDING FUNDING — see [Funding](#funding) for the one manual
> step. Nothing below is faked: no contract address or tx hash is claimed
> until it exists.**

| | |
| --- | --- |
| **Contract** | `A2ACourtEscrow` — *pending deployment* |
| **Chain** | GenLayer Studio Next · 61997 · RPC `https://studio-next.genlayer.com/api` |
| **Consensus** | `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575` |
| **Demo buyer wallet** | `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5` (fresh, test GEN only) |
| **Demo seller wallet** | `0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676` |

### deal-a2a-001 — disputed → REFUND (the court works) — *pending run*
### deal-a2a-002 — happy path → DELIVERED — *pending run*

Full proof (tx hashes, read-back output, method notes): `ONCHAIN_PROOF.md`.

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
(`submitted → working → completed`). This demo implements that surface with the
Python standard library only, so it runs anywhere with no extra dependency.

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

**This is the one step that cannot be done from a script on this machine.**

- The GenLayer Studio in-app faucet is **disabled** on the Studio Next preview
  (the Studio UI itself says: "Testnet — Studio features (logs, validators,
  faucet) are disabled").
- The public faucet at <https://testnet-faucet.genlayer.foundation> serves
  **Bradbury / Clarke (chain 4221), not Studio Next (61997)**, requires
  **0.1 ETH on Ethereum, L2s or Sepolia**, and is a browser flow (captcha).

**To fund the demo wallet, do ONE of these (test GEN only, ~0.5 GEN covers
deploy + both deals):**

1. In GenLayer Studio (`https://studio-next.genlayer.com`), open the faucet
   from the account menu if it is re-enabled, and fund
   `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5`.
2. Or send ~0.5 test GEN on Studio Next (chain 61997) from any funded wallet
   to `0xA933913D19523Ae58aaF91cCA11bF081c378a5e5`.
3. Or set `DEMO_CONTRACT` to an already-deployed `A2ACourtEscrow` and run
   `python3 run_demo.py --contract 0x...`.

Then `python3 run_demo.py` completes the end-to-end run.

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

## Testnet only

Everything here runs on GenLayer Studio Next testnet with test GEN. No real
funds. The demo wallet private key lives only in
`~/.internet-court-demo/demo_wallet.json` (chmod 600) and is never committed,
printed, or shared.

## License

MIT — see `LICENSE`.
