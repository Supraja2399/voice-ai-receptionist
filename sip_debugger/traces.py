"""Synthetic SIP traces for the SIP Trace Debugger.

All traces are synthetic: fictional numbers, domains, and call IDs.
Each trace is a list of SIP message summaries plus RTP observations.
"""
from __future__ import annotations

TRACES = [
    {
        "trace_id": "SIP-T01",
        "title": "Normal completed call",
        "messages": [
            "INVITE sip:+15550001111@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 180 Ringing",
            "SIP/2.0 200 OK",
            "ACK sip:+15550001111@sip.riverside.example SIP/2.0",
            "RTP: two-way media flowing, 8 kHz G.711",
            "BYE sip:+15550001111@sip.riverside.example SIP/2.0",
            "SIP/2.0 200 OK",
        ],
    },
    {
        "trace_id": "SIP-T02",
        "title": "404 Not Found — unregistered number",
        "messages": [
            "INVITE sip:+15550009999@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 404 Not Found",
            "ACK sip:+15550009999@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T03",
        "title": "486 Busy Here",
        "messages": [
            "INVITE sip:+15550002222@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 180 Ringing",
            "SIP/2.0 486 Busy Here",
            "ACK sip:+15550002222@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T04",
        "title": "503 Service Unavailable",
        "messages": [
            "INVITE sip:+15550003333@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 503 Service Unavailable",
            "ACK sip:+15550003333@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T05",
        "title": "408 Request Timeout",
        "messages": [
            "INVITE sip:+15550004444@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 408 Request Timeout",
            "ACK sip:+15550004444@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T06",
        "title": "No ACK after 200 OK — call drops",
        "messages": [
            "INVITE sip:+15550005555@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 180 Ringing",
            "SIP/2.0 200 OK",
            "SIP/2.0 200 OK (retransmitted, no ACK received)",
            "Call torn down after 32 seconds with no ACK",
        ],
    },
    {
        "trace_id": "SIP-T07",
        "title": "One-way audio",
        "messages": [
            "INVITE sip:+15550006666@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 180 Ringing",
            "SIP/2.0 200 OK",
            "ACK sip:+15550006666@sip.riverside.example SIP/2.0",
            "RTP: inbound audio only, no outbound RTP packets",
            "BYE sip:+15550006666@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T08",
        "title": "480 Temporarily Unavailable",
        "messages": [
            "INVITE sip:+15550007777@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 480 Temporarily Unavailable",
            "ACK sip:+15550007777@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T09",
        "title": "488 Not Acceptable Here — codec mismatch",
        "messages": [
            "INVITE sip:+15550008888@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 488 Not Acceptable Here",
            "ACK sip:+15550008888@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T10",
        "title": "603 Decline",
        "messages": [
            "INVITE sip:+15550001234@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 180 Ringing",
            "SIP/2.0 603 Decline",
            "ACK sip:+15550001234@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T11",
        "title": "407 Proxy Authentication Required",
        "messages": [
            "INVITE sip:+15550004321@sip.riverside.example SIP/2.0",
            "SIP/2.0 407 Proxy Authentication Required",
            "ACK sip:+15550004321@sip.riverside.example SIP/2.0",
        ],
    },
    {
        "trace_id": "SIP-T12",
        "title": "No media — 200 OK but no RTP",
        "messages": [
            "INVITE sip:+15550005678@sip.riverside.example SIP/2.0",
            "SIP/2.0 100 Trying",
            "SIP/2.0 180 Ringing",
            "SIP/2.0 200 OK",
            "ACK sip:+15550005678@sip.riverside.example SIP/2.0",
            "RTP: no RTP packets in either direction for 10 seconds",
            "BYE sip:+15550005678@sip.riverside.example SIP/2.0",
        ],
    },
]
