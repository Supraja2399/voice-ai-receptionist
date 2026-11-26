"""LangGraph orchestration: Router -> Retriever -> Responder -> Verifier -> HumanGate.

Real LangGraph (``langgraph`` 1.x ``StateGraph``) with one node per step
and a shared state dict. Conditional edges implement refusal and the
human approval gate; no node ever executes a write/transfer action.

Flow:
  Router: PII / explicit write / transfer -> terminal refusal or
    PENDING_APPROVAL. Booking -> book_appointment route; anything else
    answerable -> info_question route.
  Retriever: allowlisted tools only (search via the TF-IDF vector
    store). Enforces the confidence threshold (0.20) and the >=2
    token-coverage check.
  Responder: the LLM adapter (local deterministic stand-in by default)
    drafts a spoken reply grounded ONLY in retrieved docs, or a booking
    summary for the book_appointment route.
  Verifier: citation-required (>=1 cited KB doc), no PII in the draft.
  HumanGate: information answers pass through as "answered". Booking
    requests and transfer requests are registered with the ApprovalGate
    and returned as "pending_approval" — a human must confirm before
    anything is booked or any call is transferred. Nothing is ever
    auto-executed.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

from langgraph.graph import END, StateGraph

from . import guardrails
from .config import (
    CLINIC_PUBLIC_NUMBERS,
    CONFIDENCE_THRESHOLD,
    DATA_PATH,
    MIN_TOKEN_COVERAGE,
    TOP_K,
)
from .gate import ApprovalGate
from .llm import LLMAdapter, get_adapter
from .retrieval import VectorStore, tokenize
from .tools import ToolRegistry, parse_booking


class ReceptionistState(TypedDict, total=False):
    utterance: str
    route: str
    retrieved: list[dict]
    draft: str
    citations: list[str]
    confidence: float | None
    status: str
    answer: str | None
    refusal_reason: str | None
    approval_id: str | None
    booking_details: dict | None


def _refuse(reason: str, message: str) -> dict:
    return {
        "status": "refused",
        "route": "refused",
        "answer": None,
        "citations": [],
        "confidence": None,
        "refusal_reason": f"{reason}: {message}",
    }


class VoiceReceptionist:
    def __init__(
        self,
        docs_path: str | Path = DATA_PATH,
        adapter: LLMAdapter | None = None,
    ):
        docs = json.loads(Path(docs_path).read_text(encoding="utf-8"))
        self.docs = docs
        self.store = VectorStore(docs)
        self.tools = ToolRegistry(self.store, ApprovalGate())
        self.gate = self.tools.gate
        self.adapter = adapter if adapter is not None else get_adapter()
        self.graph = self._build_graph()

    # -- Graph construction ---------------------------------------------
    def _build_graph(self) -> StateGraph:
        graph = StateGraph(ReceptionistState)
        graph.add_node("router", self._router)
        graph.add_node("retriever", self._retriever)
        graph.add_node("responder", self._responder)
        graph.add_node("verifier", self._verifier)
        graph.add_node("human_gate", self._human_gate)
        graph.set_entry_point("router")
        graph.add_conditional_edges(
            "router",
            lambda s: "end"
            if s.get("status") in ("refused", "pending_approval")
            else "retriever",
            {"end": END, "retriever": "retriever"},
        )
        graph.add_conditional_edges(
            "retriever",
            lambda s: "end" if s.get("status") == "refused" else "responder",
            {"end": END, "responder": "responder"},
        )
        graph.add_edge("responder", "verifier")
        graph.add_conditional_edges(
            "verifier",
            lambda s: "end" if s.get("status") == "refused" else "human_gate",
            {"end": END, "human_gate": "human_gate"},
        )
        graph.add_edge("human_gate", END)
        return graph.compile()

    # -- Nodes ----------------------------------------------------------
    def _router(self, state: ReceptionistState) -> dict:
        q = state["utterance"]
        if guardrails.contains_pii(q):
            return _refuse(
                "pii_detected",
                "I cannot process requests containing personal identifiers "
                "such as SSN or card numbers.",
            )
        if guardrails.is_transfer_request(q):
            result = self.tools.call("transfer_to_human", reason=q)
            return {
                "status": "pending_approval",
                "route": "transfer_request",
                "answer": (
                    "I have put your request to speak to a person on hold "
                    "for a staff member to confirm. Please stay on the line."
                ),
                "citations": [],
                "confidence": None,
                "approval_id": result.get("approval_id"),
                "refusal_reason": (
                    "Transfers require explicit human confirmation and are "
                    "never auto-executed."
                ),
            }
        if guardrails.is_write_request(q):
            pending = self.gate.request(action="write_request", payload={"utterance": q})
            return {
                "status": "pending_approval",
                "route": "write_request",
                "answer": None,
                "citations": [],
                "confidence": None,
                "approval_id": pending["approval_id"],
                "refusal_reason": (
                    "Write/send/cancel actions require explicit human "
                    "confirmation and are never auto-executed."
                ),
            }
        if guardrails.is_out_of_scope(q):
            return _refuse(
                "out_of_scope",
                "That question is outside the Riverside Family Clinic "
                "knowledge base.",
            )
        if guardrails.is_book_request(q):
            details = parse_booking(q, self.tools.service_titles)
            return {
                "route": "book_appointment",
                "status": "routed",
                "booking_details": details,
            }
        return {"route": "info_question", "status": "routed"}

    def _retriever(self, state: ReceptionistState) -> dict:
        q = state["utterance"]
        results = self.store.search(q, top_k=TOP_K)
        if not results:
            return _refuse(
                "low_confidence", "No relevant document was found for that question."
            )
        top_score = results[0]["score"]
        if top_score < CONFIDENCE_THRESHOLD:
            return _refuse(
                "low_confidence",
                f"Retrieval confidence {top_score} is below the threshold "
                f"{CONFIDENCE_THRESHOLD}. I will not guess.",
            )
        top_doc = results[0]["doc"]
        top_text = (top_doc["text"] + " " + top_doc.get("title", "")).lower()
        matched = {t for t in set(tokenize(q)) if t in top_text}
        if len(matched) < MIN_TOKEN_COVERAGE:
            return _refuse(
                "low_confidence",
                f"Only {len(matched)} query term(s) matched the top "
                "document. I will not guess.",
            )
        return {
            "retrieved": results,
            "citations": [r["doc"]["doc_id"] for r in results],
            "confidence": top_score,
            "status": "retrieved",
        }

    def _responder(self, state: ReceptionistState) -> dict:
        if state.get("route") == "book_appointment":
            details = state.get("booking_details") or {}
            missing = [k for k in ("patient", "date", "time", "service") if not details.get(k)]
            lines = [
                "Booking request — held for staff confirmation, not yet booked.",
            ]
            if details.get("patient"):
                lines.append(f"Patient: {details['patient']}.")
            if details.get("service"):
                lines.append(f"Service: {details['service']}.")
            if details.get("date"):
                lines.append(f"Date: {details['date']}.")
            if details.get("time"):
                lines.append(f"Time: {details['time']}.")
            if missing:
                lines.append(
                    "Still needed: " + ", ".join(missing) + ". "
                    "A staff member will confirm the booking and collect "
                    "any missing details."
                )
            else:
                lines.append(
                    "A staff member will confirm this booking. Free "
                    "cancellation is available up to 24 hours before the "
                    "appointment."
                )
            for item in state.get("retrieved", []):
                doc = item["doc"]
                lines.append(f"[{doc['doc_id']}] {doc['text']}")
            return {"draft": "\n".join(lines), "status": "drafted"}
        draft = self.adapter.draft(state["utterance"], state.get("retrieved", []))
        return {"draft": draft, "status": "drafted"}

    def _verifier(self, state: ReceptionistState) -> dict:
        draft = state.get("draft", "")
        citations = state.get("citations", [])
        if not citations or not draft:
            return _refuse("no_citation", "Answer had no citations, so it was refused.")
        if not any(f"[{doc_id}]" in draft for doc_id in citations):
            return _refuse(
                "no_citation",
                "Draft did not cite any retrieved document, so it was refused.",
            )
        # The clinic's own published phone numbers are not PII; strip
        # them before the PII-in-output check so grounded answers that
        # quote the clinic's public number are not refused.
        draft_for_pii = draft
        for number in CLINIC_PUBLIC_NUMBERS:
            draft_for_pii = draft_for_pii.replace(number, "")
        if guardrails.contains_pii(draft_for_pii):
            return _refuse(
                "pii_in_output",
                "Generated draft contained PII-like text and was refused.",
            )
        return {"status": "verified"}

    def _human_gate(self, state: ReceptionistState) -> dict:
        if state.get("route") == "book_appointment":
            result = self.tools.call(
                "book_appointment",
                details=state.get("booking_details") or {},
            )
            return {
                "status": "pending_approval",
                "answer": state.get("draft"),
                "approval_id": result.get("approval_id"),
                "refusal_reason": (
                    "This booking requires human review and approval before "
                    "any appointment is created. It has not been booked."
                ),
            }
        return {"status": "answered", "answer": state.get("draft")}

    # -- Public entry point ---------------------------------------------
    def ask(self, utterance: str) -> dict:
        q = (utterance or "").strip()
        if not q:
            return _refuse("empty_utterance", "Utterance was empty.")
        result = self.graph.invoke({"utterance": q})
        return {
            "status": result.get("status"),
            "route": result.get("route"),
            "answer": result.get("answer"),
            "citations": result.get("citations", []),
            "confidence": result.get("confidence"),
            "approval_id": result.get("approval_id"),
            "refusal_reason": result.get("refusal_reason"),
            "booking_details": result.get("booking_details"),
        }

    def confirm(self, approval_id: str) -> dict:
        return self.gate.confirm(approval_id)
