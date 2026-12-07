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

**Live contract (Studio Next, chain 61997):** *pending deployment — the demo
wallet is funded as the one manual step; see README.md "Funding". The A2A
negotiation runs end to end today and both transaction builders are verified
against live Studio Next RPC.*

**Demo video:** *to be recorded once the on-chain run completes — the video
agent needs the contract address, the deploy/deal/dispute/adjudicate tx
hashes, the verdict text, and `frontend/index.html`.*

**How to reproduce:** `SKILL.md` in the repo (negotiate → fund demo wallet →
`python3 scripts/run_demo.py`). Full proof in `ONCHAIN_PROOF.md`.
