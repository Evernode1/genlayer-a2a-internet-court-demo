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
# studio-dev is the same Studio Next environment under its canonical name;
# the two hosts front different nodes, and one node can lag on a fresh tx
# ("Transaction ... not found") while the other already serves it.
RPC_FALLBACK = "https://studio-dev.genlayer.com/api"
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


def wait_finalized(txhash: str, timeout_s: int = 900):
    """Wait until the tx reaches consensus status FINALIZED on Studio Next.

    NOTE: eth_getTransactionReceipt returns a receipt with status 1 almost
    immediately, even for txs that later FINISH_WITH_ERROR — it is NOT
    finality. The real state is eth_getTransactionByHash: status goes
    PENDING -> ACCEPTED -> FINALIZED, and txExecutionResultName is
    FINISHED_WITH_RETURN on success, FINISHED_WITH_ERROR on a VM error.
    """
    from web3 import Web3
    print(f"  waiting for {txhash} to finalize ...")
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            # Fresh provider per poll, trying both RPC hosts: a stale
            # keep-alive session has wedged this loop before, and one
            # Studio Next node can lag on a fresh tx ("not found") while
            # the other already serves it (seen 2026-12-07).
            tx = None
            last_err = None
            for rpc_url in (RPC, RPC_FALLBACK):
                try:
                    w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))
                    tx = w3.manager.request_blocking("eth_getTransactionByHash", [txhash])
                    break
                except Exception as e:
                    last_err = e
                    continue
            if tx is None:
                raise last_err
            status = tx.get("status")
            exec_name = tx.get("txExecutionResultName")
            print(f"  poll: status={status} exec={exec_name}")
            if status == "FINALIZED":
                if exec_name == "FINISHED_WITH_RETURN":
                    print(f"  FINALIZED, execution: {exec_name}")
                    return tx
                raise RuntimeError(
                    f"tx {txhash} FINALIZED with execution error: {exec_name} "
                    f"(see consensus_data in eth_getTransactionByHash for the VM stderr)"
                )
        except RuntimeError:
            raise
        except Exception as e:
            print(f"  poll error ({type(e).__name__}): {str(e)[:200]}")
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
    parser.add_argument("--resume", action="store_true",
                        help="Resume after deal-a2a-001 create_deal already finalized "
                             "on-chain: reuse a2a/agreed_terms.json, skip negotiation "
                             "and create_deal, verify status 'created', continue at dispute. "
                             "Requires --contract.")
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
    w3 = Web3(Web3.HTTPProvider(RPC, request_kwargs={"timeout": 30}))
    bal = w3.eth.get_balance(buyer) / 1e18
    print(f"buyer balance: {bal} GEN")
    if bal < 0.3:
        print("ERROR: demo wallet needs test GEN on Studio Next. See README.md 'Funding'.",
              file=sys.stderr)
        sys.exit(2)

    contract = args.contract
    proof = {"contract": contract, "chain_id": 61997, "rpc": RPC, "steps": {}}

    # --- 1. A2A negotiation -------------------------------------------------
    if args.resume:
        if not contract:
            print("ERROR: --resume requires --contract 0x...", file=sys.stderr)
            sys.exit(2)
        print("\n== Step 1: A2A negotiation (resumed — reusing a2a/agreed_terms.json) ==")
        terms = json.load(open(os.path.join(ROOT, "a2a", "agreed_terms.json")))
        print(f"Agreed terms: {terms}")
    else:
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
        # GenLayer receipts carry no contractAddress (and blockNumber 0); the
        # address lives in the raw tx: eth_getTransactionByHash ->
        # data.contract_address (== recipient / to_address).
        receipt = w3.eth.get_transaction_receipt(deploy_tx)
        contract = receipt.get("contractAddress")
        if not contract:
            # Try both RPC hosts: one node can lag on the fresh tx.
            raw = None
            for rpc_url in (RPC, RPC_FALLBACK):
                try:
                    w3b = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))
                    raw = w3b.manager.request_blocking("eth_getTransactionByHash", [deploy_tx])
                    break
                except Exception:
                    continue
            result = raw.get("result", raw) if isinstance(raw, dict) else raw
            if isinstance(result, dict):
                data = result.get("data") or {}
                contract = data.get("contract_address") or result.get("recipient") \
                    or result.get("to_address")
        if contract:
            contract = Web3.to_checksum_address(contract)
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
        if args.resume:
            # Deploy tx of this contract (finalized in the run that deployed it).
            proof["deploy_tx"] = "0xacde5553523922d2ee0e16c4284d3904cc6c2089f70923ccb2de3e267a0ec86b"

    item = terms["item"]
    price = str(terms["price_gen"])
    task_id = terms["a2a_task_id"]

    # --- 3. deal-a2a-001: disputed -> REFUND --------------------------------
    deal1 = "deal-a2a-001"
    if args.resume:
        # create_deal already finalized in a previous run; confirm on-chain
        # state instead of re-creating (the contract rejects duplicates).
        out = verify(contract, deal1)
        deal = json.loads(json.loads(out.split("get_deal(")[1].split("=>", 1)[1].strip()))
        assert deal["status"] == "created", f"resume expects status 'created', got {deal['status']}"
        print(f"Resumed: {deal1} already on-chain, status 'created' — continuing at dispute.")
        proof["steps"]["deal-001-create"] = "0xc8de2093de17b60b615baed912f4e62bf9660cfd272297e84925b6d03993c052 (prior run)"
    else:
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
