# A2A × Internet Court × GenLayer — agent skill

Use this skill to reproduce the demo: two agents negotiate over A2A, the deal
is escrowed in a GenLayer intelligent contract, and the Internet Court
adjudicates a dispute on-chain. The full skill (same content) also lives at
the repo root as `SKILL.md`.

## Prerequisites

- Python 3.11+ with `web3` (`pip install -r scripts/requirements.txt`)
- Node 18+ (`cd scripts && npm install`)
- A wallet with test GEN on GenLayer Studio Next (chain 61997). See
  README.md "Funding" — the Studio faucet is currently disabled and the public
  faucet serves a different chain, so funding is the one manual step.

## Steps

### 1. Negotiate (no wallet needed)

```bash
cd a2a
python3 negotiate.py
```

Expected transcript (messages as sent over `message/send`):

```
[BUYER ] Hi, I'd like to order: 10-page market-research report (English, PDF). What is your price?
[SELLER] I can write that 10-page market-research report (English, PDF). My price is 0.08 GEN, delivery within 3 days. What do you say?
[BUYER ] That is above my budget. I can pay 0.05 GEN. Deal?
[SELLER] Deal. 0.05 GEN for the 10-page market-research report (English, PDF), delivery within 3 days. Agreed terms attached — please escrow the payment.
```

Agreed terms are written to `a2a/agreed_terms.json` (`deal_id`,
`item`, `price_gen`, `deadline_days`, `a2a_task_id`).

### 2. Create the demo wallet (fresh, local only)

```bash
python3 - <<'EOF'
import json, os
from eth_account import Account
a = Account.create()
os.makedirs(os.path.expanduser("~/.internet-court-demo"), exist_ok=True)
p = os.path.expanduser("~/.internet-court-demo/demo_wallet.json")
json.dump({"address": a.address, "private_key": a.key.hex()}, open(p, "w"))
os.chmod(p, 0o600)
print("buyer:", a.address)
EOF
```

Fund it with ~0.5 test GEN on Studio Next (see README.md "Funding").
NEVER commit the keyfile. NEVER print the private key.

### 3. Run the end-to-end demo

```bash
cd scripts
python3 run_demo.py
```

This runs: negotiate → deploy `A2ACourtEscrow` → `create_deal` (0.05 GEN
escrowed) → `dispute` → `adjudicate` (court verdicts REFUND) → verify →
happy-path deal (`confirm_delivery` → delivered / release). It prints every tx
hash and writes `ONCHAIN_PROOF.json`.

To reuse an existing deployment: `python3 run_demo.py --contract 0x...`

### 4. Verify by hand

```bash
cd scripts
node verify.mjs <contract> deal-a2a-001
node verify.mjs <contract> deal-a2a-002
```

Expected: `deal-a2a-001` status `resolved_refund`, outcome `refund`, with the
court's verdict text; `deal-a2a-002` status `delivered`, outcome `release`.

### 5. Run the tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r tests/requirements.txt
npm test   # 25 tests + 12 frontend smoke checks (needs `npm run build` in site/ first)
```

## Contract API (`contracts/A2ACourtEscrow.py`)

| Method | Who | Effect |
| --- | --- | --- |
| `create_deal(deal_id, seller, a2a_task_id, item, amount)` | buyer | `created`, payment escrowed (send `amount` GEN as userValue) |
| `confirm_delivery(deal_id)` | buyer | `delivered`, outcome `release` |
| `dispute(deal_id, reason)` | buyer | `disputed` |
| `adjudicate(deal_id)` | anyone | LLM consensus verdict → `resolved_release` or `resolved_refund` |
| `get_deal(deal_id)` / `get_status(deal_id)` / `get_name()` | anyone (view) | read-back |

Deal states: `created → disputed → resolved_refund | resolved_release`;
`created → delivered` (outcome `release`).

## Gotchas

- GenLayer `eth_estimateGas` accepts ONLY 1 param — use
  `w3.manager.request_blocking("eth_estimateGas", [txobj])`.
- Gas price 0; legacy tx, NO `type` field; chain id 61997.
- Txs go to the consensus contract
  `0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575`, not the intelligent contract.
- py-genlayer Depends header must be
  `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`
  (TreeMap support). Other versions finalize but are unreadable.
- Adjudication is LLM consensus: the leader proposes
  `{"release_funds": bool, "reply": str}` and validators must agree on the
  boolean. A vague dispute leans release; concrete non-delivery refunds.
