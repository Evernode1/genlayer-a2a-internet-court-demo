"""Buyer agent — A2A JSON-RPC client (standard library only).

Discovers the seller via its agent card, then drives the negotiation:
  1. asks for a 10-page market-research report
  2. counters the seller's 0.08 GEN quote with 0.05 GEN
  3. accepts the agreed terms and returns them as a dict

Used by negotiate.py. Also runnable standalone:
  python3 buyer_agent.py [--seller-url http://127.0.0.1:8081/]
"""
import argparse
import json
import urllib.request
import uuid


class BuyerAgent:
    def __init__(self, seller_url: str):
        self.seller_url = seller_url.rstrip("/") + "/"
        self._rpc_id = 0

    def fetch_agent_card(self) -> dict:
        with urllib.request.urlopen(self.seller_url + ".well-known/agent-card.json", timeout=10) as r:
            return json.loads(r.read())

    def _rpc(self, method: str, params: dict):
        self._rpc_id += 1
        payload = json.dumps({"jsonrpc": "2.0", "id": self._rpc_id, "method": method, "params": params}).encode()
        req = urllib.request.Request(self.seller_url, data=payload,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read())
        if "error" in resp:
            raise RuntimeError(f"A2A error: {resp['error']}")
        return resp["result"]

    def send_message(self, text: str, task_id: str = None, context_id: str = None):
        message = {"kind": "message", "role": "user", "messageId": str(uuid.uuid4()),
                   "parts": [{"kind": "text", "text": text}]}
        params = {"message": message}
        if task_id:
            params["taskId"] = task_id
        if context_id:
            params["contextId"] = context_id
        return self._rpc("message/send", params)

    def get_task(self, task_id: str):
        return self._rpc("tasks/get", {"id": task_id})

    def negotiate(self, item: str, opening_offer_gen: float) -> dict:
        """Run the full negotiation. Returns the agreed-terms dict."""
        task_id = str(uuid.uuid4())
        context_id = str(uuid.uuid4())
        transcript = []

        r1 = self.send_message(f"Hi, I'd like to order: {item}. What is your price?", task_id, context_id)
        transcript.append(("buyer", f"I'd like to order: {item}. What is your price?"))
        transcript.append(("seller", r1["history"][-1]["parts"][0]["text"]))

        r2 = self.send_message(f"That is above my budget. I can pay {opening_offer_gen} GEN. Deal?",
                               task_id, context_id)
        transcript.append(("buyer", f"I can pay {opening_offer_gen} GEN. Deal?"))
        transcript.append(("seller", r2["history"][-1]["parts"][0]["text"]))

        task = self.get_task(task_id)
        if task["status"]["state"] != "completed" or not task.get("artifacts"):
            raise RuntimeError(f"Negotiation did not complete: state={task['status']['state']}")
        terms = json.loads(task["artifacts"][0]["parts"][0]["text"])
        terms["_transcript"] = transcript
        terms["_task_state"] = task["status"]["state"]
        return terms


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seller-url", default="http://127.0.0.1:8081/")
    args = parser.parse_args()
    buyer = BuyerAgent(args.seller_url)
    card = buyer.fetch_agent_card()
    print(f"Discovered seller agent card: {card['name']} — {card['description']}")
    terms = buyer.negotiate("a 10-page market-research report (English, PDF)", 0.05)
    print(json.dumps(terms, indent=2))


if __name__ == "__main__":
    main()
