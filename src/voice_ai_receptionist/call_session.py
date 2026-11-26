"""Per-call session state for the simulated Call Control loop.

A Telnyx Call Control call is identified by ``call_control_id``; the
assistant tracks one conversation per call. This module is an in-memory
store only — no real calls exist. Sessions hold the transcript, the
current status, and any pending approval IDs raised during the call.
"""
from __future__ import annotations

import uuid


class CallSession:
    def __init__(self, call_control_id: str, from_number: str, to_number: str):
        self.call_control_id = call_control_id
        self.conversation_id = f"conv-{uuid.uuid4().hex[:12]}"
        self.from_number = from_number
        self.to_number = to_number
        self.status = "initiated"  # initiated -> answered -> in_progress -> transferred | hung_up
        self.transcript: list[dict] = []
        self.pending_approval_ids: list[str] = []

    def add_turn(self, role: str, text: str) -> None:
        self.transcript.append({"role": role, "text": text})

    def to_dict(self) -> dict:
        return {
            "call_control_id": self.call_control_id,
            "conversation_id": self.conversation_id,
            "from": self.from_number,
            "to": self.to_number,
            "status": self.status,
            "transcript": self.transcript,
            "pending_approval_ids": self.pending_approval_ids,
        }


class CallSessionStore:
    def __init__(self) -> None:
        self.sessions: dict[str, CallSession] = {}

    def create(self, call_control_id: str, from_number: str, to_number: str) -> CallSession:
        session = CallSession(call_control_id, from_number, to_number)
        self.sessions[call_control_id] = session
        return session

    def get(self, call_control_id: str) -> CallSession | None:
        return self.sessions.get(call_control_id)

    def get_or_create(self, call_control_id: str, from_number: str, to_number: str) -> CallSession:
        session = self.sessions.get(call_control_id)
        if session is None:
            session = self.create(call_control_id, from_number, to_number)
        return session

    def list_sessions(self) -> list[dict]:
        return [s.to_dict() for s in self.sessions.values()]
