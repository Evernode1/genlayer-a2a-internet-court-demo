# Submission — Internet Court: Partner Demo Lab (Mission 101)

> Paste-ready Portal submission. The live site is deployed; only the
> YouTube Short URL is still a TODO placeholder until the video is
> uploaded as a Short — everything else is live and verified.

## Fields

| Field | Value |
| --- | --- |
| Name | A2A × Internet Court × GenLayer — Negotiate, escrow, adjudicate |
| Tag | A2A |
| Website | https://genlayer-a2a-internet-court-demo-sage.vercel.app/ |
| GitHub | https://github.com/Evernode1/genlayer-a2a-internet-court-demo |
| Contract link | https://explorer-studio-dev.genlayer.com/address/0x71b0CB5854947F6B9374F44CDf6912Bcb372D686 |
| Demo URL | TODO — YouTube Short URL (upload `video/a2a-internet-court-demo.mp4`) |

## One-liner (144/180 chars)

Two agents negotiate over A2A, the payment is escrowed in a GenLayer
intelligent contract, and the Internet Court adjudicates disputes on-chain.

## Description

A buyer agent and a seller agent negotiate a service deal over Google's A2A
protocol (agent card, `message/send`, `tasks/get`): the seller quotes 0.08
GEN, the buyer counters 0.05 GEN, the seller accepts. The agreed terms and
payment go into `A2ACourtEscrow`, a GenLayer intelligent contract on Studio
Next. The seller delivers nothing, so the buyer disputes; the Internet Court
— GenLayer LLM consensus, leader proposes and validators re-judge — returns a
verdict on-chain and the escrow settles it (REFUND). A second deal runs the
happy path (`confirm_delivery` → delivered / release). Both deals, every tx
hash and the verdict are live on-chain and reproducible with one command.

## How-to (run it yourself)

1. **Open the live site** (Vercel URL above): both deals with live reads, the
   cases grid with every tx linked, the embedded 44 s video, interactive
   replays of the A2A negotiation and the dispute → verdict flow, and the
   "Try the contract live" section — connect a wallet (Studio Next, test GEN
   only) to look up any deal, create a deal, confirm delivery, dispute, or
   adjudicate, with every tx linked to the explorer.
2. **Open the contract on the explorer** and read
   `get_deal("deal-a2a-001")` → status `resolved_refund`, outcome `refund`,
   with the court's verdict text.
3. **Open the adjudicate tx**
   `0x0b84283ed79d2de3833d9fea1c69f9c9a3692b073c99592fe2ab7457ea5585e4`
   and confirm it is FINALIZED with the verdict on-chain.
4. **Replay the negotiation with no wallet:**
   `git clone https://github.com/Evernode1/genlayer-a2a-internet-court-demo`
   then `cd a2a && python3 negotiate.py` — seller quotes 0.08 GEN, buyer
   counters 0.05 GEN, seller accepts, task completes with the agreed-terms
   artifact.
5. **Run the tests:** `python3 -m venv .venv && .venv/bin/pip install -r
   tests/requirements.txt && npm test` — 25 tests + 21 frontend smoke checks
   (contract direct-mode, real A2A JSON-RPC, snapshot integrity, built-site
   smoke).

## Expected verification outcome

The site shows deal-a2a-001 `resolved_refund` with the court's verdict text
and deal-a2a-002 `delivered`; the adjudicate tx is FINALIZED on Studio Next;
the A2A negotiation reproduces 0.08 → 0.05 GEN with the task completed;
`npm test` passes (25 tests + 12 smoke checks).

## Partner depth (plain statement)

A2A is the Internet Court stack's negotiation layer. The negotiation is real
JSON-RPC between two independent agents (buyer + seller) implementing the A2A
protocol surface — agent card, `message/send`, `tasks/get` — per
https://a2a-protocol.org/. It is not a third-party A2A service, and this
submission does not claim one. GenLayer is used meaningfully: the escrow and
the court verdict are intelligent-contract state, settled by LLM consensus
on-chain — not decoration.

## Evidence

- Repo: https://github.com/Evernode1/genlayer-a2a-internet-court-demo
- Live site: https://genlayer-a2a-internet-court-demo-sage.vercel.app/ (Root Directory `site/`)
- Demo video (44 s, 9:16): `video/a2a-internet-court-demo.mp4` in the repo;
  YouTube Short: TODO — Short URL
- Contract (Studio Next, chain 61997):
  https://explorer-studio-dev.genlayer.com/address/0x71b0CB5854947F6B9374F44CDf6912Bcb372D686
- Deploy tx:
  https://explorer-studio-dev.genlayer.com/tx/0xacde5553523922d2ee0e16c4284d3904cc6c2089f70923ccb2de3e267a0ec86b
- deal-a2a-001 (REFUND): create
  https://explorer-studio-dev.genlayer.com/tx/0xc8de2093de17b60b615baed912f4e62bf9660cfd272297e84925b6d03993c052
  · dispute
  https://explorer-studio-dev.genlayer.com/tx/0xcc5a211b45c701e4f4062c238806d271fbbc618ec197083c9f9b9eef16090f22
  · adjudicate
  https://explorer-studio-dev.genlayer.com/tx/0x0b84283ed79d2de3833d9fea1c69f9c9a3692b073c99592fe2ab7457ea5585e4
- deal-a2a-002 (DELIVERED): create
  https://explorer-studio-dev.genlayer.com/tx/0x1d9a3acb976ac9eced99ea91e9eb7bb96e1fc3cc9fc2114e84d1b1aaab8dd902
  · confirm
  https://explorer-studio-dev.genlayer.com/tx/0x1575d234f53f9f615cca90d446d04a1885d4624b2b9c8c34f15a761eb6e43e69
- Release manifest: `deployments/release-manifest.json` (contract sha256 +
  git blob + commit, `deployed_source_identical: true`, both cases)
- Full proof: `ONCHAIN_PROOF.md` / `ONCHAIN_PROOF.json`
- Reproduce: `SKILL.md` (also `skills/a2a-internet-court/SKILL.md`)
- Tests: `tests/` — 18 direct-mode contract tests, 3 A2A tests, 4 snapshot
  tests, 12 frontend smoke checks (`tests/README.md`)
