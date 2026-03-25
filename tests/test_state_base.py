"""
Tests for BaseStateAdapter ABC and the state registry.
"""

import pytest
from pipeline.states.base import BaseStateAdapter


# ---------------------------------------------------------------------------
# Helpers — minimal concrete implementations for testing
# ---------------------------------------------------------------------------

class _FullAdapter(BaseStateAdapter):
    """A fully implemented adapter used to verify the happy path."""

    state_code = "XX"
    state_name = "Test State"

    def parse_birth_report(self) -> list[dict]:
        return [{"source": "birth", "value": 1}]

    def parse_medicaid_data(self) -> list[dict]:
        return [{"source": "medicaid", "value": 2}]

    def get_state_config(self) -> dict:
        return {"state_code": "XX", "state_name": "Test State"}

    def get_facility_crosswalk(self) -> dict:
        return {"Test Hospital": "CCN-001"}


class _PartialAdapter(BaseStateAdapter):
    """Missing parse_medicaid_data — should raise TypeError on instantiation."""

    state_code = "YY"
    state_name = "Partial State"

    def parse_birth_report(self) -> list[dict]:
        return []

    # parse_medicaid_data NOT implemented
    def get_state_config(self) -> dict:
        return {}

    def get_facility_crosswalk(self) -> dict:
        return {}


class _BirthErrorAdapter(BaseStateAdapter):
    """parse_birth_report raises — run() must still return medicaid records."""

    state_code = "ZZ"
    state_name = "Error State"

    def parse_birth_report(self) -> list[dict]:
        raise RuntimeError("simulated birth report failure")

    def parse_medicaid_data(self) -> list[dict]:
        return [{"source": "medicaid", "ok": True}]

    def get_state_config(self) -> dict:
        return {}

    def get_facility_crosswalk(self) -> dict:
        return {}


# ---------------------------------------------------------------------------
# Abstract enforcement
# ---------------------------------------------------------------------------

def test_base_is_abstract():
    """BaseStateAdapter itself cannot be instantiated."""
    with pytest.raises(TypeError):
        BaseStateAdapter()  # type: ignore[abstract]


def test_incomplete_adapter_raises():
    """An adapter missing abstract methods raises TypeError on instantiation."""
    with pytest.raises(TypeError):
        _PartialAdapter()  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# Concrete adapter — basic behaviour
# ---------------------------------------------------------------------------

def test_full_adapter_instantiates():
    adapter = _FullAdapter()
    assert adapter.state_code == "XX"
    assert adapter.state_name == "Test State"


def test_full_adapter_parse_birth_report():
    adapter = _FullAdapter()
    records = adapter.parse_birth_report()
    assert isinstance(records, list)
    assert len(records) == 1
    assert records[0]["source"] == "birth"


def test_full_adapter_parse_medicaid_data():
    adapter = _FullAdapter()
    records = adapter.parse_medicaid_data()
    assert isinstance(records, list)
    assert len(records) == 1
    assert records[0]["source"] == "medicaid"


def test_full_adapter_get_state_config():
    adapter = _FullAdapter()
    config = adapter.get_state_config()
    assert config["state_code"] == "XX"


def test_full_adapter_get_facility_crosswalk():
    adapter = _FullAdapter()
    cw = adapter.get_facility_crosswalk()
    assert "Test Hospital" in cw


# ---------------------------------------------------------------------------
# run() — combines both sources
# ---------------------------------------------------------------------------

def test_run_combines_both_sources():
    adapter = _FullAdapter()
    records = adapter.run()
    # Should include one from birth + one from medicaid
    assert len(records) == 2
    sources = {r["source"] for r in records}
    assert "birth" in sources
    assert "medicaid" in sources


def test_run_handles_birth_report_error():
    """If parse_birth_report raises, run() still returns medicaid records."""
    adapter = _BirthErrorAdapter()
    records = adapter.run()
    assert len(records) == 1
    assert records[0]["source"] == "medicaid"


def test_run_handles_both_errors():
    """If both parsers raise, run() returns an empty list (no exception)."""

    class _BothErrorAdapter(BaseStateAdapter):
        state_code = "WW"
        state_name = "Both Error State"

        def parse_birth_report(self) -> list[dict]:
            raise RuntimeError("birth error")

        def parse_medicaid_data(self) -> list[dict]:
            raise RuntimeError("medicaid error")

        def get_state_config(self) -> dict:
            return {}

        def get_facility_crosswalk(self) -> dict:
            return {}

    adapter = _BothErrorAdapter()
    records = adapter.run()
    assert records == []


# ---------------------------------------------------------------------------
# State registry
# ---------------------------------------------------------------------------

def test_list_active_states_returns_list():
    from pipeline.states import list_active_states
    states = list_active_states()
    assert isinstance(states, list)


def test_get_state_adapter_unknown_raises():
    from pipeline.states import get_state_adapter
    with pytest.raises(KeyError):
        get_state_adapter("ZZ_UNKNOWN_STATE")
