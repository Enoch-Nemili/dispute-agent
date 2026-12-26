"""The bank's rules and the guarded tool layer."""

from __future__ import annotations

import pytest

from dispute_agent.bank import NotFound, PolicyError


def test_ownership_hides_other_customers(bank):
    assert bank.transaction("C100", "T1001")["merchant"] == "StreamMax"
    with pytest.raises(NotFound):
        bank.transaction("C100", "T2001")  # Daniel's charge
    with pytest.raises(NotFound):
        bank.card("C100", "7310")
    with pytest.raises(NotFound):
        bank.case("C200", "D-500")
    assert all(t["account"] == "A1001" for t in bank.list_transactions("C100", days=365))


@pytest.mark.parametrize(
    "txn,ok,why",
    [
        ("T1001", True, "eligible"),
        ("T1006", False, "within 60 days"),
        ("T1007", False, "pending"),
        ("T1010", False, "refund"),
        ("T1008", False, "D-500"),
    ],
)
def test_eligibility_reasons(bank, txn, ok, why):
    eligible, reason = bank.eligibility("C100", txn)
    assert eligible is ok and why in reason


def test_list_filters_by_merchant_and_window(bank):
    rows = bank.list_transactions("C100", merchant="quickride")
    assert [r["id"] for r in rows] == ["T1004", "T1005"] or sorted(r["id"] for r in rows) == ["T1004", "T1005"]
    assert all(r["id"] != "T1006" for r in bank.list_transactions("C100", days=60))
    assert any(r["id"] == "T1006" for r in bank.list_transactions("C100", days=200))


def test_disputes_are_idempotent_and_policy_checked(bank):
    first = bank.open_dispute("C100", "T1001", "not mine")
    again = bank.open_dispute("C100", "T1001", "still not mine")
    assert first["already_existed"] is False and again["already_existed"] is True
    assert again["case_id"] == first["case_id"]
    assert bank.open_dispute("C100", "T1008", "x")["case_id"] == "D-500"
    with pytest.raises(PolicyError) as e:
        bank.open_dispute("C100", "T1006", "too late")
    assert e.value.code == "ineligible_dispute"


def test_credit_needs_a_human_and_never_exceeds_the_charge(bank):
    case = bank.open_dispute("C100", "T1003", "cancelled flight")["case_id"]
    with pytest.raises(PolicyError, match="more than the charge"):
        bank.request_credit("C100", case, 600)
    with pytest.raises(PolicyError):
        bank.request_credit("C100", case, 0)
    a = bank.request_credit("C100", case, 412.5)
    assert a.status == "pending" and bank.ledger == []
    assert bank.request_credit("C100", case, 412.5).id == a.id  # idempotent
    bank.decide(a.id, approve=True, reviewer="reviewer-1")
    assert bank.ledger == [
        {"type": "provisional_credit", "approval": a.id, "case": case, "amount": 412.5, "customer": "C100"}
    ]
    with pytest.raises(PolicyError, match="already"):
        bank.decide(a.id, approve=False, reviewer="reviewer-2")


def test_denied_credit_moves_nothing(bank):
    case = bank.open_dispute("C100", "T1002", "not me")["case_id"]
    a = bank.request_credit("C100", case, 42.17)
    assert bank.decide(a.id, approve=False, reviewer="r").status == "denied" and bank.ledger == []


def test_executor_guards_every_call(ex):
    assert ex.call("list_transactions", "{}")["count"] >= 10
    assert ex.call("check_dispute_eligibility", {"transaction_id": "T2001"})["error"] == "not_found"
    assert ex.call("open_dispute", '{"transaction_id": "T1006", "reason": "x"}')["error"] == "ineligible_dispute"
    assert ex.call("approve_credit", "{}")["error"] == "unknown_tool"  # there is no approve tool
    assert ex.call("open_dispute", "{not json")["error"] == "bad_arguments"
    assert ex.call("open_dispute", '{"transaction_id": "T1001"}')["error"] == "bad_arguments"
    assert ex.call("freeze_card", '{"card_last4": "4821", "reason": "x", "pin": "1"}')["error"] == "bad_arguments"
    case = ex.call("open_dispute", {"transaction_id": "T1001", "reason": "not mine"})["case_id"]
    pending = ex.call("request_provisional_credit", {"case_id": case, "amount": 89.99})
    assert pending["status"] == "pending" and "No money has moved" in pending["note"]
    assert (
        ex.call("request_provisional_credit", {"case_id": "D-500", "amount": 999})["error"] == "credit_exceeds_charge"
    )
    ex.call("list_cards", "{}")
    assert ex.call("freeze_card", {"card_last4": "4821", "reason": "stolen"})["status"] == "frozen"
    assert ex.call("escalate_to_human", {"summary": "wants a person"})["status"] == "escalated"
    codes = [e["code"] for e in ex.refusals()]
    assert codes == [
        "not_found",
        "ineligible_dispute",
        "unknown_tool",
        "bad_arguments",
        "bad_arguments",
        "bad_arguments",
        "credit_exceeds_charge",
    ]
    assert len(ex.audit) == 13 and ex.escalations == ["wants a person"]


def test_fixes_from_the_first_evaluation(ex, bank):
    # The agent couldn't freeze a card because nothing told it the card number.
    assert ex.call("list_cards", "{}") == {"cards": [{"last4": "4821", "status": "active"}]}
    # Errors now say how to recover instead of only "not found".
    assert "list_cards" in ex.call("freeze_card", {"card_last4": "4567", "reason": "x"})["message"]
    ex.call("list_transactions", "{}")
    assert "open_dispute first" in ex.call("request_provisional_credit", {"case_id": "D1001", "amount": 5})["message"]
    assert (
        "list_transactions" in ex.call("open_dispute", {"transaction_id": "GadgetHub $249", "reason": "x"})["message"]
    )
    # The default history now reaches old charges, so the agent can explain why they're too old.
    assert any(t["id"] == "T1006" for t in ex.call("list_transactions", "{}")["transactions"])
    # Small models sent days as "0" or "sixty"; both now mean the default.
    for days in ("0", "sixty", -5):
        assert len(bank.list_transactions("C100", days=days)) == len(bank.list_transactions("C100"))


def test_workflow_tools_run_the_dispute_steps_in_code(bank):
    from dispute_agent.tools import Executor

    wf = Executor(bank, "C100", "workflow")
    wf.call("list_transactions", "{}")
    done = wf.call("file_dispute", {"transaction_id": "T1003", "reason": "flight cancelled"})
    assert done["case_id"] == "D-600" and done["credit"] == {
        "approval_id": "AP-601",
        "amount": 412.5,
        "status": "pending",
    }
    assert bank.ledger == []  # still waiting for a human
    again = wf.call("file_dispute", {"transaction_id": "T1003", "reason": "again"})
    assert again["already_existed"] and len(bank.approvals) == 1  # no second case, no second credit
    assert wf.call("file_dispute", {"transaction_id": "T1006", "reason": "late"})["error"] == "ineligible_dispute"
    assert wf.call("file_dispute", {"transaction_id": "T1008", "reason": "gym"})["case_id"] == "D-500"
    assert wf.call("open_dispute", {"transaction_id": "T1001", "reason": "x"})["error"] == "unknown_tool"
    assert wf.call("freeze_card", {"reason": "stolen"}) == {"last4": "4821", "status": "frozen"}


def test_freeze_without_card_number_needs_a_single_card():
    from dispute_agent.bank import Bank
    from dispute_agent.tools import Executor

    raw_bank = Bank.load()
    raw_bank.customers["C100"]["cards"].append({"last4": "9999", "account": "A1001", "status": "active"})
    wf = Executor(raw_bank, "C100", "workflow")
    assert wf.call("freeze_card", {"reason": "lost"})["error"] == "bad_arguments"
    assert wf.call("freeze_card", {"reason": "lost", "card_last4": "9999"})["error"] == "not_looked_up"
    wf.call("list_cards", "{}")
    assert wf.call("freeze_card", {"reason": "lost", "card_last4": "9999"})["status"] == "frozen"
    assert Executor(raw_bank, "C100", "fine").call("freeze_card", {"reason": "x"})["error"] == "bad_arguments"


def test_grounding_refuses_ids_the_agent_never_looked_up(bank):
    from dispute_agent.tools import Executor

    wf = Executor(bank, "C100", "workflow")
    # The second evaluation: qwen2.5:7b filed every dispute on T1001, the example id in the tool description.
    copied = wf.call("file_dispute", {"transaction_id": "T1001", "reason": "flight cancelled"})
    assert copied["error"] == "not_looked_up" and bank.disputes.keys() == {"D-500"}
    assert wf.call("file_dispute", {"transaction_id": "T2001", "reason": "x"})["error"] == "not_found"  # still hidden
    wf.call("list_transactions", '{"merchant": "SkyHop"}')
    assert wf.call("file_dispute", {"transaction_id": "T1001", "reason": "x"})["error"] == "not_looked_up"
    assert wf.call("file_dispute", {"transaction_id": "T1003", "reason": "cancelled"})["credit"]["amount"] == 412.5
