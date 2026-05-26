# odds-ticker 📈

> Terminal dashboard for Polymarket prediction markets. Looks like Bloomberg, trades on vibes.

## What it does

Monitors Polymarket's top markets by volume, shows real-time Yes/No prices as probabilities, and renders sparkline charts of price history — all in your terminal with a Bloomberg-terminal-green aesthetic.

## Quick start

```bash
pip install -e .
odds-ticker
```

Or run without installing:

```bash
python -m odds_ticker
```

## Features

- **Live market feed** — Top markets ranked by volume, auto-refreshing
- **Yes/No prices** — Displayed as percentages (Polymarket prices = probabilities)
- **Sparklines** — Mini price history charts for each market
- **Color-coded** — Green for rising odds, red for falling
- **Zero config** — Uses Polymarket's public APIs, no API key needed

## Filters

```bash
# Top 20 markets (default)
odds-ticker

# Custom limit
odds-ticker --limit 50

# Filter by category tag
odds-ticker --tag politics

# Refresh interval in seconds (default: 30)
odds-ticker --refresh 60
```

## APIs Used

- [Gamma API](https://gamma-api.polymarket.com) — Market discovery
- [CLOB API](https://clob.polymarket.com) — Price history and real-time data

All endpoints are public and require no authentication.

## Requirements

- Python 3.10+
- [Rich](https://github.com/Textualize/rich) — Terminal formatting
- [httpx](https://github.com/encode/httpx) — Async HTTP client

## License

MIT
