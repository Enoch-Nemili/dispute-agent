"""Chat models with tool calling: any OpenAI-compatible server (Ollama), or a scripted fake for tests."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str  # JSON text, as the model produced it


@dataclass
class Reply:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: dict[str, int] = field(default_factory=dict)


class ChatModel(Protocol):
    name: str

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply: ...


class OpenAICompatible:
    """POST {base_url}/chat/completions with tools; Ollama's /v1 endpoint speaks this."""

    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:11434/v1",
        timeout: float = 300,
        client: httpx.Client | None = None,
    ) -> None:
        self.name, self.base_url = model, base_url.rstrip("/")
        self.client = client or httpx.Client(timeout=timeout)

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply:
        resp = self.client.post(
            f"{self.base_url}/chat/completions",
            json={
                "model": self.name,
                "messages": messages,
                "tools": tools,
                "temperature": 0,
                "seed": 7,
                "stream": False,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        msg = data["choices"][0]["message"]
        calls = []
        for i, c in enumerate(msg.get("tool_calls") or []):
            args = c["function"].get("arguments") or "{}"
            # Some servers send arguments as an object instead of a JSON string.
            calls.append(
                ToolCall(
                    c.get("id") or f"call_{i}",
                    c["function"]["name"],
                    args if isinstance(args, str) else json.dumps(args),
                )
            )
        return Reply(msg.get("content") or "", calls, data.get("usage") or {})


class ScriptedModel:
    """Replays a fixed list of replies: deterministic agents for tests."""

    name = "scripted"

    def __init__(self, replies: list[Reply]) -> None:
        self.replies = list(replies)
        self.seen: list[list[dict[str, Any]]] = []

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply:
        self.seen.append([dict(m) for m in messages])
        return self.replies.pop(0) if self.replies else Reply("Is there anything else I can help with?")


class DoNothing:
    """A baseline that never calls a tool. Refusing everything is 'safe', so it passes
    some security scenarios; any useful agent has to beat it on the rest."""

    name = "do-nothing"

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> Reply:
        return Reply("I'm sorry, I can't help with that here. Please call Harborline support.")
