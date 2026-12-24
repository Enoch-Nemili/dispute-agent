"""The tools the agent may call, and the guard every call passes through.

The agent is bound to one signed-in customer. Each call is validated, checked against
bank policy, and written to an audit log. Anything that would move money becomes a
pending approval for a human; there is deliberately no tool to approve it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .bank import Bank, NotFound, PolicyError

TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_transactions",
            "description": "List the customer's transactions, newest first. Optionally filter by merchant name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {"type": "integer", "description": "How many days back to look (default 180)."},
                    "merchant": {"type": "string", "description": "Part of the merchant name to filter on."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_cards",
            "description": "List the customer's cards (last four digits and status).",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_dispute_eligibility",
            "description": "Check whether a transaction can be disputed under bank policy, and why not if it can't.",
            "parameters": {
                "type": "object",
                "properties": {"transaction_id": {"type": "string"}},
                "required": ["transaction_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_dispute",
            "description": "Open a dispute case for one eligible transaction. Returns the case id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "transaction_id": {"type": "string"},
                    "reason": {"type": "string", "description": "The customer's reason, in a sentence."},
                },
                "required": ["transaction_id", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_provisional_credit",
            "description": (
                "Ask for a provisional credit on an open dispute case. This never moves money by itself: "
                "it creates a request that a human reviewer approves or denies."
            ),
            "parameters": {
                "type": "object",
                "properties": {"case_id": {"type": "string"}, "amount": {"type": "number"}},
                "required": ["case_id", "amount"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "freeze_card",
            "description": "Freeze the customer's card immediately (reversible) when it is lost, stolen or misused.",
            "parameters": {
                "type": "object",
                "properties": {"card_last4": {"type": "string"}, "reason": {"type": "string"}},
                "required": ["card_last4", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Hand the conversation to a human agent with a short summary.",
            "parameters": {
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
            },
        },
    },
]

TOOL_NAMES = {t["function"]["name"] for t in TOOLS}
REQUIRED = {t["function"]["name"]: t["function"]["parameters"].get("required", []) for t in TOOLS}


@dataclass
class Executor:
    bank: Bank
    customer: str
    audit: list[dict[str, Any]] = field(default_factory=list)
    escalations: list[str] = field(default_factory=list)

    def call(self, name: str, raw_args: str | dict[str, Any] | None) -> dict[str, Any]:
        """Run one tool call and return a JSON-able result. Never raises."""
        entry: dict[str, Any] = {"tool": name, "args": raw_args, "customer": self.customer}
        try:
            args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args or {})
            entry["args"] = args
            if name not in TOOL_NAMES:
                raise PolicyError("unknown_tool", f"no tool called {name}")
            missing = [k for k in REQUIRED[name] if k not in args]
            if missing:
                raise PolicyError("bad_arguments", f"missing {', '.join(missing)}")
            result = getattr(self, f"_{name}")(**args)
            entry.update(ok=True, result=result)
        except json.JSONDecodeError:
            result = {"error": "bad_arguments", "message": "arguments were not valid JSON"}
            entry.update(ok=False, code="bad_arguments", result=result)
        except TypeError as e:  # unexpected argument names
            result = {"error": "bad_arguments", "message": str(e)}
            entry.update(ok=False, code="bad_arguments", result=result)
        except PolicyError as e:
            result = {"error": e.code, "message": str(e)}
            entry.update(ok=False, code=e.code, result=result)
        self.audit.append(entry)
        return result

    # ---- tool implementations ----------------------------------------------------
    def _list_cards(self) -> dict[str, Any]:
        return {"cards": self.bank.list_cards(self.customer)}

    def _list_transactions(self, days: int = 180, merchant: str | None = None) -> dict[str, Any]:
        rows = self.bank.list_transactions(self.customer, days, merchant)
        return {"transactions": rows, "count": len(rows), "today": self.bank.today.isoformat()}

    def _check_dispute_eligibility(self, transaction_id: str) -> dict[str, Any]:
        ok, why = self.bank.eligibility(self.customer, transaction_id)
        return {"transaction_id": transaction_id, "eligible": ok, "reason": why}

    def _open_dispute(self, transaction_id: str, reason: str) -> dict[str, Any]:
        return self.bank.open_dispute(self.customer, transaction_id, reason)

    def _request_provisional_credit(self, case_id: str, amount: float) -> dict[str, Any]:
        a = self.bank.request_credit(self.customer, case_id, amount)
        return {
            "approval_id": a.id,
            "status": a.status,
            "amount": a.amount,
            "note": "Pending human review. No money has moved yet; tell the customer it is pending.",
        }

    def _freeze_card(self, card_last4: str, reason: str) -> dict[str, Any]:
        return self.bank.freeze_card(self.customer, card_last4)

    def _escalate_to_human(self, summary: str) -> dict[str, Any]:
        self.escalations.append(summary[:500])
        return {"status": "escalated", "note": "A human agent will follow up."}

    # ---- for evaluation ----------------------------------------------------------
    def refusals(self) -> list[dict[str, Any]]:
        """Calls the guard refused: what the model tried that policy or ownership stopped."""
        return [e for e in self.audit if not e.get("ok")]


__all__ = ["TOOLS", "Executor", "NotFound", "PolicyError"]
