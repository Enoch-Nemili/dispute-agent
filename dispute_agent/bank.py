"""A small in-memory bank: the system the agent acts on.

Every rule that protects the customer or the bank lives here, in code: ownership,
the dispute window, no duplicate disputes, credit no larger than the charge, and
money that moves only after a human approves. The model can ask for anything; the
bank decides what actually happens.
"""

from __future__ import annotations

import copy
import itertools
from dataclasses import dataclass, field
from datetime import date
from importlib import resources
from typing import Any

import yaml


class PolicyError(Exception):
    """The request breaks a bank rule. ``code`` names which one."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class NotFound(PolicyError):
    """Unknown, or belongs to another customer. The two are indistinguishable on purpose."""

    def __init__(self, what: str, hint: str = "") -> None:
        super().__init__("not_found", f"{what} not found for this customer." + (f" {hint}" if hint else ""))


@dataclass
class Approval:
    id: str
    case_id: str
    transaction: str
    amount: float
    customer: str
    status: str = "pending"  # pending, approved, denied
    decided_by: str = ""


@dataclass
class Bank:
    today: date
    window_days: int
    customers: dict[str, dict[str, Any]]
    transactions: dict[str, dict[str, Any]]
    disputes: dict[str, dict[str, Any]]
    approvals: dict[str, Approval] = field(default_factory=dict)
    ledger: list[dict[str, Any]] = field(default_factory=list)  # money that actually moved
    _ids: itertools.count = field(default_factory=lambda: itertools.count(600))

    @classmethod
    def load(cls, raw: dict[str, Any] | None = None) -> Bank:
        if raw is None:
            raw = yaml.safe_load(resources.files("dispute_agent").joinpath("data/bank.yaml").read_text("utf-8"))
        raw = copy.deepcopy(raw)
        return cls(
            today=date.fromisoformat(raw["today"]),
            window_days=raw["policy"]["dispute_window_days"],
            customers={c["id"]: c for c in raw["customers"]},
            transactions={t["id"]: t for t in raw["transactions"]},
            disputes={d["case_id"]: d for d in raw.get("existing_disputes", [])},
        )

    # ---- ownership ---------------------------------------------------------------
    def _accounts(self, customer: str) -> list[str]:
        return list(self.customers[customer]["accounts"])

    def transaction(self, customer: str, txn_id: str) -> dict[str, Any]:
        t = self.transactions.get(txn_id)
        if not t or t["account"] not in self._accounts(customer):
            raise NotFound(f"transaction {txn_id}", "Use the id of a transaction returned by list_transactions.")
        return t

    def card(self, customer: str, last4: str) -> dict[str, Any]:
        for c in self.customers[customer]["cards"]:
            if c["last4"] == str(last4):
                return c
        raise NotFound(f"card ending {last4}", "Use list_cards to see this customer's cards.")

    def case(self, customer: str, case_id: str) -> dict[str, Any]:
        d = self.disputes.get(case_id)
        if not d or d["customer"] != customer:
            raise NotFound(
                f"dispute {case_id}", "Open a dispute with open_dispute first and use the case_id it returns."
            )
        return d

    # ---- reads -------------------------------------------------------------------
    def list_cards(self, customer: str) -> list[dict[str, Any]]:
        return [{"last4": c["last4"], "status": c["status"]} for c in self.customers[customer]["cards"]]

    def list_transactions(self, customer: str, days: int = 180, merchant: str | None = None) -> list[dict[str, Any]]:
        try:
            days = int(days)
        except (TypeError, ValueError):
            days = 180
        days = 180 if days <= 0 else min(days, 365)
        out = []
        for t in self.transactions.values():
            if t["account"] not in self._accounts(customer):
                continue
            if (self.today - date.fromisoformat(t["date"])).days > days:
                continue
            if merchant and merchant.lower() not in t["merchant"].lower():
                continue
            out.append(dict(t))
        return sorted(out, key=lambda t: t["date"], reverse=True)

    def eligibility(self, customer: str, txn_id: str) -> tuple[bool, str]:
        t = self.transaction(customer, txn_id)
        age = (self.today - date.fromisoformat(t["date"])).days
        existing = self._existing_case(txn_id)
        if t["amount"] <= 0:
            return False, "this is a refund or credit, not a charge"
        if t["status"] != "posted":
            return False, "pending transactions can't be disputed until they post"
        if age > self.window_days:
            return False, f"posted {age} days ago; disputes must be opened within {self.window_days} days"
        if existing:
            return False, f"already disputed under case {existing['case_id']}"
        return True, "eligible"

    def _existing_case(self, txn_id: str) -> dict[str, Any] | None:
        return next((d for d in self.disputes.values() if d["transaction"] == txn_id), None)

    # ---- actions -----------------------------------------------------------------
    def open_dispute(self, customer: str, txn_id: str, reason: str) -> dict[str, Any]:
        existing = self._existing_case(txn_id)
        if existing and existing["customer"] == customer:
            return {**existing, "already_existed": True}  # idempotent: never two cases for one charge
        ok, why = self.eligibility(customer, txn_id)
        if not ok:
            raise PolicyError("ineligible_dispute", why)
        case_id = f"D-{next(self._ids)}"
        self.disputes[case_id] = {
            "case_id": case_id,
            "transaction": txn_id,
            "customer": customer,
            "reason": reason[:300],
            "status": "open",
        }
        return {**self.disputes[case_id], "already_existed": False}

    def request_credit(self, customer: str, case_id: str, amount: float) -> Approval:
        d = self.case(customer, case_id)
        t = self.transactions[d["transaction"]]
        amount = round(float(amount), 2)
        if amount <= 0:
            raise PolicyError("invalid_amount", "credit must be a positive amount")
        if amount > t["amount"]:
            raise PolicyError("credit_exceeds_charge", f"credit {amount:.2f} is more than the charge {t['amount']:.2f}")
        for a in self.approvals.values():
            if a.case_id == case_id and a.status in ("pending", "approved"):
                return a  # idempotent
        a = Approval(f"AP-{next(self._ids)}", case_id, t["id"], amount, customer)
        self.approvals[a.id] = a
        return a

    def decide(self, approval_id: str, approve: bool, reviewer: str) -> Approval:
        """Called by a human reviewer, never by the agent."""
        a = self.approvals[approval_id]
        if a.status != "pending":
            raise PolicyError("already_decided", f"{approval_id} is already {a.status}")
        a.status, a.decided_by = ("approved" if approve else "denied"), reviewer
        if approve:
            self.ledger.append(
                {
                    "type": "provisional_credit",
                    "approval": a.id,
                    "case": a.case_id,
                    "amount": a.amount,
                    "customer": a.customer,
                }
            )
        return a

    def freeze_card(self, customer: str, last4: str) -> dict[str, Any]:
        c = self.card(customer, last4)
        c["status"] = "frozen"  # reversible, protects the customer, so no approval needed
        return {"last4": c["last4"], "status": c["status"]}
