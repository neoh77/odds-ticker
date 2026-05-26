"""Data models for Polymarket market data."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PricePoint:
    """A single point in price history."""
    timestamp: datetime
    price: float


@dataclass
class Market:
    """A single Polymarket market (binary outcome)."""
    id: str
    question: str
    slug: str
    yes_price: float
    no_price: float
    volume: float
    liquidity: float = 0.0
    condition_id: str = ""
    clob_token_ids: list[str] = field(default_factory=list)
    active: bool = True
    closed: bool = False
    category: str = ""
    end_date: str = ""
    price_history: list[PricePoint] = field(default_factory=list)

    @property
    def sparkline(self) -> str:
        """Generate a sparkline string from price history."""
        if not self.price_history:
            return "—"
        bars = "▁▂▃▄▅▆▇█"
        prices = [p.price for p in self.price_history[-20:]]
        min_p = min(prices)
        max_p = max(prices)
        if max_p - min_p < 0.001:
            return "━" * len(prices)
        return "".join(
            bars[int((p - min_p) / (max_p - min_p) * (len(bars) - 1))]
            for p in prices
        )

    @property
    def trend(self) -> str:
        """Return trend indicator based on recent price movement."""
        if len(self.price_history) < 2:
            return " "
        old = self.price_history[-2].price
        new = self.price_history[-1].price
        diff = new - old
        if diff > 0.02:
            return "▲"
        elif diff < -0.02:
            return "▼"
        return "▬"


@dataclass
class Event:
    """A Polymarket event containing one or more markets."""
    id: str
    title: str
    slug: str
    volume: float
    markets: list[Market] = field(default_factory=list)
