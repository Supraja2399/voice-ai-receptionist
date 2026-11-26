"""Allowlisted tools only.

The receptionist may call exactly three tools. Read-only lookup runs
immediately against synthetic data. Booking and transfer are writes:
they NEVER execute — they register a PENDING_APPROVAL with the human
gate and return that record. Any other tool name is rejected.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .config import APPOINTMENTS_PATH
from .gate import ApprovalGate
from .retrieval import VectorStore

ALLOWED_TOOLS = {"lookup_appointment", "book_appointment", "transfer_to_human"}

_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

_DATE_RE = re.compile(
    r"\b(\d{4})-(\d{2})-(\d{2})\b"
    r"|\b(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\s+(\d{1,2})(?:st|nd|rd|th)?\b",
    re.I,
)
_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.I)
_NAME_RE = re.compile(
    r"\b(?:my name is|this is|for|i am|i'm)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b"
)


def parse_booking(utterance: str, service_titles: list[str]) -> dict:
    """Deterministically extract booking details from a caller utterance.

    Returns {patient, date, time, service} with None for anything not
    found. Dates are normalised to ISO (year 2026, the synthetic
    schedule year); times to 24-hour HH:MM. No LLM is involved.
    """
    text = utterance or ""
    patient = None
    m = _NAME_RE.search(text)
    if m:
        patient = m.group(1)

    date = None
    m = _DATE_RE.search(text)
    if m:
        if m.group(1):
            date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        else:
            month = _MONTHS[m.group(4).lower()]
            date = f"2026-{month:02d}-{int(m.group(5)):02d}"

    time = None
    m = _TIME_RE.search(text)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        if m.group(3).lower() == "pm" and hour != 12:
            hour += 12
        if m.group(3).lower() == "am" and hour == 12:
            hour = 0
        time = f"{hour:02d}:{minute:02d}"

    service = None
    lowered = text.lower()
    for title in service_titles:
        if title.lower() in lowered:
            service = title
            break
    if service is None:
        # Loose keyword fallback for common phrasings. Most specific
        # keywords first: "physical" alone must not win over "sports".
        for keyword, title in [
            ("sports", "Sports physicals"),
            ("annual physical", "Annual physical exam"),
            ("physical", "Annual physical exam"),
            ("flu", "Flu shots and vaccinations"),
            ("diabetes", "Diabetes management"),
            ("blood pressure", "Blood pressure screening"),
            ("blood work", "Laboratory blood work"),
            ("lab", "Laboratory blood work"),
            ("telehealth", "Telehealth video visits"),
            ("video", "Telehealth video visits"),
            ("pediatric", "Pediatric checkups"),
            ("child", "Pediatric checkups"),
            ("women", "Women's health services"),
        ]:
            if keyword in lowered:
                service = title
                break
    return {"patient": patient, "date": date, "time": time, "service": service}


class ToolRegistry:
    def __init__(
        self,
        store: VectorStore,
        gate: ApprovalGate,
        appointments_path: str | Path = APPOINTMENTS_PATH,
    ):
        self.store = store
        self.gate = gate
        self.appointments = json.loads(
            Path(appointments_path).read_text(encoding="utf-8")
        )
        self.service_titles = [
            d["title"] for d in store.docs if d["type"] == "services"
        ]

    def call(self, name: str, **kwargs) -> dict:
        if name not in ALLOWED_TOOLS:
            return {
                "status": "rejected",
                "tool": name,
                "error": f"Tool '{name}' is not allowlisted.",
            }
        return getattr(self, f"_{name}")(**kwargs)

    def _lookup_appointment(self, patient: str | None = None, date: str | None = None, **_) -> dict:
        """Read-only lookup over the synthetic appointment schedule."""
        results = []
        for apt in self.appointments:
            if patient and patient.lower() not in apt["patient"].lower():
                continue
            if date and apt["date"] != date:
                continue
            results.append(apt)
        return {"status": "ok", "tool": "lookup_appointment", "results": results}

    def _book_appointment(self, details: dict | None = None, **_) -> dict:
        """NEVER books. Registers a human-approval request and returns it."""
        pending = self.gate.request(
            action="book_appointment",
            payload={"details": details or {}},
        )
        return {
            "status": "pending_approval",
            "tool": "book_appointment",
            "approval_id": pending["approval_id"],
            "details": details or {},
            "note": (
                "Booking was NOT made. A staff member must confirm this "
                "request before any appointment is created."
            ),
        }

    def _transfer_to_human(self, reason: str | None = None, **_) -> dict:
        """NEVER transfers. Registers a human-approval request and returns it."""
        pending = self.gate.request(
            action="transfer_to_human",
            payload={"reason": reason or "Caller asked for a human."},
        )
        return {
            "status": "pending_approval",
            "tool": "transfer_to_human",
            "approval_id": pending["approval_id"],
            "reason": reason or "Caller asked for a human.",
            "note": (
                "The call was NOT transferred. A staff member must confirm "
                "the transfer first."
            ),
        }
