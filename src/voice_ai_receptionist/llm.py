"""LLM adapter interface.

Two implementations:

1. ``LocalStandInAdapter`` (default, used by all tests and the eval):
   deterministic, extractive drafting grounded ONLY in the retrieved
   documents. It never invents clinic facts — every sentence it emits is
   either copied from a retrieved document or a fixed template sentence
   that cites one. No network, no API key, $0. In a real deployment this
   is where a Telnyx AI Assistant's LLM would sit.

2. ``TelnyxAdapter`` (Telnyx-shaped, NOT a deployment): the code shape
   that would call Telnyx's AI Assistants / Call Control API if
   ``TELNYX_API_KEY`` were set. It is never invoked by tests or the eval,
   and it raises ``NotConfiguredError`` when the key is absent. Wiring it
   in would still require a real Telnyx account, a phone number, prompt
   review, and human approval — none of which this repo claims.
"""
from __future__ import annotations

import os
from typing import Protocol

import httpx


class NotConfiguredError(RuntimeError):
    """Raised when the Telnyx adapter is used without configuration."""


class LLMAdapter(Protocol):
    def draft(self, request: str, docs: list[dict]) -> str:
        """Produce a draft grounded only in ``docs`` (each: {doc, score})."""


class LocalStandInAdapter:
    """Deterministic extractive drafter.

    - For information questions: returns the relevant sentences from the
      retrieved documents, each prefixed with its doc ID.
    - Never adds a fact that is not in a retrieved document.
    """

    def draft(self, request: str, docs: list[dict]) -> str:
        if not docs:
            return ""
        lines = ["Based on the Riverside Family Clinic documents:"]
        for item in docs:
            doc = item["doc"]
            lines.append(f"[{doc['doc_id']}] {doc['text']}")
        return "\n".join(lines)


class TelnyxAdapter:
    """Telnyx AI Assistants / Call Control adapter (code shape only).

    Real Telnyx AI Assistants are configured in the Telnyx portal and
    reached over the Call Control API
    (https://api.telnyx.com/v2/calls/{call_control_id}/actions/...).
    This class documents that shape. It is never constructed by the
    default path, tests, or eval: without a TELNYX_API_KEY it raises
    NotConfiguredError, and even with one, this repo performs no real
    calls — the webhook loop in api.py is a local simulation.
    """

    BASE_URL = "https://api.telnyx.com/v2"

    def __init__(self) -> None:
        self.api_key = os.environ.get("TELNYX_API_KEY", "")
        if not self.api_key:
            raise NotConfiguredError(
                "Telnyx adapter needs TELNYX_API_KEY. No Telnyx account, "
                "phone number, or call is involved in this repo; use "
                "LocalStandInAdapter instead."
            )

    def draft(self, request: str, docs: list[dict]) -> str:
        raise NotConfiguredError(
            "TelnyxAdapter.draft is a shape-only method. Use "
            "LocalStandInAdapter for the local simulation."
        )

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def call_action(self, call_control_id: str, action: str, payload: dict) -> dict:
        """Shape of a Telnyx Call Control action call. Not used locally."""
        url = f"{self.BASE_URL}/calls/{call_control_id}/actions/{action}"
        resp = httpx.post(url, headers=self._headers(), json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()


def get_adapter() -> LLMAdapter:
    """Default adapter selection.

    Uses the Telnyx adapter only when VOICE_LLM=telnyx AND the Telnyx
    env vars are set; otherwise the local stand-in. Tests and the eval
    always use the local stand-in.
    """
    if os.environ.get("VOICE_LLM") == "telnyx":
        return TelnyxAdapter()
    return LocalStandInAdapter()
