"""Shared test setup. pytest reads this file automatically.

The tests need no network and no API key: saved API responses are in
tests/fixtures/, and the `responses` library stands in for the server.
"""

import json
import pathlib

import pytest

from nysenate_openleg.client import OpenLegClient

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


@pytest.fixture
def load():
    """Return a function that reads one saved API response from tests/fixtures."""

    def _load(name):
        return json.loads((FIXTURES / name).read_text())

    return _load


@pytest.fixture
def client(monkeypatch):
    """A client with a fake key, so tests never need the real one."""
    monkeypatch.setenv("NYSENATE_API_KEY", "test-key")
    return OpenLegClient(min_interval=0)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Skip time.sleep, so retry tests run instantly. Returns the waits."""
    waits = []
    monkeypatch.setattr("time.sleep", lambda seconds: waits.append(seconds))
    return waits
