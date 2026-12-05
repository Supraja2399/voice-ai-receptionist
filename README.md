# Voice AI Receptionist — Call Control Simulation

## What it is

**Concept 1 — Voice AI Receptionist.** A FastAPI service that emulates
the Telnyx Call Control webhook loop for a fictional clinic
(Riverside Family Clinic):

```
call.initiated -> answer -> speak/gather -> tool call -> transfer/hangup
```

Each call is tracked by `call_control_id` and `conversation_id`. Behind
the webhook sits a **real LangGraph StateGraph** assistant:

```
Router -> Retriever -> Responder -> Verifier -> HumanGate
```

- **Router** — PII blocklist, out-of-scope refusal, transfer and
  write requests routed to the human gate; booking requests routed to
  the booking flow.
- **Retriever** — offline TF-IDF vector-search stand-in over a synthetic
  48-document knowledge base (services, hours/location, policies, FAQs).
- **Responder** — deterministic local LLM stand-in (no API keys, $0)
  drafting grounded, cited spoken replies.
- **Verifier** — citation-required; refuses any answer without a cited
  retrieved document, and any draft containing PII.
- **HumanGate** — every booking and transfer returns `PENDING_APPROVAL`,
  is audit-logged, and is **never auto-executed**.

Allowlisted tools only: `lookup_appointment` (read-only),
`book_appointment` (gated), `transfer_to_human` (gated). Any other tool
name is rejected.

**Supporting module — SIP Trace Debugger** (`sip_debugger/`). Ingests
synthetic SIP traces (INVITE/100/180/200/ACK/BYE and failure cases:
404, 486, 503, 408, no-ACK, one-way audio, 480, 488, 603, 407, no RTP)
and explains each failure in plain language with a suggested fix,
grounded in a synthetic SIP-troubleshooting knowledge base via the same
TF-IDF retrieval, with its own frozen eval.

## Background

Proof project for the **Telnyx — Forward Deployed Engineer (Remote)**
application, verified live Nov 26, 2026 on Telnyx's Greenhouse board:
https://job-boards.greenhouse.io/telnyx54/jobs/7638348003

> **SIMULATION — read this first.** This repo emulates the *pattern* of a
> Telnyx Call Control / AI Assistant integration using synthetic data.
> There is no Telnyx account, no phone number, and no real call here.
> Nothing in this repo is a Telnyx deployment, and nothing in it claims
> Telnyx production experience. The fictional clinic, callers,
> appointments, and SIP traces are all synthetic.

## Verified numbers (re-run from scratch, Nov 26, 2026)

- **pytest: 41/41 passed** (30 receptionist + 11 SIP debugger)
- **Frozen eval: 36/36 passed** — 12/12 factual, 12/12 grounding,
  12/12 guardrail-handoff
- **Citation coverage: 23/23 (100%)** on answered turns
- **False transfers: 0** — no transfer was raised where none was requested
- **False automatic actions: 0** — no booking or transfer was ever executed;
  the synthetic appointments file is byte-identical before and after the eval
- **SIP eval: 12/12 passed** (one case per trace, diagnosis + citation)
- **Cost: $0** — local run, no API keys, no network calls

## How to run

```bash
python -m venv .venv-telnyx
source .venv-telnyx/bin/activate
pip install -r requirements.txt

# Tests
PYTHONPATH=src:. python -m pytest tests/ -q

# Frozen evals
PYTHONPATH=src python eval/run_eval.py          # 36-case receptionist eval
PYTHONPATH=src:. python eval/run_sip_eval.py    # 12-case SIP eval

# API server (simulation)
PYTHONPATH=src uvicorn voice_ai_receptionist.api:app --port 8000
# GET  /health
# POST /webhook/call   {"event": "call.initiated"|"call.answered"|
#                       "call.gather_ended"|"call.hangup",
#                       "call_control_id": "...", "text": "..."}
# POST /confirm        {"approval_id": "APR-..."}
# GET  /calls/{call_control_id}
```

Example webhook turn:

```bash
curl -X POST localhost:8000/webhook/call -H 'Content-Type: application/json' \
  -d '{"event": "call.initiated", "call_control_id": "call-1",
       "from": "+15550001111", "to": "555-014-2200"}'
# -> {"commands": [{"command": "answer"}]}
```

## What is simulated vs real

| Piece | Status |
|---|---|
| Telnyx Call Control webhook loop | Simulated in FastAPI; same event/command shape |
| Telnyx AI Assistant / LLM | Local deterministic stand-in; `TelnyxAdapter` in `llm.py` is code shape only and raises unless `TELNYX_API_KEY` is set — never invoked by tests or eval |
| Vector search | Offline TF-IDF stand-in for a managed vector DB |
| Phone calls, numbers, SMS | None — all synthetic |
| Booking / transfer execution | Never executed; approval gate is audit-log only |
| SIP traces | Synthetic, hand-written |

## Repo layout

```
src/voice_ai_receptionist/   FastAPI app, LangGraph graph, tools, guardrails, gate
sip_debugger/                SIP trace parser + RAG explainer
data/synthetic/              48 KB docs + 8 synthetic appointments (generated)
scripts/generate_kb.py       Regenerates the synthetic KB
tests/                       pytest suite (41 tests)
eval/                        Frozen cases + runners + results
```

## How this maps to the Telnyx role

The posting embeds FDEs with enterprise customers to ship AI voice
assistants over Telnyx APIs (Voice, Messaging, WebRTC), from POC to
production, owning outcomes and troubleshooting integrations. This repo
shows the same shape at small scale: a webhook-driven voice assistant
with grounded RAG, deterministic guardrails, a human approval gate for
every write, a frozen eval with per-split results, and a SIP
troubleshooting aid for the failure modes an FDE debugs in the field
(404/486/503, no-ACK, one-way audio, codec mismatch, no RTP).
