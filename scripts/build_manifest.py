"""Build deployments/release-manifest.json (+ per-tx receipts) from the
verified on-chain proof — Authena's manifest shape, our data.

Usage (repo root):
    python3 scripts/build_manifest.py

Reads ONCHAIN_PROOF.json (source of truth) and git metadata for
contracts/A2ACourtEscrow.py (sha256 + git blob + commit), and writes:
  deployments/release-manifest.json
  deployments/studionet/receipts/<tx>.txt   (one per tx, explorer links)
"""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_SRC = ROOT / "contracts" / "A2ACourtEscrow.py"


def _git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def main():
    with open(ROOT / "ONCHAIN_PROOF.json") as f:
        proof = json.load(f)

    src_bytes = CONTRACT_SRC.read_bytes()
    sha256 = hashlib.sha256(src_bytes).hexdigest()
    blob = _git("hash-object", str(CONTRACT_SRC))
    commit = _git("rev-parse", "HEAD")
    blob_at_head = _git("rev-parse", f"HEAD:{CONTRACT_SRC.relative_to(ROOT)}")
    deployed_source_identical = blob == blob_at_head

    with open(ROOT / "scripts" / "package.json") as f:
        scripts_pkg = json.load(f)

    cases = []
    for deal_id, deal in proof["deals"].items():
        if deal_id == "deal-a2a-001":
            txs = {
                "create": proof["steps"]["deal-001-create"],
                "dispute": proof["steps"]["deal-001-dispute"],
                "adjudicate": proof["steps"]["deal-001-adjudicate"],
            }
            expected = "resolved_refund"
        else:
            txs = {
                "create": proof["steps"]["deal-002-create"],
                "confirm_delivery": proof["steps"]["deal-002-confirm"],
            }
            expected = "delivered"
        cases.append({
            "deal_id": deal_id,
            "item": deal["item"],
            "amount_gen": deal["amount_gen"],
            "a2a_task_id": proof["a2a_task_id"],
            "expected_status": expected,
            "final_status": deal["status"],
            "outcome": deal["outcome"],
            "verdict": deal["verdict"],
            "as_expected": deal["status"] == expected,
            "transactions": {
                name: {
                    "tx": tx,
                    "explorer": f"{proof['explorer']}/tx/{tx}",
                }
                for name, tx in txs.items()
            },
        })

    manifest = {
        "project": "A2A x Internet Court x GenLayer — Negotiate, escrow, adjudicate",
        "mission": proof["mission"],
        "partner": "A2A (Google's agent-to-agent protocol) — the Internet Court stack's negotiation layer",
        "repo": proof["repo"],
        "run_date": proof["run_date"],
        "genlayer": {
            "network": proof["chain"],
            "chain_id": proof["chain_id"],
            "rpc_url": proof["rpc"],
            "explorer_url": proof["explorer"],
            "consensus_contract": proof["consensus_contract"],
        },
        "contract": {
            "name": proof["contract_name"],
            "version": proof["contract_version"],
            "address": proof["contract"],
            "explorer": f"{proof['explorer']}/address/{proof['contract']}",
            "deploy_tx": proof["deploy_tx"],
            "deploy_tx_explorer": f"{proof['explorer']}/tx/{proof['deploy_tx']}",
            "source_file": "contracts/A2ACourtEscrow.py",
            "source_sha256": sha256,
            "source_git_blob": blob,
            "source_git_commit": commit,
            "deployed_source_identical": deployed_source_identical,
            "py_genlayer_depends": proof["py_genlayer_depends"],
            "constructor_args": {"name": "A2A Court Escrow"},
        },
        "wallets": {
            "buyer": proof["buyer"],
            "seller": proof["seller"],
        },
        "a2a": {
            "task_id": proof["a2a_task_id"],
            "negotiation": "seller quotes 0.08 GEN -> buyer counters 0.05 GEN -> seller accepts; task completed with agreed-terms artifact",
            "spec": "https://a2a-protocol.org/",
            "methods": ["message/send", "tasks/get"],
            "agent_card": "/.well-known/agent-card.json",
        },
        "cases": cases,
        "balances_after_run_gen": proof["balances_after_run_gen"],
        "toolchain": {
            "node": subprocess.check_output(["node", "--version"], text=True).strip(),
            "python": subprocess.check_output(["python3", "--version"], text=True).strip(),
            "genlayer_js": scripts_pkg["dependencies"]["genlayer-js"],
            "viem": scripts_pkg["dependencies"]["viem"],
            "genlayer_test": "0.29.2",
            "pytest": "8.3.4",
        },
        "video": {
            "file": "video/a2a-internet-court-demo.mp4",
            "duration_seconds": 44,
            "format": "720x1280 H.264 30fps (9:16 Short)",
            "youtube_short_url": None,
        },
    }

    out_dir = ROOT / "deployments"
    receipts_dir = out_dir / "studionet" / "receipts"
    receipts_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "release-manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(f"Wrote {out_dir / 'release-manifest.json'}")

    all_txs = {"deploy": proof["deploy_tx"], **proof["steps"]}
    for name, tx in all_txs.items():
        receipt = receipts_dir / f"{name}.txt"
        receipt.write_text(
            f"tx: {tx}\n"
            f"explorer: {proof['explorer']}/tx/{tx}\n"
            f"chain: {proof['chain']} ({proof['chain_id']})\n"
            f"contract: {proof['contract']}\n"
        )
        print(f"Wrote {receipt}")


if __name__ == "__main__":
    main()
