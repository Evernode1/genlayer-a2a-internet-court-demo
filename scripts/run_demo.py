"""run_demo.py — end-to-end demo driver.

Runs the full story on GenLayer Studio Next (chain 61997, test GEN only):

  1. A2A negotiation (buyer <-> seller agents) -> agreed terms
  2. create_deal(deal-a2a-001) with 0.05 GEN escrowed
  3. dispute() — seller never delivered (no file, no link, no message)
  4. adjudicate() — the Internet Court (LLM consensus) verdicts REFUND
  5. verify: read the deal back on-chain
  6. Happy path (second deal): create_deal(deal-a2a-002) -> confirm_delivery()
     -> status "delivered", outcome "release"

Each on-chain step builds its transaction with genlayer-js (Node), signs and
broadcasts it with the local demo wallet (Python/web3.py), then waits for the
transaction to finalize before continuing.

Prerequisites:
  * Node deps installed:  cd scripts && npm install
  * Demo wallet funded with test GEN on Studio Next (see README.md "Funding").
    The wallet key lives in ~/.internet-court-demo/demo_wallet.json (chmod 600)
    and is NEVER committed.
  * DEMO_CONTRACT env var set after first deploy, or pass --contract.

Usage:
  python3 run_demo.py [--contract 0x...] [--skip-happy-path] [--out proof.json]
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "a2a"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RPC = "https://studio-next.genlayer.com/api"
EXPLORER = "https://explorer-studio-dev.genlayer.com"

DISPUTE_REASON = (
    "The seller never sent the report. No file, no link, no message after payment. "
    "Three days passed and nothing was delivered."
)


def sh(cmd, env=None, cwd=None):
    print("  $", " ".join(cmd))
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=cwd)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise RuntimeError(f"command failed: {' '.join(cmd)}")
    return r.stdout


def extract_tx_json(node_out: str) -> dict:
    marker = "---TX---"
    idx = node_out.index(marker)
    return json.loads(node_out[idx + len(marker):].strip().splitlines()[0])


def wait_finalized(txhash: str, timeout_s: int = 600):
    from web3 import Web3
    w3 = Web3(Web3.HTTPProvider(RPC))
    print(f"  waiting for {txhash} to finalize ...")
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            receipt = w3.eth.get_transaction_receipt(txhash)
            if receipt is not None and receipt.get("status") in (1, "0x1"):
                print(f"  finalized in block {receipt['blockNumber']}")
                return receipt
        except Exception:
            pass
        time.sleep(10)
    raise RuntimeError(f"tx {txhash} did not finalize within {timeout_s}s")


def build_and_send(fn: str, args: list, value_gen: str, contract: str, buyer: str, step: str) -> str:
    print(f"\n== {step}: {fn}({', '.join(repr(a) for a in args)}) ==")
    node_out = sh(["node", os.path.join(HERE, "build_call.mjs"), contract, fn,
                   json.dumps(args), value_gen, buyer], cwd=HERE)
    txj = extract_tx_json(node_out)
    print(f"  fee deposit: {txj['valueGen']} GEN (value {value_gen} GEN + fees)")
    with open("/tmp/a2a_tx.json", "w") as f:
        json.dump(txj, f)
    out = sh([sys.executable, os.path.join(HERE, "sign_broadcast.py"), "/tmp/a2a_tx.json"],
             cwd=HERE)
    print(out.strip())
    txhash = json.load(open("/tmp/genlayer_broadcast_result.json"))["txHash"]
    wait_finalized(txhash)
    print(f"  explorer: {EXPLORER}/tx/{txhash}")
    return txhash


def verify(contract: str, deal_id: str):
    out = sh(["node", os.path.join(HERE, "verify.mjs"), contract, deal_id], cwd=HERE)
    print(out.strip())
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", default=os.environ.get("DEMO_CONTRACT", ""))
    parser.add_argument("--skip-happy-path", action="store_true")
    parser.add_argument("--out", default=os.path.join(ROOT, "ONCHAIN_PROOF.json"))
    args = parser.parse_args()

    keyfile = os.path.expanduser("~/.internet-court-demo/demo_wallet.json")
    wallets = json.load(open(os.path.expanduser("~/.internet-court-demo/wallets.json")))
    buyer = wallets["buyer"]["address"]
    seller = wallets["seller"]["address"]
    print(f"buyer (demo wallet):  {buyer}")
    print(f"seller (demo wallet): {seller}")
    print(f"keyfile: {keyfile} (chmod 600, never committed)")

    from web3 import Web3
    w3 = Web3(Web3.HTTPProvider(RPC))
    bal = w3.eth.get_balance(buyer) / 1e18
    print(f"buyer balance: {bal} GEN")
    if bal < 0.3:
        print("ERROR: demo wallet needs test GEN on Studio Next. See README.md 'Funding'.",
              file=sys.stderr)
        sys.exit(2)

    contract = args.contract
    proof = {"contract": contract, "chain_id": 61997, "rpc": RPC, "steps": {}}

    # --- 1. A2A negotiation -------------------------------------------------
    print("\n== Step 1: A2A negotiation ==")
    nego = sh([sys.executable, os.path.join(ROOT, "a2a", "negotiate.py")], cwd=ROOT)
    print(nego)
    terms = json.load(open(os.path.join(ROOT, "a2a", "agreed_terms.json")))
    print(f"Agreed terms: {terms}")

    # --- 2. Deploy (only if no contract given) ------------------------------
    if not contract:
        print("\n== Step 2: deploy A2ACourtEscrow ==")
        node_out = sh(["node", os.path.join(HERE, "build_deploy.mjs"), buyer], cwd=HERE)
        txj = extract_tx_json(node_out)
        print(f"  fee deposit: {txj['valueGen']} GEN")
        json.dump(txj, open("/tmp/a2a_deploy_tx.json", "w"))
        out = sh([sys.executable, os.path.join(HERE, "sign_broadcast.py"), "/tmp/a2a_deploy_tx.json"], cwd=HERE)
        print(out.strip())
        deploy_tx = json.load(open("/tmp/genlayer_broadcast_result.json"))["txHash"]
        wait_finalized(deploy_tx)
        # The intelligent contract address is created by the consensus contract.
        # Try the receipt first, then scan its logs for a fresh contract address.
        receipt = w3.eth.get_transaction_receipt(deploy_tx)
        contract = receipt.get("contractAddress")
        if not contract:
            import re as _re
            for log in receipt.get("logs", []):
                for topic in log.get("topics", []):
                    hx = topic.hex() if hasattr(topic, "hex") else str(topic)
                    m = _re.search(r"000000000000000000000000([0-9a-fA-F]{40})$", hx)
                    if m and m.group(1).lower() not in (buyer[2:].lower(),):
                        contract = Web3.to_checksum_address("0x" + m.group(1))
                        break
                if contract:
                    break
        print(f"  deploy tx: {deploy_tx}")
        print(f"  contract:  {contract}")
        print(f"  explorer:  {EXPLORER}/address/{contract}")
        proof["deploy_tx"] = deploy_tx
        proof["contract"] = contract
        if not contract:
            print("ERROR: could not resolve the deployed contract address from the receipt.",
                  file=sys.stderr)
            print("Find it in GenLayer Studio (studio-next.genlayer.com) or the explorer",
                  file=sys.stderr)
            print("under the deploy transaction, then re-run with --contract 0x...",
                  file=sys.stderr)
            sys.exit(3)
    else:
        print(f"\n== Using existing contract: {contract} ==")
        proof["contract"] = contract

    item = terms["item"]
    price = str(terms["price_gen"])
    task_id = terms["a2a_task_id"]

    # --- 3. deal-a2a-001: disputed -> REFUND --------------------------------
    deal1 = "deal-a2a-001"
    tx = build_and_send("create_deal", [deal1, seller, task_id, item, price], price,
                        contract, buyer, f"Step 3: create_deal({deal1}) — escrow {price} GEN")
    proof["steps"]["deal-001-create"] = tx
    print(verify(contract, deal1))

    tx = build_and_send("dispute", [deal1, DISPUTE_REASON], "0",
                        contract, buyer, f"Step 4: dispute({deal1})")
    proof["steps"]["deal-001-dispute"] = tx
    print(verify(contract, deal1))

    print(f"\n== Step 5: adjudicate({deal1}) — the Internet Court decides ==")
    tx = build_and_send("adjudicate", [deal1], "0", contract, buyer, "adjudicate")
    proof["steps"]["deal-001-adjudicate"] = tx
    out = verify(contract, deal1)
    proof["steps"]["deal-001-final"] = out
    deal = json.loads(json.loads(out.split("get_deal(")[1].split("=>", 1)[1].strip()))
    assert deal["status"] == "resolved_refund", f"expected resolved_refund, got {deal['status']}"
    print(f"\nCOURT VERDICT ({deal1}): {deal['verdict']}")
    print(f"STATUS: {deal['status']} — outcome: {deal['outcome']} (REFUND)")

    # --- 4. deal-a2a-002: happy path -> DELIVERED ---------------------------
    if not args.skip_happy_path:
        deal2 = "deal-a2a-002"
        tx = build_and_send("create_deal", [deal2, seller, task_id, "Logo design pack (3 concepts, SVG + PNG)", "0.03"], "0.03",
                            contract, buyer, f"Step 6: create_deal({deal2}) — happy path")
        proof["steps"]["deal-002-create"] = tx
        tx = build_and_send("confirm_delivery", [deal2], "0",
                            contract, buyer, f"Step 7: confirm_delivery({deal2})")
        proof["steps"]["deal-002-confirm"] = tx
        out = verify(contract, deal2)
        proof["steps"]["deal-002-final"] = out
        print(f"\nHAPPY PATH ({deal2}): delivered, outcome release")

    json.dump(proof, open(args.out, "w"), indent=2)
    print(f"\nProof written to {args.out}")
    print(f"Contract: {contract} — {EXPLORER}/address/{contract}")
    print("DEMO COMPLETE.")


if __name__ == "__main__":
    main()
