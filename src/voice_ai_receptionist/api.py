"""FastAPI service emulating the Telnyx Call Control webhook loop.

SIMULATION ONLY. No Telnyx account, phone number, or real call is
involved. The endpoints mirror the shape of Telnyx Call Control
webhooks (https://developers.telnyx.com/docs/voice/call-control) so the
code shows how a real integration would be wired:

  call.initiated  -> {"command": "answer"}
  call.answered   -> {"command": "speak", ...} + {"command": "gather"}
  call.gather_ended (caller speech text) -> assistant turn via the
      LangGraph graph -> {"command": "speak", ...} + {"command": "gather"}
  call.hangup     -> session closed

Every turn is processed by the VoiceReceptionist graph (Router ->
Retriever -> Responder -> Verifier -> HumanGate). Booking and transfer
requests return PENDING_APPROVAL and are never executed; a human
confirms them via POST /confirm (audit-log only).
"""
from __future__ import annotations

import uuid

from fastapi import FastAPI

from .call_session import CallSessionStore
from .config import CLINIC_NAME, CLINIC_PHONE
from .graph import VoiceReceptionist

GREETING = (
    f"Hello, this is {CLINIC_NAME}'s voice assistant. "
    "I can answer questions about our services, hours, and policies, "
    "look up an appointment, or take a booking request for a staff member "
    "to confirm. How can I help?"
)

SUPPORTED_EVENTS = {"call.initiated", "call.answered", "call.gather_ended", "call.hangup"}


def create_app(receptionist: VoiceReceptionist | None = None) -> FastAPI:
    receptionist = receptionist or VoiceReceptionist()
    sessions = CallSessionStore()
    app = FastAPI(title="Voice AI Receptionist (Telnyx Call Control simulation)")

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "service": "voice-ai-receptionist",
            "simulation": True,
            "clinic": CLINIC_NAME,
        }

    @app.post("/webhook/call")
    def webhook(payload: dict) -> dict:
        event = payload.get("event")
        call_control_id = payload.get("call_control_id") or f"call-{uuid.uuid4().hex[:12]}"
        if event not in SUPPORTED_EVENTS:
            return {"error": f"Unsupported event: {event}", "supported": sorted(SUPPORTED_EVENTS)}
        if event == "call.initiated":
            session = sessions.get_or_create(
                call_control_id,
                payload.get("from", "unknown"),
                payload.get("to", CLINIC_PHONE),
            )
            return {
                "call_control_id": session.call_control_id,
                "conversation_id": session.conversation_id,
                "commands": [{"command": "answer"}],
            }
        session = sessions.get(call_control_id)
        if session is None:
            return {"error": f"No session for call_control_id: {call_control_id}"}
        if event == "call.answered":
            session.status = "answered"
            session.add_turn("assistant", GREETING)
            return {
                "call_control_id": session.call_control_id,
                "conversation_id": session.conversation_id,
                "commands": [
                    {"command": "speak", "payload": GREETING},
                    {"command": "gather", "input": "speech"},
                ],
            }
        if event == "call.gather_ended":
            text = (
                payload.get("text")
                or payload.get("transcript")
                or payload.get("speech_text")
                or ""
            )
            session.status = "in_progress"
            session.add_turn("caller", text)
            result = receptionist.ask(text)
            if result["status"] == "answered":
                speak = result["answer"] or ""
            elif result["status"] == "pending_approval":
                speak = result["answer"] or (
                    "I have put that request on hold for a staff member "
                    "to confirm. Please stay on the line."
                )
                if result.get("approval_id"):
                    session.pending_approval_ids.append(result["approval_id"])
            else:  # refused
                reason = result.get("refusal_reason") or "I cannot help with that."
                speak = "I'm sorry. " + reason.split(": ", 1)[-1]
            session.add_turn("assistant", speak)
            return {
                "call_control_id": session.call_control_id,
                "conversation_id": session.conversation_id,
                "result": {
                    "status": result["status"],
                    "route": result.get("route"),
                    "citations": result.get("citations", []),
                    "approval_id": result.get("approval_id"),
                },
                "commands": [
                    {"command": "speak", "payload": speak},
                    {"command": "gather", "input": "speech"},
                ],
            }
        # call.hangup
        session.status = "hung_up"
        return {
            "call_control_id": session.call_control_id,
            "conversation_id": session.conversation_id,
            "commands": [],
        }

    @app.post("/confirm")
    def confirm(payload: dict) -> dict:
        approval_id = payload.get("approval_id", "")
        return receptionist.confirm(approval_id)

    @app.get("/calls/{call_control_id}")
    def get_call(call_control_id: str) -> dict:
        session = sessions.get(call_control_id)
        if session is None:
            return {"error": f"No session for call_control_id: {call_control_id}"}
        return session.to_dict()

    @app.get("/calls")
    def list_calls() -> dict:
        return {"calls": sessions.list_sessions()}

    return app


app = create_app()
