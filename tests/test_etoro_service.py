import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.etoro import etoro_service

def test_get_instruments():
    mock_response = [{"id": 1, "symbol": "AAPL"}]
    mock_client = AsyncMock()
    mock_client.get.return_value.json = MagicMock(return_value=mock_response)
    mock_client.get.return_value.raise_for_status = MagicMock()
    mock_context = AsyncMock()
    mock_context.__aenter__.return_value = mock_client
    mock_context.__aexit__.return_value = False
    with patch("httpx.AsyncClient", return_value=mock_context):
        instruments = asyncio.run(etoro_service.get_instruments())

    assert instruments == mock_response
    mock_client.get.assert_awaited_once()

def test_get_account_balance():
    balance = asyncio.run(etoro_service.get_account_balance())
    assert balance["equity"] == 10000.0
