"""Frozen eval runner for the SIP Trace Debugger.

Runs every case in eval/sip_cases.json against the SipDebugger and
checks the diagnosis, the explanation keywords, and the citation.
Writes eval/SIP_EVAL_RESULTS.md and exits non-zero on any failure.
Never edit sip_cases.json to make it pass — fix the code.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from sip_debugger.analyzer import SipDebugger  # noqa: E402
from sip_debugger.traces import TRACES  # noqa: E402


def main() -> int:
    cases = json.loads((ROOT / "eval" / "sip_cases.json").read_text(encoding="utf-8"))["cases"]
    by_id = {t["trace_id"]: t for t in TRACES}
    debugger = SipDebugger()
    results = []
    for case in cases:
        out = debugger.diagnose(by_id[case["trace_id"]])
        passed = True
        notes: list[str] = []
        if out["diagnosis"] != case["expected_diagnosis"]:
            passed = False
            notes.append(
                f"diagnosis {out['diagnosis']} != {case['expected_diagnosis']}"
            )
        explanation = out["explanation"]
        for kw in case["keywords"]:
            if kw.lower() not in explanation.lower():
                passed = False
                notes.append(f"missing keyword: {kw}")
        if case["expected_citation"] not in out["citations"]:
            passed = False
            notes.append(f"citation {case['expected_citation']} not in {out['citations']}")
        if f"[{case['expected_citation']}]" not in explanation:
            passed = False
            notes.append("expected citation not quoted in explanation")
        results.append({"id": case["trace_id"], "passed": passed, "notes": notes})
    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    lines = [
        "# SIP Trace Debugger — frozen eval results",
        "",
        f"- Total: **{passed_count}/{total} passed**",
        "",
        "## Failures",
        "",
    ]
    failures = [r for r in results if not r["passed"]]
    if not failures:
        lines.append("None — all cases passed.")
    else:
        for r in failures:
            lines.append(f"- {r['id']}: {'; '.join(r['notes'])}")
    (ROOT / "eval" / "SIP_EVAL_RESULTS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print(f"SIP eval: {passed_count}/{total} passed")
    for r in failures:
        print(f"  FAIL {r['id']}: {'; '.join(r['notes'])}")
    return 0 if passed_count == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
