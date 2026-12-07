"""Direct-mode tests for A2ACourtEscrow (GenLayer direct VM, no network).

Run from the repo root:
    gltest tests/direct/ -v            # via the gltest runner (recommended)
    python -m pytest tests/direct/ -v  # plain pytest also works (plugin registered)

Notes:
- genvm v0.3.0-rc* releases ship no genvm-universal.tar.xz asset, so
  gltest cannot use "latest"; sdk_version v0.2.16 is the newest 0.2.x
  release with the universal tarball. The contract's Depends header pins
  the py-genlayer runner; v0.2.16 contains that runner.
- adjudicate() calls the court's LLM through gl.nondet.exec_prompt. In
  direct mode the LLM is mocked (vm.mock_llm) so verdicts are
  deterministic: the leader proposes the mocked verdict and the
  validator re-judges the same mocked prompt and agrees.
- create_deal is payable: set direct_vm.value to the escrowed amount
  in wei before calling it, and reset to 0 afterwards.
"""
import json

import pytest

CONTRACT = "contracts/A2ACourtEscrow.py"
SDK_VERSION = "v0.2.16"
SELLER = "0x48Ea8b9288FBA66eD19F3093D5F631d5D071e676"
ITEM = "10-page market-research report (English, PDF)"
TASK_ID = "50666613-690a-46cd-ad76-5ff8eb632edf"
WEI_005 = 50_000_000_000_000_000  # 0.05 GEN
WEI_004 = 40_000_000_000_000_000  # 0.04 GEN
REFUND_VERDICT = {
    "release_funds": False,
    "reply": "The seller failed to deliver the promised report, providing no "
             "file, link, or message after payment. The funds must therefore "
             "be refunded to the buyer.",
}
RELEASE_VERDICT = {
    "release_funds": True,
    "reply": "The seller delivered the promised report as agreed; the funds "
             "are released to the seller.",
}


def _deploy(direct_deploy):
    return direct_deploy(CONTRACT, "A2A Court Escrow", sdk_version=SDK_VERSION)


def _create(direct_vm, escrow, deal_id="deal-test-001", amount="0.05", value=WEI_005):
    direct_vm.value = value
    try:
        escrow.create_deal(deal_id, SELLER, TASK_ID, ITEM, amount)
    finally:
        direct_vm.value = 0


def _dispute(escrow, deal_id="deal-test-001"):
    escrow.dispute(
        deal_id,
        "The seller never sent the report. No file, no link, no message.",
    )


# --- create_deal -----------------------------------------------------------

def test_create_deal_happy_path(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    assert escrow.get_status("deal-test-001") == "created"
    deal = json.loads(escrow.get_deal("deal-test-001"))
    assert deal["buyer"].lower() == ("0x" + direct_alice.hex()).lower()
    assert deal["seller"] == SELLER
    assert deal["a2a_task_id"] == TASK_ID
    assert deal["item"] == ITEM
    assert deal["amount"] == "0.05"
    assert deal["status"] == "created"
    assert deal["dispute_reason"] == ""
    assert deal["verdict"] == ""
    assert deal["outcome"] == ""


def test_create_deal_wrong_amount_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    with pytest.raises(Exception, match="EXPECTED"):
        _create(direct_vm, escrow, amount="0.05", value=WEI_004)


def test_create_deal_zero_value_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    with pytest.raises(Exception, match="EXPECTED"):
        _create(direct_vm, escrow, value=0)


def test_create_deal_duplicate_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    with pytest.raises(Exception, match="EXPECTED"):
        _create(direct_vm, escrow)


def test_create_deal_bad_id_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    with pytest.raises(Exception, match="EXPECTED"):
        _create(direct_vm, escrow, deal_id="bad id with spaces!")


def test_create_deal_oversized_item_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.create_deal("deal-test-001", SELLER, TASK_ID, "x" * 1001, "0.05")


# --- confirm_delivery ------------------------------------------------------

def test_confirm_delivery_by_buyer(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    escrow.confirm_delivery("deal-test-001")
    assert escrow.get_status("deal-test-001") == "delivered"
    deal = json.loads(escrow.get_deal("deal-test-001"))
    assert deal["outcome"] == "release"


def test_confirm_delivery_by_non_buyer_reverts(direct_vm, direct_deploy, direct_alice, direct_bob):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    direct_vm.sender = direct_bob
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.confirm_delivery("deal-test-001")


def test_confirm_delivery_after_dispute_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    _dispute(escrow)
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.confirm_delivery("deal-test-001")


# --- dispute ----------------------------------------------------------------

def test_dispute_by_non_buyer_reverts(direct_vm, direct_deploy, direct_alice, direct_bob):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    direct_vm.sender = direct_bob
    with pytest.raises(Exception, match="EXPECTED"):
        _dispute(escrow)


def test_dispute_empty_reason_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.dispute("deal-test-001", "   ")


# --- adjudicate ---------------------------------------------------------------

def test_adjudicate_before_dispute_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.adjudicate("deal-test-001")


def test_adjudicate_refund(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    _dispute(escrow)
    direct_vm.mock_llm(".*", json.dumps(REFUND_VERDICT))
    escrow.adjudicate("deal-test-001")
    assert escrow.get_status("deal-test-001") == "resolved_refund"
    deal = json.loads(escrow.get_deal("deal-test-001"))
    assert deal["outcome"] == "refund"
    assert deal["verdict"] == REFUND_VERDICT["reply"]


def test_adjudicate_release(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    _dispute(escrow)
    direct_vm.mock_llm(".*", json.dumps(RELEASE_VERDICT))
    escrow.adjudicate("deal-test-001")
    assert escrow.get_status("deal-test-001") == "resolved_release"
    deal = json.loads(escrow.get_deal("deal-test-001"))
    assert deal["outcome"] == "release"
    assert deal["verdict"] == RELEASE_VERDICT["reply"]


def test_adjudicate_twice_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    _create(direct_vm, escrow)
    _dispute(escrow)
    direct_vm.mock_llm(".*", json.dumps(REFUND_VERDICT))
    escrow.adjudicate("deal-test-001")
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.adjudicate("deal-test-001")


def test_adjudicate_unknown_deal_reverts(direct_vm, direct_deploy, direct_alice):
    escrow = _deploy(direct_deploy)
    direct_vm.sender = direct_alice
    with pytest.raises(Exception, match="EXPECTED"):
        escrow.adjudicate("deal-no-such-deal")


# --- views --------------------------------------------------------------------

def test_get_status_unknown_deal_returns_empty(direct_vm, direct_deploy):
    escrow = _deploy(direct_deploy)
    assert escrow.get_status("deal-no-such-deal") == ""


def test_get_deal_unknown_returns_empty(direct_vm, direct_deploy):
    escrow = _deploy(direct_deploy)
    assert escrow.get_deal("deal-no-such-deal") == ""
