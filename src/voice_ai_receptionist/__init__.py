"""Voice AI Receptionist — Telnyx Call Control simulation.

See README.md. This is a local simulation using synthetic data: no
Telnyx account, phone number, or real call is involved.
"""
from .api import create_app
from .graph import VoiceReceptionist

__all__ = ["VoiceReceptionist", "create_app"]
