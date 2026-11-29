"""Marchés au comptant et comparaison de l’or et de l’argent par once troy."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from decimal import Decimal
from statistics import median

from core.models import OrderBookSnapshot

METAL_MARKETS = {
    "binance": ("PAXG/USDT",),
    "bitmart": ("PAXG/USDT", "XAUT/USDT", "KAU/USDT", "KAG/USDT"),
    "bybit": ("XAUT/USDT",),
    "gate": ("PAXG/USDT", "XAUT/USDT"),
    "kraken": ("PAXG/USD", "XAUT/USD", "XAUT/USDT", "BTC/USD"),
}
GOLD_TOKENS_PER_OUNCE = {
    "PAXG": Decimal(1),
    "XAUT": Decimal(1),
    "KAU": Decimal("31.1034768"),
    "EXAU": Decimal(1),
}
SILVER_TOKENS_PER_OUNCE = {"KAG": Decimal(1), "EXAG": Decimal(1)}
METAL_TOKENS_PER_OUNCE = GOLD_TOKENS_PER_OUNCE | SILVER_TOKENS_PER_OUNCE


def ounce_ratios(
    books: Iterable[OrderBookSnapshot],
) -> Iterator[tuple[str, str, str, Decimal]]:
    """Indicative silver/gold ratios from median mids with a common quote."""
    prices: dict[str, dict[str, list[Decimal]]] = defaultdict(lambda: defaultdict(list))
    for book in books:
        base, quote = book.pair.split("/")
        mid = book.mid_price
        if mid is not None and base in METAL_TOKENS_PER_OUNCE:
            prices[quote][base].append(mid * METAL_TOKENS_PER_OUNCE[base])

    for quote, tokens in sorted(prices.items()):
        mids = {token: median(values) for token, values in tokens.items()}
        for silver in sorted(mids.keys() & SILVER_TOKENS_PER_OUNCE.keys()):
            for gold in sorted(mids.keys() & GOLD_TOKENS_PER_OUNCE.keys()):
                yield silver, gold, quote, mids[silver] / mids[gold]
