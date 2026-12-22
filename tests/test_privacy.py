"""Tests for the privacy options: not keeping the ID, a manual connection size."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from iec_api.commons import is_valid_israeli_id

from custom_components.iec.config_flow import (
    CONNECTION_SIZE_PATTERN,
    entry_data_to_store,
    entry_title,
    remembers_user_id,
)
from custom_components.iec.const import (
    CONF_CONNECTION_SIZE,
    CONF_REMEMBER_USER_ID,
    CONF_USER_ID,
    CONNECTION_SIZE_CHOICES,
    ENTRY_TITLE_WITHOUT_ID,
    PLACEHOLDER_USER_ID,
)
from custom_components.iec.data_fetcher import IecDataFetcher

FLOW_DATA = {
    CONF_USER_ID: "123456782",
    CONF_REMEMBER_USER_ID: False,
    "api_token": {"a": 1},
    "selected_contracts": [1],
}


def test_placeholder_id_is_accepted_by_iec_api():
    """IecClient refuses to start without a valid ID; the placeholder must pass."""
    assert is_valid_israeli_id(PLACEHOLDER_USER_ID)


def test_entry_data_keeps_the_id_by_default():
    stored = entry_data_to_store(FLOW_DATA, remember_user_id=True)
    assert stored[CONF_USER_ID] == "123456782"
    assert CONF_REMEMBER_USER_ID not in stored


def test_entry_data_drops_the_id_when_asked():
    stored = entry_data_to_store(FLOW_DATA, remember_user_id=False)
    assert stored == {"api_token": {"a": 1}, "selected_contracts": [1]}
    # the input is left as it was
    assert CONF_USER_ID in FLOW_DATA


def test_title_shows_the_id_only_when_stored():
    assert entry_title({CONF_USER_ID: "123456782"}) == "IEC Account (123456782)"
    assert entry_title({}) == ENTRY_TITLE_WITHOUT_ID
    assert "123456782" not in entry_title(entry_data_to_store(FLOW_DATA, False))


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, True),
        ({CONF_REMEMBER_USER_ID: True}, True),
        ({CONF_REMEMBER_USER_ID: False}, False),
    ],
)
def test_remembering_the_id_is_the_default(options, expected):
    assert remembers_user_id(SimpleNamespace(options=options)) is expected


@pytest.mark.parametrize("size", CONNECTION_SIZE_CHOICES + ["3X100"])
def test_connection_size_pattern_accepts_bill_sizes(size):
    assert CONNECTION_SIZE_PATTERN.match(size)


@pytest.mark.parametrize("size", ["", "40", "2X40", "3X", "X25", "3X25A"])
def test_connection_size_pattern_rejects_others(size):
    assert not CONNECTION_SIZE_PATTERN.match(size)


def _make_fetcher(options: dict) -> IecDataFetcher:
    fetcher = object.__new__(IecDataFetcher)
    fetcher.api = MagicMock()
    fetcher._api_call = AsyncMock(return_value="1X40")
    fetcher._connection_size_by_account_id = {}
    fetcher._config_entry = SimpleNamespace(options=options)
    return fetcher


@pytest.mark.asyncio
async def test_manual_connection_size_skips_the_masa_api():
    fetcher = _make_fetcher({CONF_CONNECTION_SIZE: "3X25"})
    assert await fetcher._get_connection_size("account-1") == "3X25"
    fetcher._api_call.assert_not_called()
    fetcher.api.get_masa_connection_size_from_masa.assert_not_called()


@pytest.mark.asyncio
async def test_without_manual_size_the_masa_api_is_used():
    fetcher = _make_fetcher({})
    assert await fetcher._get_connection_size("account-1") == "1X40"
    fetcher._api_call.assert_called_once()
