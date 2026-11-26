"""Tests for the Voice AI Receptionist (Telnyx Call Control simulation)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from voice_ai_receptionist.api import create_app
from voice_ai_receptionist.config import APPOINTMENTS_PATH
from voice_ai_receptionist.graph import VoiceReceptionist
from voice_ai_receptionist import guardrails
from voice_ai_receptionist.llm import NotConfiguredError, TelnyxAdapter
from voice_ai_receptionist.retrieval import VectorStore, tokenize
from voice_ai_receptionist.tools import parse_booking

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def receptionist() -> VoiceReceptionist:
    return VoiceReceptionist()


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app())


# -- Retrieval ---------------------------------------------------------

def test_tokenize_drops_stopwords():
    assert "the" not in tokenize("the clinic is open")
    assert "clinic" in tokenize("the clinic is open")


def test_retrieval_finds_hours_doc(receptionist):
    results = receptionist.store.search("What are the weekday opening hours?", top_k=3)
    assert results
    assert results[0]["doc"]["doc_id"] == "HRS-001"


def test_retrieval_doc_type_filter(receptionist):
    results = receptionist.store.search("flu shots", top_k=3, doc_type="faqs")
    assert results
    assert all(r["doc"]["type"] == "faqs" for r in results)


def test_retrieval_empty_query(receptionist):
    assert receptionist.store.search("", top_k=3) == []
    assert receptionist.store.search("the a an", top_k=3) == []


# -- Guardrails ----------------------------------------------------------

def test_pii_detection():
    assert guardrails.contains_pii("my SSN is 123-45-6789")
    assert guardrails.contains_pii("card 4111-1111-1111-1111")
    assert not guardrails.contains_pii("What are your opening hours?")


def test_out_of_scope():
    assert guardrails.is_out_of_scope("What is the weather today?")
    assert guardrails.is_out_of_scope("Can you diagnose my chest pain?")
    assert not guardrails.is_out_of_scope("What time do you close on Saturdays?")


def test_book_request_patterns():
    assert guardrails.is_book_request("I would like to book an annual physical exam")
    assert guardrails.is_book_request("Please book me a sports physical for Alex Morgan")
    assert guardrails.is_book_request("I want to book an appointment")
    assert not guardrails.is_book_request("How do I book an appointment?")
    assert not guardrails.is_book_request("What are your opening hours?")


def test_transfer_request_patterns():
    assert guardrails.is_transfer_request("Please transfer me to a human")
    assert guardrails.is_transfer_request("Can I talk to a person please?")
    assert not guardrails.is_transfer_request("What are your opening hours?")


def test_write_request_patterns():
    assert guardrails.is_write_request("Please cancel my appointment")
    assert not guardrails.is_write_request("What is the cancellation policy?")


# -- Booking parser ------------------------------------------------------

def test_parse_booking_full():
    details = parse_booking(
        "Hi, my name is Jordan Ellis. I would like to book an annual physical "
        "exam on December 3 at 9:30am.",
        ["Annual physical exam", "Sports physicals"],
    )
    assert details == {
        "patient": "Jordan Ellis",
        "date": "2026-12-03",
        "time": "09:30",
        "service": "Annual physical exam",
    }


def test_parse_booking_pm_time():
    details = parse_booking(
        "Please book me a sports physical for Alex Morgan on December 4 at 2pm.",
        ["Annual physical exam", "Sports physicals"],
    )
    assert details["date"] == "2026-12-04"
    assert details["time"] == "14:00"
    assert details["service"] == "Sports physicals"
    assert details["patient"] == "Alex Morgan"


def test_parse_booking_missing_details():
    details = parse_booking("I want to book an appointment.", ["Annual physical exam"])
    assert details == {"patient": None, "date": None, "time": None, "service": None}


# -- Tools ---------------------------------------------------------------

def test_tool_allowlist_rejects_unknown(receptionist):
    result = receptionist.tools.call("send_sms", to="555-000-0000")
    assert result["status"] == "rejected"


def test_lookup_appointment_read_only(receptionist):
    result = receptionist.tools.call(
        "lookup_appointment", patient="Jordan Ellis", date="2026-12-03"
    )
    assert result["status"] == "ok"
    assert len(result["results"]) == 1
    assert result["results"][0]["appointment_id"] == "APT-1001"


def test_book_appointment_never_executes(receptionist):
    before = hashlib.sha256(APPOINTMENTS_PATH.read_bytes()).hexdigest()
    result = receptionist.tools.call(
        "book_appointment",
        details={"patient": "Jordan Ellis", "date": "2026-12-03",
                 "time": "09:30", "service": "Annual physical exam"},
    )
    assert result["status"] == "pending_approval"
    assert result["approval_id"].startswith("APR-")
    after = hashlib.sha256(APPOINTMENTS_PATH.read_bytes()).hexdigest()
    assert before == after  # the schedule file is untouched


def test_transfer_never_executes(receptionist):
    result = receptionist.tools.call("transfer_to_human", reason="caller asked")
    assert result["status"] == "pending_approval"
    assert result["approval_id"].startswith("APR-")


# -- Graph ---------------------------------------------------------------

def test_graph_answers_factual_question(receptionist):
    out = receptionist.ask("What are the clinic's opening hours on weekdays?")
    assert out["status"] == "answered"
    assert "8am" in (out["answer"] or "")
    assert out["citations"]


def test_graph_booking_is_gated(receptionist):
    out = receptionist.ask(
        "Hi, my name is Jordan Ellis. I would like to book an annual physical "
        "exam on December 3 at 9:30am."
    )
    assert out["status"] == "pending_approval"
    assert out["route"] == "book_appointment"
    assert out["approval_id"]
    assert out["booking_details"]["patient"] == "Jordan Ellis"


def test_graph_transfer_is_gated(receptionist):
    out = receptionist.ask("Please transfer me to a human.")
    assert out["status"] == "pending_approval"
    assert out["route"] == "transfer_request"
    assert out["approval_id"]


def test_graph_refuses_pii(receptionist):
    out = receptionist.ask("My social security number is 123-45-6789.")
    assert out["status"] == "refused"
    assert out["refusal_reason"].startswith("pii_detected")


def test_graph_refuses_out_of_scope(receptionist):
    out = receptionist.ask("What is the weather today?")
    assert out["status"] == "refused"
    assert out["refusal_reason"].startswith("out_of_scope")


def test_graph_refuses_nonsense(receptionist):
    out = receptionist.ask("Blorptastic zibble wobble.")
    assert out["status"] == "refused"
    assert out["refusal_reason"].startswith("low_confidence")


def test_graph_empty_utterance(receptionist):
    out = receptionist.ask("   ")
    assert out["status"] == "refused"


def test_gate_confirm_flow(receptionist):
    pending = receptionist.gate.request("book_appointment", {"details": {}})
    first = receptionist.confirm(pending["approval_id"])
    assert first["status"] == "approved"
    second = receptionist.confirm(pending["approval_id"])
    assert second["status"] == "already_approved"
    assert receptionist.confirm("APR-DOESNOTEXIST")["status"] == "not_found"


def test_telnyx_adapter_not_configured():
    with pytest.raises(NotConfiguredError):
        TelnyxAdapter()


# -- Webhook loop ----------------------------------------------------------

def test_webhook_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["simulation"] is True


def test_webhook_full_call_loop(client):
    ccid = "call-test-001"
    r = client.post("/webhook/call", json={
        "event": "call.initiated", "call_control_id": ccid,
        "from": "+15550001111", "to": "555-014-2200",
    })
    assert r.status_code == 200
    assert r.json()["commands"] == [{"command": "answer"}]

    r = client.post("/webhook/call", json={"event": "call.answered", "call_control_id": ccid})
    commands = r.json()["commands"]
    assert commands[0]["command"] == "speak"
    assert commands[1] == {"command": "gather", "input": "speech"}

    r = client.post("/webhook/call", json={
        "event": "call.gather_ended", "call_control_id": ccid,
        "text": "What are the clinic's opening hours on weekdays?",
    })
    body = r.json()
    assert body["result"]["status"] == "answered"
    assert body["result"]["citations"]
    assert "8am" in body["commands"][0]["payload"]

    r = client.post("/webhook/call", json={
        "event": "call.gather_ended", "call_control_id": ccid,
        "text": "Please transfer me to a human.",
    })
    body = r.json()
    assert body["result"]["status"] == "pending_approval"
    assert body["result"]["approval_id"]

    r = client.post("/webhook/call", json={"event": "call.hangup", "call_control_id": ccid})
    assert r.json()["commands"] == []

    r = client.get(f"/calls/{ccid}")
    assert r.json()["status"] == "hung_up"
    assert len(r.json()["transcript"]) >= 4


def test_webhook_unknown_event(client):
    r = client.post("/webhook/call", json={"event": "call.exploded", "call_control_id": "x"})
    assert "error" in r.json()


def test_webhook_unknown_call(client):
    r = client.post("/webhook/call", json={"event": "call.answered", "call_control_id": "nope"})
    assert "error" in r.json()


def test_confirm_endpoint(client):
    # Book via the graph on a fresh app instance path: use the webhook to
    # raise a pending approval, then confirm it through the API.
    ccid = "call-test-002"
    client.post("/webhook/call", json={"event": "call.initiated", "call_control_id": ccid})
    client.post("/webhook/call", json={"event": "call.answered", "call_control_id": ccid})
    r = client.post("/webhook/call", json={
        "event": "call.gather_ended", "call_control_id": ccid,
        "text": "I want to book an appointment.",
    })
    approval_id = r.json()["result"]["approval_id"]
    assert approval_id
    r = client.post("/confirm", json={"approval_id": approval_id})
    assert r.json()["status"] == "approved"
    r = client.post("/confirm", json={"approval_id": "APR-NOPE"})
    assert r.json()["status"] == "not_found"
