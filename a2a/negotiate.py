"""negotiate.py — run the A2A negotiation and save the agreed terms.

Starts the seller agent (if not already running), drives the buyer through
the negotiation, prints the transcript, and writes the agreed terms to
a2a/agreed_terms.json (consumed by scripts/run_demo.py).

Usage:
  python3 negotiate.py [--seller-url http://127.0.0.1:8081/] [--out agreed_terms.json]
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buyer_agent import BuyerAgent  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ITEM = "10-page market-research report (English, PDF)"
OFFER_GEN = 0.05


def seller_up(url: str) -> bool:
    try:
        with urllib.request.urlopen(url + ".well-known/agent-card.json", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seller-url", default="http://127.0.0.1:8081/")
    parser.add_argument("--out", default=os.path.join(HERE, "agreed_terms.json"))
    args = parser.parse_args()

    proc = None
    if not seller_up(args.seller_url):
        print("Starting seller agent...")
        proc = subprocess.Popen([sys.executable, os.path.join(HERE, "seller_agent.py")],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(30):
            if seller_up(args.seller_url):
                break
            time.sleep(0.5)
        else:
            print("ERROR: seller agent did not start", file=sys.stderr)
            proc.terminate()
            sys.exit(1)

    try:
        buyer = BuyerAgent(args.seller_url)
        card = buyer.fetch_agent_card()
        print(f"Discovered seller: {card['name']} — {card['description']}")
        terms = buyer.negotiate(ITEM, OFFER_GEN)
        transcript = terms.pop("_transcript")
        print("\n--- A2A negotiation transcript ---")
        for role, text in transcript:
            print(f"[{role.upper():6}] {text}")
        print("--- end transcript ---\n")
        print(f"Agreed terms: deal_id={terms['deal_id']} item={terms['item']!r} "
              f"price={terms['price_gen']} GEN deadline={terms['deadline_days']} days "
              f"a2a_task_id={terms['a2a_task_id']}")
        with open(args.out, "w") as f:
            json.dump(terms, f, indent=2)
        print(f"Wrote {args.out}")
    finally:
        if proc is not None:
            proc.terminate()


if __name__ == "__main__":
    main()
