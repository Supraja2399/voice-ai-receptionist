"""Tests for the SIP Trace Debugger."""
from __future__ import annotations

import pytest

from sip_debugger.analyzer import SipDebugger
from sip_debugger.traces import TRACES


@pytest.fixture(scope="module")
def debugger() -> SipDebugger:
    return SipDebugger()


def _by_id(trace_id: str) -> dict:
    return next(t for t in TRACES if t["trace_id"] == trace_id)


def test_all_traces_present():
    assert len(TRACES) == 12
    assert {t["trace_id"] for t in TRACES} == {f"SIP-T{i:02d}" for i in range(1, 13)}


def test_normal_call(debugger):
    out = debugger.diagnose(_by_id("SIP-T01"))
    assert out["diagnosis"] == "normal"
    assert "SIP-001" in out["citations"]


def test_404_not_found(debugger):
    out = debugger.diagnose(_by_id("SIP-T02"))
    assert out["diagnosis"] == "not_found"
    assert "SIP-002" in out["citations"]
    assert "[SIP-002]" in out["explanation"]


def test_486_busy(debugger):
    out = debugger.diagnose(_by_id("SIP-T03"))
    assert out["diagnosis"] == "busy"
    assert "SIP-003" in out["citations"]


def test_503_unavailable(debugger):
    out = debugger.diagnose(_by_id("SIP-T04"))
    assert out["diagnosis"] == "service_unavailable"


def test_missing_ack(debugger):
    out = debugger.diagnose(_by_id("SIP-T06"))
    assert out["diagnosis"] == "missing_ack"
    assert "SIP-006" in out["citations"]


def test_one_way_audio(debugger):
    out = debugger.diagnose(_by_id("SIP-T07"))
    assert out["diagnosis"] == "one_way_audio"
    assert "SIP-007" in out["citations"]


def test_no_media(debugger):
    out = debugger.diagnose(_by_id("SIP-T12"))
    assert out["diagnosis"] == "no_media"
    assert "SIP-012" in out["citations"]


def test_codec_mismatch(debugger):
    out = debugger.diagnose(_by_id("SIP-T09"))
    assert out["diagnosis"] == "codec_mismatch"


def test_auth_required(debugger):
    out = debugger.diagnose(_by_id("SIP-T11"))
    assert out["diagnosis"] == "proxy_authentication_required"


def test_every_diagnosis_cites_a_kb_doc(debugger):
    for trace in TRACES:
        out = debugger.diagnose(trace)
        assert out["citations"], trace["trace_id"]
        assert any(f"[{c}]" in out["explanation"] for c in out["citations"])
