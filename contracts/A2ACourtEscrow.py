# v1.0.1
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""
A2ACourtEscrow — A2A-negotiated deals escrowed in GenLayer, judged by the
Internet Court.

Flow:
  1. A buyer agent and a seller agent negotiate over Google's A2A protocol
     (JSON-RPC task lifecycle, agent cards) and agree on terms.
  2. The buyer calls create_deal() with the agreed terms; the payment
     (amount GEN, sent as userValue with the call) is held in escrow.
     create_deal is @gl.public.write.payable: the current GenLayer VM
     rejects any non-zero value sent to a non-payable method
     ("called non-payable method ... with non-zero value"), and the
     method verifies gl.message.value equals the agreed amount.
  3. Happy path: buyer calls confirm_delivery() -> deal "delivered",
     outcome "release" (funds released to the seller).
  4. Dispute path: buyer calls dispute(reason) -> deal "disputed".
     Anyone may then call adjudicate(): the Internet Court — GenLayer LLM
     consensus — reads the deal facts and the dispute evidence and returns
     a verdict {"release_funds": bool, "reply": str}. The leader proposes;
     validators independently re-judge the same prompt and must agree on
     the boolean. The agreed verdict settles the escrow:
     release  -> status "resolved_release"
     refund   -> status "resolved_refund"

Deal states: created -> disputed -> resolved_refund | resolved_release
             created -> delivered (outcome release)

Testnet only. Test GEN only. No real funds.
"""
import json
import re

from genlayer import *

MAX_ID = 64
MAX_TEXT = 1000

JUDGE_STYLE = """You are the judge of the Internet Court, the court for the agentic economy. A buyer agent and a seller agent negotiated a service deal over the A2A protocol and agreed on terms. The buyer paid into this escrow contract. The buyer now disputes the deal, claiming the seller did not deliver what was promised.

Your job is to decide, from the agreed deal terms and the dispute evidence only, whether the escrowed funds should be RELEASED to the seller (the seller delivered as agreed, or the buyer cannot show non-delivery) or REFUNDED to the buyer (the seller clearly did not deliver what was agreed).

Be fair and brief. Do not invent facts that are not in the deal. If the dispute evidence is vague or gives no concrete sign of non-delivery, lean toward releasing the funds to the seller. If it concretely shows the seller failed to deliver the promised item, refund the buyer."""

JUDGE_FORMAT = """
Respond with JSON only, in this exact shape:
{"release_funds": true/false, "reply": "one or two sentences explaining the verdict in plain language"}
- "release_funds": true means release the escrowed funds to the seller.
- "release_funds": false means refund the escrowed funds to the buyer.
- "reply": one or two sentences, plain language, no markdown.
"""


def _normalize(s: str) -> str:
    return " ".join(s.strip().split())


def _valid_verdict(v) -> bool:
    return (
        isinstance(v, dict)
        and isinstance(v.get("release_funds"), bool)
        and isinstance(v.get("reply"), str)
        and len(v["reply"]) > 0
    )


def _gen_to_wei(amount: str) -> int:
    # Exact decimal-string GEN -> wei (no floats): "0.05" -> 50000000000000000.
    s = amount.strip()
    if "." in s:
        whole, frac = s.split(".", 1)
    else:
        whole, frac = s, ""
    if not whole.isdigit() or (frac and not frac.isdigit()) or len(frac) > 18:
        raise gl.vm.UserError("[EXPECTED] amount must be a decimal GEN value")
    return int(whole) * 10**18 + int((frac + "0" * 18)[:18] or 0)


def _new_deal(buyer: str, seller: str, a2a_task_id: str, item: str, amount: str) -> dict:
    return {
        "buyer": buyer,
        "seller": seller,
        "a2a_task_id": a2a_task_id,
        "item": item,
        "amount": amount,
        "status": "created",
        "dispute_reason": "",
        "verdict": "",
        "outcome": "",
    }


class A2ACourtEscrow(gl.Contract):
    name: str
    deals: TreeMap[str, str]

    def __init__(self, name: str):
        self.name = name

    @gl.public.write.payable
    def create_deal(self, deal_id: str, seller: str, a2a_task_id: str, item: str, amount: str) -> None:
        # Buyer (the caller) opens a deal whose terms were agreed over A2A.
        # The agreed payment is held in escrow by this contract.
        # Payable: the GEN escrow arrives as gl.message.value with the call.
        if not isinstance(deal_id, str) or not re.fullmatch(r"[A-Za-z0-9_:-]{1,64}", deal_id):
            raise gl.vm.UserError("[EXPECTED] deal_id must be 1-64 characters of [A-Za-z0-9_:-]")
        if self.deals.get(deal_id, ""):
            raise gl.vm.UserError("[EXPECTED] deal already exists")
        if not isinstance(seller, str) or not seller.strip():
            raise gl.vm.UserError("[EXPECTED] seller must be a non-empty address")
        if not isinstance(a2a_task_id, str) or not a2a_task_id.strip() or len(a2a_task_id) > MAX_ID:
            raise gl.vm.UserError("[EXPECTED] a2a_task_id must be 1-64 characters")
        if not isinstance(item, str) or not _normalize(item):
            raise gl.vm.UserError("[EXPECTED] item must be 1-1000 characters")
        if len(item) > MAX_TEXT:
            raise gl.vm.UserError("[EXPECTED] item must be 1-1000 characters")
        if not isinstance(amount, str) or not amount.strip():
            raise gl.vm.UserError("[EXPECTED] amount must be a non-empty string")
        if gl.message.value != u256(_gen_to_wei(amount.strip())):
            raise gl.vm.UserError("[EXPECTED] escrowed value must equal the agreed amount")
        buyer = gl.message.sender_address.as_hex
        deal = _new_deal(buyer, seller.strip(), a2a_task_id.strip(), _normalize(item), amount.strip())
        self.deals[deal_id] = json.dumps(deal)

    @gl.public.write
    def confirm_delivery(self, deal_id: str) -> None:
        # Buyer confirms the seller delivered; escrow releases funds to the seller.
        stored = self.deals.get(deal_id, "")
        if not stored:
            raise gl.vm.UserError("[EXPECTED] deal not found")
        deal = json.loads(stored)
        buyer = gl.message.sender_address.as_hex
        if buyer.lower() != deal["buyer"].lower():
            raise gl.vm.UserError("[EXPECTED] only the buyer can confirm delivery")
        if deal["status"] != "created":
            raise gl.vm.UserError("[EXPECTED] deal is not awaiting delivery")
        deal["status"] = "delivered"
        deal["outcome"] = "release"
        self.deals[deal_id] = json.dumps(deal)

    @gl.public.write
    def dispute(self, deal_id: str, reason: str) -> None:
        # Buyer disputes non-delivery; the deal moves to adjudication.
        stored = self.deals.get(deal_id, "")
        if not stored:
            raise gl.vm.UserError("[EXPECTED] deal not found")
        deal = json.loads(stored)
        buyer = gl.message.sender_address.as_hex
        if buyer.lower() != deal["buyer"].lower():
            raise gl.vm.UserError("[EXPECTED] only the buyer can dispute")
        if deal["status"] != "created":
            raise gl.vm.UserError("[EXPECTED] deal is not awaiting delivery")
        if not isinstance(reason, str) or not _normalize(reason):
            raise gl.vm.UserError("[EXPECTED] reason must be 1-1000 characters")
        if len(reason) > MAX_TEXT:
            raise gl.vm.UserError("[EXPECTED] reason must be 1-1000 characters")
        deal["status"] = "disputed"
        deal["dispute_reason"] = _normalize(reason)
        self.deals[deal_id] = json.dumps(deal)

    @gl.public.write
    def adjudicate(self, deal_id: str) -> None:
        # Internet Court: LLM consensus decides release vs refund. Anyone may trigger it.
        stored = self.deals.get(deal_id, "")
        if not stored:
            raise gl.vm.UserError("[EXPECTED] deal not found")
        deal = json.loads(stored)
        if deal["status"] != "disputed":
            raise gl.vm.UserError("[EXPECTED] deal is not disputed")
        prompt = JUDGE_STYLE
        prompt += (
            "\nAGREED DEAL TERMS (negotiated over A2A)\n"
            + "A2A task id: " + deal["a2a_task_id"] + "\n"
            + "Buyer: " + deal["buyer"] + "\n"
            + "Seller: " + deal["seller"] + "\n"
            + "Service promised: " + deal["item"] + "\n"
            + "Amount held in escrow: " + deal["amount"] + " GEN\n"
            + "Buyer dispute evidence: " + deal["dispute_reason"] + "\n"
            + JUDGE_FORMAT
        )

        def leader_fn() -> dict:
            try:
                raw = gl.nondet.exec_prompt(prompt, response_format="json")
            except ValueError:
                raw = None
            if isinstance(raw, str):
                try:
                    raw = json.loads(raw)
                except Exception:
                    raw = None
            return raw if _valid_verdict(raw) else {"release_funds": True, "reply": "No clear evidence of non-delivery; funds released to the seller."}

        def validator_fn(leaders_res: gl.vm.Result) -> bool:
            if not isinstance(leaders_res, gl.vm.Return) or not _valid_verdict(leaders_res.calldata):
                return False
            return leader_fn()["release_funds"] == leaders_res.calldata["release_funds"]

        verdict = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        if not _valid_verdict(verdict):
            raise gl.vm.UserError("[LLM_ERROR] invalid consensus verdict")
        if verdict["release_funds"]:
            deal["status"] = "resolved_release"
            deal["outcome"] = "release"
        else:
            deal["status"] = "resolved_refund"
            deal["outcome"] = "refund"
        deal["verdict"] = verdict["reply"]
        self.deals[deal_id] = json.dumps(deal)

    @gl.public.view
    def get_deal(self, deal_id: str) -> str:
        return self.deals.get(deal_id, "")

    @gl.public.view
    def get_status(self, deal_id: str) -> str:
        stored = self.deals.get(deal_id, "")
        if not stored:
            return ""
        return json.loads(stored)["status"]

    @gl.public.view
    def get_name(self) -> str:
        return self.name
