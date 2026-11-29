"""Carnets au comptant de BitMart."""

from __future__ import annotations

from datetime import UTC, datetime

from connectors.base import BaseConnector
from core.models import OrderBookSnapshot

BASE_URL = "https://api-cloud.bitmart.com/spot/quotation/v3/books"


class BitmartConnector(BaseConnector):
    exchange_name = "bitmart"
    quotes = ("USDT",)

    @classmethod
    def to_exchange_symbol(cls, pair: str) -> str:
        return pair.replace("/", "_")

    @classmethod
    def to_canonical_pair(cls, raw: str) -> str:
        return raw.replace("_", "/")

    async def fetch_orderbook(self, pair: str) -> OrderBookSnapshot:
        symbol = self.to_exchange_symbol(pair)
        params = {"symbol": symbol, "limit": str(min(self.depth, 50))}
        payload = await self._get_json(BASE_URL, params)
        book = payload.get("data")
        if (
            payload.get("code") != 1000
            or not isinstance(book, dict)
            or book.get("symbol") != symbol
        ):
            raise ValueError(f"BitMart : carnet indisponible pour {pair}")
        return self._snapshot(
            exchange=self.exchange_name,
            pair=pair,
            raw_bids=book["bids"],
            raw_asks=book["asks"],
            exchange_ts=datetime.fromtimestamp(int(book["ts"]) / 1000, tz=UTC),
        )
