"""Contrats des carnets de métaux et de leur normalisation."""

from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from connectors.binance import BinanceConnector
from connectors.bitmart import BASE_URL, BitmartConnector
from core.models import OrderBookSnapshot
from engine.metals import METAL_MARKETS, ounce_ratios
from main import fetch_all, parse_args
from tests.fakes import (
    FakeAiohttpSession,
    FakeResponse,
    as_client_session,
    make_level,
    make_snapshot,
)


@pytest.mark.asyncio
async def test_bitmart_depth_uses_native_symbol_and_timestamp() -> None:
    payload = {
        "code": 1000,
        "data": {
            "symbol": "KAG_USDT",
            "ts": "1795988153561",
            "bids": [["44.99", "10"]],
            "asks": [["45.01", "12"]],
        },
    }
    session = FakeAiohttpSession([FakeResponse(payload)])
    connector = BitmartConnector(as_client_session(session), depth=100)
    book = await connector.fetch_orderbook("KAG/USDT")

    assert BitmartConnector.to_canonical_pair("KAG_USDT") == book.pair
    assert book.top_bid == Decimal("44.99")
    assert book.top_ask == Decimal("45.01")
    assert book.exchange_ts == datetime.fromtimestamp(1795988153.561, tz=UTC)
    assert session.calls[0] == {
        "url": BASE_URL,
        "params": {"symbol": "KAG_USDT", "limit": "50"},
    }


@pytest.mark.asyncio
async def test_bitmart_rejects_wrong_symbol() -> None:
    session = FakeAiohttpSession([FakeResponse({"code": 1000, "data": {"symbol": "PAXG_USDT"}})])
    connector = BitmartConnector(as_client_session(session))
    with pytest.raises(ValueError, match="KAG/USDT"):
        await connector.fetch_orderbook("KAG/USDT")


@pytest.mark.asyncio
async def test_metals_adds_markets_without_duplicate_or_unlisted_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = as_client_session(FakeAiohttpSession([]))
    binance = BinanceConnector(session)
    bitmart = BitmartConnector(session)
    binance_fetch = AsyncMock(return_value=make_snapshot(exchange="binance"))
    bitmart_fetch = AsyncMock(return_value=make_snapshot(exchange="bitmart"))
    monkeypatch.setattr(binance, "fetch_orderbook", binance_fetch)
    monkeypatch.setattr(bitmart, "fetch_orderbook", bitmart_fetch)

    assert not parse_args([]).metals
    assert parse_args(["--metals"]).metals
    await fetch_all(
        {"binance": binance, "bitmart": bitmart},
        ["BTC/USDT", "PAXG/USDT"],
        METAL_MARKETS,
    )

    assert [call.args[0] for call in binance_fetch.await_args_list] == ["BTC/USDT", "PAXG/USDT"]
    assert [call.args[0] for call in bitmart_fetch.await_args_list] == list(
        METAL_MARKETS["bitmart"]
    )


def test_metal_ratio_normalizes_grams_and_keeps_quotes_separate() -> None:
    def book(pair: str, mid: int) -> OrderBookSnapshot:
        level = make_level(mid, 2)
        return make_snapshot([level], [level], pair=pair)

    assert list(
        ounce_ratios([book("KAG/USDT", 40), book("KAU/USDT", 100), book("PAXG/USD", 3300)])
    ) == [("KAG", "KAU", "USDT", Decimal(40) / Decimal("3110.3476800"))]
