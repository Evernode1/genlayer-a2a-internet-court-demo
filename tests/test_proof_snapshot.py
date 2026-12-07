"""Snapshot integrity — the values the frontend embeds must match the
verified on-chain proof, and the site's copy must never drift from it.

Guards ONCHAIN_PROOF.json (the source of truth) and
site/src/data/proof.json (what the Next.js site renders).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEX64 = re.compile(r"^0x[0-9a-f]{64}$")


def _load_proof():
    with open(ROOT / "ONCHAIN_PROOF.json") as f:
        return json.load(f)


def test_proof_has_both_deals_with_final_states():
    proof = _load_proof()
    assert proof["contract"] == "0x71b0CB5854947F6B9374F44CDf6912Bcb372D686"
    assert proof["chain_id"] == 61997
    d1 = proof["deals"]["deal-a2a-001"]
    assert d1["status"] == "resolved_refund"
    assert d1["outcome"] == "refund"
    assert d1["amount_gen"] == "0.05"
    assert "refunded to the buyer" in d1["verdict"]
    d2 = proof["deals"]["deal-a2a-002"]
    assert d2["status"] == "delivered"
    assert d2["outcome"] == "release"
    assert d2["amount_gen"] == "0.03"


def test_proof_tx_hashes_are_well_formed():
    proof = _load_proof()
    assert HEX64.match(proof["deploy_tx"])
    for tx in proof["steps"].values():
        assert HEX64.match(tx), tx


def test_proof_a2a_task_id_is_uuid():
    proof = _load_proof()
    assert re.match(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        proof["a2a_task_id"],
    )


def test_site_proof_copy_matches_source():
    with open(ROOT / "ONCHAIN_PROOF.json") as f:
        source = json.load(f)
    with open(ROOT / "site" / "src" / "data" / "proof.json") as f:
        site_copy = json.load(f)
    assert site_copy == source
