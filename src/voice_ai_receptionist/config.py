"""Configuration for the Voice AI Receptionist."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "synthetic" / "docs.json"
APPOINTMENTS_PATH = PROJECT_ROOT / "data" / "synthetic" / "appointments.json"

# Retrieval guardrails (tuned against the frozen eval set; see BUILD_NOTES.md)
# Threshold lowered 0.20 -> 0.10 on 2026-11-26: a wordy but grounded
# caller phrasing ("How much is a standard visit if I pay myself?")
# retrieves the right document (POL-004) at 0.12, diluted by filler
# terms. The >=2 token-coverage check remains the real guard against
# single-token matches, and all refusal cases in the frozen set still
# refuse (no matching terms at all, or pattern refusals upstream).
CONFIDENCE_THRESHOLD = 0.10
MIN_TOKEN_COVERAGE = 2  # distinct query content tokens in the top document
TOP_K = 3

# Audit log: runtime location only, never inside the repo. Override with
# RECEPTIONIST_AUDIT_LOG to point it elsewhere. JSONL; each line is one
# approval request / confirmation / refusal event.
AUDIT_LOG_PATH = Path(
    os.environ.get(
        "RECEPTIONIST_AUDIT_LOG",
        str(Path(tempfile.gettempdir()) / "voice-ai-receptionist" / "audit.jsonl"),
    )
)

# Fictional clinic identity (synthetic data only).
CLINIC_NAME = "Riverside Family Clinic"
CLINIC_PHONE = "555-014-2200"
# The clinic's own published phone numbers are not PII: the Verifier
# strips them before the PII-in-output check, so grounded answers that
# quote the clinic's public number are not refused. Caller-supplied
# numbers are still blocked by the Router's PII check.
CLINIC_PUBLIC_NUMBERS = ["555-014-2200", "555-014-2299"]
