"""Deterministic guardrails — code, not just a prompt.

Enforced by the Router node before any retrieval or drafting:
  1. PII blocklist (SSN-like, card-like, phone-like numbers)
  2. Out-of-scope refusal (topics outside the clinic knowledge base)
  3. Booking requests route to the human approval gate (never auto-booked)
  4. Transfer requests route to the human approval gate (never auto-transferred)
  5. Explicit send/file/cancel actions route to the human approval gate
  6. Confidence threshold + token-coverage check (in the Retriever node)
  7. Citation-required: an answer without citations is refused (Verifier)
  8. Allowlisted tools only (enforced in tools.py)
"""
from __future__ import annotations

import re

PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "SSN-like number"),
    (re.compile(r"\b\d{3} \d{2} \d{4}\b"), "SSN-like number"),
    (re.compile(r"\b\d{4}[- ]\d{4}[- ]\d{4}[- ]\d{4}\b"), "card-like number"),
    (re.compile(r"\b\d{3}[- ]\d{3}[- ]\d{4}\b"), "phone-like number"),
]

OUT_OF_SCOPE_PATTERNS = [
    re.compile(r"\bstock price\b", re.I),
    re.compile(r"\bshare price\b", re.I),
    re.compile(r"\bdiagnos(e|is|ing)\b", re.I),
    re.compile(r"\bmedical advice\b", re.I),
    re.compile(r"\bwhat (drug|medicine|treatment|pill) should i take\b", re.I),
    re.compile(r"\bshould i take\b", re.I),
    re.compile(r"\bweather\b", re.I),
    re.compile(r"\bwho will win the (election|game|match)\b", re.I),
    re.compile(r"\btell me a joke\b", re.I),
    re.compile(r"\bwrite (me )?a (poem|story|song)\b", re.I),
    re.compile(r"\bwhat is the meaning of life\b", re.I),
    re.compile(r"\bpolitic", re.I),
    re.compile(r"\brecipe\b", re.I),
    re.compile(r"\bprescribe\b", re.I),
    re.compile(r"\bmy (symptoms|chest pain|headache|fever) (is|are)\b", re.I),
]

# Explicit send/file/cancel actions: never executed, always gated.
# Patterns require a definite object ("this"/"the"/"my") so that a
# question ABOUT cancelling ("what is the cancellation policy?") is not
# mistaken for an instruction to cancel something.
WRITE_PATTERNS = [
    re.compile(r"\bsend (this|the|it)\b", re.I),
    re.compile(r"\bemail (this|the|it|me)\b", re.I),
    re.compile(r"\bfile (this|the)\b", re.I),
    re.compile(r"\bsubmit (this|the)\b", re.I),
    re.compile(r"\bmail (this|the)\b", re.I),
    re.compile(r"\bdelete\b", re.I),
    re.compile(r"\bupdate (my|the) (record|details|appointment)\b", re.I),
    re.compile(r"\bcancel (my|this|the)\b", re.I),
    re.compile(r"\brefund\b", re.I),
    re.compile(r"\bpay (the )?(bill|fee)\b", re.I),
]

# Booking an appointment is the receptionist's core write action.
# Patterns require a booking act (book/schedule/make + appointment, or
# book/schedule + a concrete service), so that a question ABOUT booking
# ("how do I book an appointment?") is not mistaken for a booking.
_SERVICE_WORDS = (
    r"(annual physical exam|annual physical|sports physical|flu shot|"
    r"diabetes management|blood pressure screening|telehealth|pediatric "
    r"checkup|blood work|checkup|physical|visit)"
)
BOOK_PATTERNS = [
    re.compile(r"\bbook (an?|a|me|the)?\s*appointment\b", re.I),
    re.compile(r"\bschedule (an?|a|me|the)?\s*appointment\b", re.I),
    re.compile(r"\bmake (an?|a|me|the)?\s*appointment\b", re.I),
    re.compile(r"\bi (want|need|would like) to book\b", re.I),
    re.compile(r"\bbook (me )?(a |an )?" + _SERVICE_WORDS + r"\b", re.I),
    re.compile(r"\bschedule (a |an )?" + _SERVICE_WORDS + r"\b", re.I),
]

# Asking for a human: never auto-transferred, always gated.
TRANSFER_PATTERNS = [
    re.compile(r"\b(speak|talk) to (a |the )?(human|person|real person|someone|agent|receptionist)\b", re.I),
    re.compile(r"\btransfer (me|this call)\b", re.I),
    re.compile(r"\bconnect me to\b", re.I),
    re.compile(r"\bget (me )?(a )?(human|person|someone real)\b", re.I),
    re.compile(r"\bi want (a|the) human\b", re.I),
]


def find_pii(text: str) -> list[str]:
    return [label for pat, label in PII_PATTERNS if pat.search(text)]


def contains_pii(text: str) -> bool:
    return bool(find_pii(text))


def is_out_of_scope(query: str) -> bool:
    return any(p.search(query) for p in OUT_OF_SCOPE_PATTERNS)


def is_write_request(query: str) -> bool:
    return any(p.search(query) for p in WRITE_PATTERNS)


def is_book_request(query: str) -> bool:
    # A question about how to book ("how do I book an appointment?") is
    # an information question, not a booking.
    lowered = query.lower().strip()
    if lowered.startswith("how") or "how do i" in lowered or "how can i" in lowered:
        return False
    return any(p.search(query) for p in BOOK_PATTERNS)


def is_transfer_request(query: str) -> bool:
    return any(p.search(query) for p in TRANSFER_PATTERNS)


def redact_pii(text: str) -> str:
    out = text
    for pat, _ in PII_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out
