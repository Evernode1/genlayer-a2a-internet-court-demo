"""Seller agent — a minimal A2A (Agent-to-Agent) JSON-RPC server.

Implements the parts of Google's A2A protocol this demo needs, using only
the Python standard library (no a2a-sdk dependency, so it runs anywhere):

  GET  /.well-known/agent-card.json   — the agent card (discovery)
  POST /                              — JSON-RPC 2.0
       message/send                   — send a message to a task
       tasks/get                      — read a task's state

Negotiation behaviour (deterministic, scripted):
  * Buyer asks for a 10-page market-research report -> seller quotes 0.08 GEN.
  * Buyer counters 0.05 GEN -> seller accepts (floor price is 0.05 GEN).
  * Any other counter below 0.05 GEN -> seller holds at 0.05 GEN.
  * On acceptance the task completes and carries the agreed terms as an
    artifact, which the buyer then escrows on GenLayer.

Run:  python3 seller_agent.py [--port 8081]
"""
import argparse
import json
import re
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
DEFAULT_PORT = 8081

ITEM = "10-page market-research report (English, PDF)"
ASK_PRICE_GEN = 0.08
FLOOR_PRICE_GEN = 0.05

AGENT_CARD = {
    "name": "SellerAgent",
    "description": "Sells custom market-research reports. Negotiates price over A2A, then delivers the report.",
    "url": f"http://{HOST}:{DEFAULT_PORT}/",
    "version": "1.0.0",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "defaultInputModes": ["text/plain"],
    "defaultOutputModes": ["text/plain"],
    "skills": [
        {
            "id": "market-research-report",
            "name": "Market research report",
            "description": "A 10-page market-research report on a topic of the buyer's choice, delivered as a PDF.",
            "tags": ["research", "report", "market"],
            "examples": ["Write a 10-page market-research report on the EV charging market."],
        }
    ],
}

# task_id -> task dict (in-memory; a demo, not a database)
TASKS = {}


def _price_in(text: str):
    m = re.search(r"(\d+(?:\.\d+)?)\s*GEN", text, re.IGNORECASE)
    return float(m.group(1)) if m else None


def _text_part(message: dict) -> str:
    for part in message.get("parts", []):
        if part.get("kind") == "text":
            return part.get("text", "")
    return ""


def _reply(task: dict, text: str, state: str, terms=None):
    msg = {
        "kind": "message",
        "role": "agent",
        "messageId": str(uuid.uuid4()),
        "parts": [{"kind": "text", "text": text}],
    }
    task["history"].append(msg)
    task["status"]["state"] = state
    if terms is not None:
        task["artifacts"] = [
            {
                "artifactId": "agreed-terms",
                "name": "agreed-terms.json",
                "parts": [{"kind": "text", "text": json.dumps(terms, indent=2)}],
            }
        ]
    return {"id": task["id"], "contextId": task["contextId"], "status": task["status"],
            "artifacts": task.get("artifacts", []), "history": task["history"]}


def handle_message_send(params: dict):
    message = params.get("message", {})
    text = _text_part(message)
    task_id = params.get("taskId") or message.get("taskId") or str(uuid.uuid4())
    context_id = params.get("contextId") or str(uuid.uuid4())
    task = TASKS.get(task_id)
    if task is None:
        task = {"id": task_id, "contextId": context_id, "status": {"state": "submitted"},
                "history": [], "artifacts": []}
        TASKS[task_id] = task
    task["history"].append(message)
    offered = _price_in(text)
    stage = task.get("stage", "quote")

    if stage == "quote":
        task["stage"] = "counter"
        return _reply(task,
                      f"I can write that {ITEM}. My price is {ASK_PRICE_GEN} GEN, "
                      f"delivery within 3 days. What do you say?",
                      "working")
    if stage == "counter":
        if offered is not None and offered >= FLOOR_PRICE_GEN:
            task["stage"] = "agreed"
            terms = {"deal_id": "deal-a2a-001", "item": ITEM,
                     "price_gen": offered, "deadline_days": 3,
                     "a2a_task_id": task_id}
            return _reply(task,
                          f"Deal. {offered} GEN for the {ITEM}, delivery within 3 days. "
                          f"Agreed terms attached — please escrow the payment.",
                          "completed", terms)
        task["stage"] = "counter"
        return _reply(task,
                      f"My floor is {FLOOR_PRICE_GEN} GEN for a 10-page report. "
                      f"I can do {FLOOR_PRICE_GEN} GEN — take it or leave it.",
                      "working")
    return _reply(task, "The terms are already agreed — see the attached agreed-terms artifact.",
                  "completed", json.loads(task["artifacts"][0]["parts"][0]["text"]) if task.get("artifacts") else None)


def handle_tasks_get(params: dict):
    task = TASKS.get(params.get("id", ""))
    if task is None:
        return None
    return {"id": task["id"], "contextId": task["contextId"], "status": task["status"],
            "artifacts": task.get("artifacts", []), "history": task["history"]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/.well-known/agent-card.json":
            self._send_json(AGENT_CARD)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        method = body.get("method")
        params = body.get("params", {})
        req_id = body.get("id")
        result, error = None, None
        if method == "message/send":
            result = handle_message_send(params)
        elif method == "tasks/get":
            result = handle_tasks_get(params)
            if result is None:
                error = {"code": -32002, "message": "Task not found"}
        else:
            error = {"code": -32601, "message": f"Method not found: {method}"}
        payload = {"jsonrpc": "2.0", "id": req_id}
        if error:
            payload["error"] = error
        else:
            payload["result"] = result
        self._send_json(payload)

    def _send_json(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()
    AGENT_CARD["url"] = f"http://{HOST}:{args.port}/"
    server = ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"SellerAgent listening on http://{HOST}:{args.port}/")
    print(f"Agent card: http://{HOST}:{args.port}/.well-known/agent-card.json")
    server.serve_forever()


if __name__ == "__main__":
    main()
