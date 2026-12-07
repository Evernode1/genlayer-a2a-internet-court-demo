"""A2A negotiation tests — real JSON-RPC between the two agents.

Starts the seller agent on a scratch port, drives the buyer through the
negotiation, and asserts the agreed terms. No wallet, no network beyond
localhost. Pure standard library (the a2a/ modules have no dependencies).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "a2a"))

from buyer_agent import BuyerAgent  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
A2A_DIR = os.path.join(HERE, "..", "..", "a2a")
SELLER_PORT = 18081
SELLER_URL = f"http://127.0.0.1:{SELLER_PORT}/"
ITEM = "10-page market-research report (English, PDF)"


def _seller_up():
    try:
        with urllib.request.urlopen(
            SELLER_URL + ".well-known/agent-card.json", timeout=2
        ) as r:
            return r.status == 200
    except Exception:
        return False


def test_agent_card_discovery():
    proc = subprocess.Popen(
        [sys.executable, os.path.join(A2A_DIR, "seller_agent.py"),
         "--port", str(SELLER_PORT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(30):
            if _seller_up():
                break
            time.sleep(0.5)
        else:
            raise AssertionError("seller agent did not start")
        buyer = BuyerAgent(SELLER_URL)
        card = buyer.fetch_agent_card()
        assert card["name"] == "SellerAgent"
        assert "market-research-report" in [s["id"] for s in card["skills"]]
        assert card["capabilities"]["streaming"] is False
    finally:
        proc.terminate()


def test_negotiation_agrees_005_gen():
    proc = subprocess.Popen(
        [sys.executable, os.path.join(A2A_DIR, "seller_agent.py"),
         "--port", str(SELLER_PORT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(30):
            if _seller_up():
                break
            time.sleep(0.5)
        else:
            raise AssertionError("seller agent did not start")
        buyer = BuyerAgent(SELLER_URL)
        terms = buyer.negotiate(ITEM, 0.05)
        transcript = terms.pop("_transcript")
        # Transcript: buyer asks, seller quotes 0.08, buyer counters 0.05,
        # seller accepts. Exact wording comes from seller_agent.py.
        assert len(transcript) == 4
        assert transcript[0] == (
            "buyer",
            f"I'd like to order: {ITEM}. What is your price?",
        )
        assert "0.08 GEN" in transcript[1][1]
        assert transcript[2] == ("buyer", "I can pay 0.05 GEN. Deal?")
        assert transcript[3][1].startswith("Deal. 0.05 GEN")
        assert terms["deal_id"] == "deal-a2a-001"
        assert terms["item"] == ITEM
        assert terms["price_gen"] == 0.05
        assert terms["deadline_days"] == 3
        assert terms["_task_state"] == "completed"
        # The task id is a UUID carried into the escrow.
        assert len(terms["a2a_task_id"]) == 36
    finally:
        proc.terminate()


def test_negotiation_below_floor_holds_at_005():
    proc = subprocess.Popen(
        [sys.executable, os.path.join(A2A_DIR, "seller_agent.py"),
         "--port", str(SELLER_PORT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(30):
            if _seller_up():
                break
            time.sleep(0.5)
        else:
            raise AssertionError("seller agent did not start")
        buyer = BuyerAgent(SELLER_URL)
        # Counter below the 0.05 GEN floor: the seller holds at 0.05 and the
        # task stays working (no agreed terms, no completion).
        task_id = "00000000-0000-0000-0000-000000000001"
        buyer.send_message(
            f"Hi, I'd like to order: {ITEM}. What is your price?", task_id
        )
        r = buyer.send_message("I can pay 0.03 GEN. Deal?", task_id)
        assert "0.05 GEN" in r["history"][-1]["parts"][0]["text"]
        task = buyer.get_task(task_id)
        assert task["status"]["state"] == "working"
        assert not task.get("artifacts")
    finally:
        proc.terminate()
