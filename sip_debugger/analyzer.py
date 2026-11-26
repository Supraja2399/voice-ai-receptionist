"""SIP Trace Debugger.

Parses synthetic SIP traces, detects the failure pattern with
deterministic rules, and explains it in plain language grounded in the
synthetic SIP troubleshooting knowledge base (sip_debugger/kb.json)
via the same TF-IDF retrieval used by the receptionist. Every
explanation cites the KB document it came from.

This is a troubleshooting aid for a support engineer, not a live
network tool: traces are synthetic, and no real SIP traffic is read.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from voice_ai_receptionist.retrieval import VectorStore

PACKAGE_DIR = Path(__file__).resolve().parent

_STATUS_RE = re.compile(r"^SIP/2\.0 (\d{3})\b")
_METHOD_RE = re.compile(r"^(INVITE|ACK|BYE|CANCEL|OPTIONS|REGISTER)\b")

# Ordered rules: first match wins. Status-code rules come first; media
# rules only apply once the call connected (200 OK + ACK present).
_RULES = [
    ("407", "proxy_authentication_required", "407 proxy authentication credentials realm"),
    ("404", "not_found", "404 not found number not registered"),
    ("486", "busy", "486 busy here called party on another call"),
    ("503", "service_unavailable", "503 service unavailable server overloaded down"),
    ("408", "request_timeout", "408 request timeout server no response firewall"),
    ("480", "temporarily_unavailable", "480 temporarily unavailable offline do not disturb"),
    ("488", "codec_mismatch", "488 not acceptable codec mismatch SDP negotiation"),
    ("603", "declined", "603 decline called party rejected call"),
]

_PLAIN_LABELS = {
    "normal": "Call completed normally",
    "proxy_authentication_required": "Proxy authentication required (407)",
    "not_found": "Number not found (404)",
    "busy": "Called party is busy (486)",
    "service_unavailable": "Service unavailable (503)",
    "request_timeout": "Request timed out (408)",
    "temporarily_unavailable": "Temporarily unavailable (480)",
    "codec_mismatch": "Codec mismatch (488)",
    "declined": "Call declined (603)",
    "missing_ack": "No ACK after 200 OK — call torn down",
    "one_way_audio": "One-way audio — RTP flows in one direction only",
    "no_media": "No RTP media — call connected but no audio packets",
}


class SipDebugger:
    def __init__(self, kb_path: str | Path = PACKAGE_DIR / "kb.json"):
        docs = json.loads(Path(kb_path).read_text(encoding="utf-8"))
        self.docs = docs
        self.store = VectorStore(docs)

    def _parse(self, messages: list[str]) -> dict:
        codes: list[str] = []
        methods: list[str] = []
        for line in messages:
            m = _STATUS_RE.match(line)
            if m:
                codes.append(m.group(1))
                continue
            m = _METHOD_RE.match(line)
            if m:
                methods.append(m.group(1))
        text = "\n".join(messages).lower()
        return {
            "codes": codes,
            "methods": methods,
            "has_200": "200" in codes,
            "has_ack": "ACK" in methods,
            "one_way_audio": ("inbound audio only" in text) or ("no outbound rtp" in text),
            "no_rtp": "no rtp packets" in text,
        }

    def diagnose(self, trace: dict) -> dict:
        parsed = self._parse(trace["messages"])
        diagnosis = "normal"
        query = "normal SIP call flow INVITE 200 OK ACK RTP BYE"
        for code, label, rule_query in _RULES:
            if code in parsed["codes"]:
                diagnosis = label
                query = rule_query
                break
        if diagnosis == "normal":
            if parsed["has_200"] and not parsed["has_ack"]:
                diagnosis = "missing_ack"
                query = "missing ACK after 200 OK call torn down NAT firewall"
            elif parsed["no_rtp"]:
                diagnosis = "no_media"
                query = "no RTP packets media path firewall SDP"
            elif parsed["one_way_audio"]:
                diagnosis = "one_way_audio"
                query = "one-way audio RTP NAT firewall symmetric RTP"
        results = self.store.search(query, top_k=2)
        citations = [r["doc"]["doc_id"] for r in results]
        lines = [f"Diagnosis: {_PLAIN_LABELS[diagnosis]}."]
        for item in results:
            doc = item["doc"]
            lines.append(f"[{doc['doc_id']}] {doc['text']}")
        return {
            "trace_id": trace["trace_id"],
            "diagnosis": diagnosis,
            "explanation": "\n".join(lines),
            "citations": citations,
        }


def load_traces() -> list[dict]:
    from .traces import TRACES

    return TRACES
