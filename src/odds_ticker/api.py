"""Polymarket API client for Gamma, CLOB, and Data endpoints."""

from __future__ import annotations

import json
import logging
from datetime import datetime

import httpx

from .models import Event, Market, PricePoint

logger = logging.getLogger(__name__)

GAMMA_BASE = "https://gamma-api.polymarket.com"
CLOB_BASE = "https://clob.polymarket.com"
DATA_BASE = "https://data-api.polymarket.com"


class PolymarketClient:
    """Read-only client for Polymarket public APIs."""

    def __init__(self, timeout: float = 10.0):
        self.gamma = httpx.Client(base_url=GAMMA_BASE, timeout=timeout)
        self.clob = httpx.Client(base_url=CLOB_BASE, timeout=timeout)
        self.data = httpx.Client(base_url=DATA_BASE, timeout=timeout)

    def close(self):
        self.gamma.close()
        self.clob.close()
        self.data.close()

    def fetch_top_events(self, limit: int = 20, tag: str | None = None) -> list[Event]:
        """Fetch top events by volume from Gamma API."""
        params: dict = {
            "limit": str(limit),
            "active": "true",
            "closed": "false",
            "order": "volume",
            "ascending": "false",
        }
        if tag:
            params["tag"] = tag

        resp = self.gamma.get("/events", params=params)
        resp.raise_for_status()
        events_data = resp.json()

        events = []
        for ed in events_data:
            markets = []
            for md in ed.get("markets", []):
                try:
                    outcome_prices = json.loads(md.get("outcomePrices", "[]"))
                    clob_token_ids = json.loads(md.get("clobTokenIds", "[]"))
                except (json.JSONDecodeError, TypeError):
                    outcome_prices = ["0.5", "0.5"]
                    clob_token_ids = []

                yes_price = float(outcome_prices[0]) if len(outcome_prices) > 0 else 0.5
                no_price = float(outcome_prices[1]) if len(outcome_prices) > 1 else 1.0 - yes_price

                market = Market(
                    id=md.get("id", ""),
                    question=md.get("question", ""),
                    slug=md.get("slug", ""),
                    yes_price=yes_price,
                    no_price=no_price,
                    volume=float(md.get("volume", 0)),
                    liquidity=float(md.get("liquidity", 0)),
                    condition_id=md.get("conditionId", ""),
                    clob_token_ids=clob_token_ids,
                    active=md.get("active", True),
                    closed=md.get("closed", False),
                    category=md.get("category", ""),
                    end_date=md.get("endDate", ""),
                )
                markets.append(market)

            event = Event(
                id=ed.get("id", ""),
                title=ed.get("title", ""),
                slug=ed.get("slug", ""),
                volume=float(ed.get("volume", 0)),
                markets=markets,
            )
            events.append(event)

        return events

    def fetch_trades(
        self,
        condition_id: str,
        limit: int = 50,
    ) -> list[PricePoint]:
        """Fetch recent trades for a market from Data API. Returns PricePoints."""
        if not condition_id:
            return []

        resp = self.data.get(
            "/trades",
            params={"market": condition_id, "limit": str(limit)},
        )
        if resp.status_code != 200:
            return []

        trades = resp.json()
        if not isinstance(trades, list):
            trades = trades.get("trades", [])

        points = []
        for trade in trades:
            try:
                ts_raw = trade.get("timestamp")
                if isinstance(ts_raw, (int, float)):
                    ts = datetime.fromtimestamp(ts_raw)
                elif isinstance(ts_raw, str) and ts_raw:
                    ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                else:
                    continue
                price = float(trade.get("price", 0))
                if price > 0:
                    points.append(PricePoint(timestamp=ts, price=price))
            except (ValueError, TypeError, OSError):
                continue

        # Sort by time
        points.sort(key=lambda p: p.timestamp)
        return points

    def fetch_price_history(
        self,
        condition_id: str,
        interval: str = "1d",
        fidelity: int = 20,
    ) -> list[PricePoint]:
        """Fetch price history. Tries CLOB first, falls back to Data API trades."""
        if not condition_id:
            return []

        # Try CLOB history first
        resp = self.clob.get(
            "/prices-history",
            params={
                "market": condition_id,
                "interval": interval,
                "fidelity": str(fidelity),
            },
        )
        if resp.status_code == 200:
            data = resp.json()
            history = data.get("history", [])
            if history:
                points = []
                for entry in history:
                    try:
                        ts = datetime.fromtimestamp(entry["t"])
                        price = float(entry["p"])
                        points.append(PricePoint(timestamp=ts, price=price))
                    except (KeyError, ValueError, OSError):
                        continue
                if points:
                    return points

        # Fall back to trades from Data API
        trades = self.fetch_trades(condition_id, limit=fidelity * 2)
        if trades:
            # Bin trades into fidelity buckets
            if len(trades) > fidelity:
                step = len(trades) // fidelity
                trades = trades[::step][:fidelity]
            return trades

        return []

    def enrich_with_history(
        self,
        markets: list[Market],
        interval: str = "1d",
        fidelity: int = 20,
        min_volume: float = 1000.0,
    ) -> None:
        """Fetch and attach price history to markets in-place.
        
        Skips markets below min_volume to avoid slow API calls on dead markets.
        """
        eligible = [m for m in markets if m.volume >= min_volume and m.condition_id]
        for market in eligible:
            market.price_history = self.fetch_price_history(
                market.condition_id,
                interval=interval,
                fidelity=fidelity,
            )
