# Submission — Internet Court: Partner Demo Lab (Mission 101)

**Title:** A2A × Internet Court × GenLayer — Negotiate, escrow, adjudicate

**Partner protocol:** A2A (Google's agent-to-agent protocol) — agents discover
each other via agent cards, negotiate over JSON-RPC (`message/send`,
`tasks/get`), and agree on deal terms.

**What it does:** A buyer agent and a seller agent negotiate a service deal
over A2A (10-page market-research report, 0.08 GEN asked → 0.05 GEN agreed).
The agreed terms + payment go into a GenLayer intelligent escrow
(`A2ACourtEscrow`) on Studio Next. The seller fails to deliver (no file, no
link, no message); the buyer disputes; the Internet Court — GenLayer LLM
consensus, leader proposes / validators re-judge — returns a verdict and the
escrow settles it (REFUND). A second deal runs the happy path
(`confirm_delivery` → delivered / release).

**Repo:** https://github.com/Evernode1/genlayer-a2a-internet-court-demo

**Live contract (Studio Next, chain 61997):**
`0x71b0CB5854947F6B9374F44CDf6912Bcb372D686` —
https://explorer-studio-dev.genlayer.com/address/0x71b0CB5854947F6B9374F44CDf6912Bcb372D686
(deploy tx `0xacde5553523922d2ee0e16c4284d3904cc6c2089f70923ccb2de3e267a0ec86b`).
deal-a2a-001: create `0xc8de2093de17b60b615baed912f4e62bf9660cfd272297e84925b6d03993c052`,
dispute `0xcc5a211b45c701e4f4062c238806d271fbbc618ec197083c9f9b9eef16090f22`,
adjudicate `0x0b84283ed79d2de3833d9fea1c69f9c9a3692b073c99592fe2ab7457ea5585e4` →
`resolved_refund`, verdict: "The seller failed to deliver the promised
10-page market-research report, providing no file, link, or message after
payment. The funds must therefore be refunded to the buyer." deal-a2a-002:
create `0x1d9a3acb976ac9eced99ea91e9eb7bb96e1fc3cc9fc2114e84d1b1aaab8dd902`,
confirm_delivery `0x1575d234f53f9f615cca90d446d04a1885d4624b2b9c8c34f15a761eb6e43e69`
→ `delivered`. Full proof: `ONCHAIN_PROOF.md` / `ONCHAIN_PROOF.json`.

**Demo video:** *to be recorded — the video agent needs the contract address,
the deploy/deal/dispute/adjudicate tx hashes, the verdict text, and
`frontend/index.html` (all live in this repo now).*

**How to reproduce:** `SKILL.md` in the repo (negotiate → fund demo wallet →
`python3 scripts/run_demo.py`). Full proof in `ONCHAIN_PROOF.md`.
