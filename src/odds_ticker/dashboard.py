"""Terminal dashboard rendering with Rich."""

from __future__ import annotations

import time
from datetime import datetime

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .api import PolymarketClient
from .models import Event, Market


def format_volume(vol: float) -> str:
    """Format volume as human-readable string."""
    if vol >= 1_000_000:
        return f"${vol / 1_000_000:.1f}M"
    elif vol >= 1_000:
        return f"${vol / 1_000:.0f}K"
    return f"${vol:.0f}"


def price_color(price: float) -> str:
    """Return color based on probability strength."""
    if price >= 0.75:
        return "bold green"
    elif price >= 0.5:
        return "green"
    elif price >= 0.25:
        return "yellow"
    return "red"


def trend_style(trend: str) -> str:
    """Return style for trend indicator."""
    if trend == "▲":
        return "bold green"
    elif trend == "▼":
        return "bold red"
    return "dim"


def build_header(last_updated: datetime | None = None, next_refresh: int = 0) -> Panel:
    """Build the Bloomberg-style header panel."""
    now = last_updated or datetime.now()
    header = Text()
    header.append("ODDS TICKER ", style="bold white on dark_green")
    header.append(
        f"  Polymarket Dashboard  |  Last updated: {now:%H:%M:%S}  |  Next refresh: {next_refresh}s",
        style="bold green",
    )
    return Panel(header, style="bold green on black")


def build_market_table(markets: list[Market], max_rows: int = 25) -> Panel:
    """Build the main market table."""
    table = Table(
        show_header=True,
        header_style="bold white on dark_blue",
        expand=True,
        border_style="dim blue",
    )
    table.add_column("#", width=3, justify="right")
    table.add_column("Market", ratio=3)
    table.add_column("Yes", width=8, justify="right")
    table.add_column("No", width=8, justify="right")
    table.add_column("Volume", width=10, justify="right")
    table.add_column("Trend", width=5, justify="center")
    table.add_column("Sparkline", ratio=2)

    for i, market in enumerate(markets[:max_rows], 1):
        yes_pct = f"{market.yes_price * 100:.1f}%"
        no_pct = f"{market.no_price * 100:.1f}%"
        vol_str = format_volume(market.volume)

        yes_style = price_color(market.yes_price)
        no_style = price_color(market.no_price)

        # Truncate question if too long
        question = market.question
        if len(question) > 50:
            question = question[:47] + "..."

        table.add_row(
            str(i),
            question,
            Text(yes_pct, style=yes_style),
            Text(no_pct, style=no_style),
            Text(vol_str, style="cyan"),
            Text(market.trend, style=trend_style(market.trend)),
            Text(market.sparkline, style="dim green"),
        )

    return Panel(table, title="[bold white]Top Markets[/]", border_style="green")


def build_event_summary(events: list[Event]) -> Panel:
    """Build a compact event summary panel."""
    text = Text()
    text.append(f"  {len(events)} events loaded\n", style="dim")
    total_vol = sum(e.volume for e in events)
    text.append(f"  Total volume: {format_volume(total_vol)}\n\n", style="cyan")

    for event in events[:5]:
        text.append(f"  ▸ {event.title}\n", style="bold white")
        for m in event.markets[:2]:
            yes_pct = f"{m.yes_price * 100:.1f}%"
            text.append(f"    {m.question[:45]} → ", style="dim")
            text.append(yes_pct, style=price_color(m.yes_price))
            text.append(f" Yes  [{format_volume(m.volume)}]\n", style="dim")

    return Panel(text, title="[bold white]Events[/]", border_style="dim blue")


def build_error_panel(error: str) -> Panel:
    """Build an error display panel."""
    return Panel(
        Text(f"  ERROR: {error}\n\n  Retrying...", style="bold red"),
        title="[bold red]Connection Error[/]",
        border_style="red",
    )


def _render(markets: list[Market], events: list[Event], error: str | None, refresh_seconds: int, last_updated: datetime | None):
    """Build the full dashboard layout."""
    if error:
        return build_error_panel(error)

    now = last_updated or datetime.now()
    elapsed = (datetime.now() - now).total_seconds() if last_updated else refresh_seconds
    next_refresh = max(0, int(refresh_seconds - elapsed))

    header = build_header(now, next_refresh)
    market_panel = build_market_table(markets)
    event_panel = build_event_summary(events)

    from rich.layout import Layout
    layout = Layout()
    layout.split_column(
        Layout(header, size=3),
        Layout(market_panel, ratio=3),
        Layout(event_panel, size=15),
    )
    return layout


def run_dashboard(
    limit: int = 20,
    tag: str | None = None,
    refresh_seconds: int = 30,
    interval: str = "1d",
    fidelity: int = 20,
    no_history: bool = False,
) -> None:
    """Run the live-updating dashboard."""
    console = Console()
    client = PolymarketClient()

    markets: list[Market] = []
    events: list[Event] = []
    last_updated: datetime | None = None
    error: str | None = None

    def refresh():
        nonlocal markets, events, last_updated, error
        try:
            events = client.fetch_top_events(limit=limit, tag=tag)
            markets = []
            for event in events:
                markets.extend(event.markets)
            if not no_history:
                client.enrich_with_history(markets, interval=interval, fidelity=fidelity)
            last_updated = datetime.now()
            error = None
        except Exception as e:
            error = str(e)

    # Initial load
    status_msg = "Fetching Polymarket data..." if no_history else "Fetching markets + price history..."
    with console.status(f"[bold green]{status_msg}", spinner="dots"):
        refresh()

    if error:
        console.print(build_error_panel(error))
        client.close()
        return

    # Live display
    with Live(
        _render(markets, events, error, refresh_seconds, last_updated),
        console=console,
        refresh_per_second=1,
        screen=True,
    ) as live:
        deadline = time.time() + refresh_seconds
        while True:
            try:
                now = time.time()
                if now >= deadline:
                    refresh()
                    deadline = now + refresh_seconds
                live.update(_render(markets, events, error, refresh_seconds, last_updated))
                time.sleep(0.5)
            except KeyboardInterrupt:
                console.print("\n[bold yellow]Goodbye![/]")
                client.close()
                break
