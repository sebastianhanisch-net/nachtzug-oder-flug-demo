"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nzf_model import Params  # noqa: E402


@pytest.fixture
def mini():
    """D = 900 km, Zeitwert 30, Schlafwert 1, Zugschlaf 0,7, Bett 1, Hotel 90, Nachtzugpreis = Flugpreis (150 €)."""
    return Params()
