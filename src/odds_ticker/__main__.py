"""odds-ticker CLI entry point."""

from __future__ import annotations

import argparse
import sys

from .dashboard import run_dashboard


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="odds-ticker",
        description="Terminal dashboard for Polymarket prediction markets",
    )
    parser.add_argument(
        "--limit", "-n",
        type=int,
        default=20,
        help="Number of top markets to show (default: 20)",
    )
    parser.add_argument(
        "--tag", "-t",
        type=str,
        default=None,
        help="Filter by category tag slug (e.g. politics, crypto, sports)",
    )
    parser.add_argument(
        "--refresh", "-r",
        type=int,
        default=30,
        help="Refresh interval in seconds (default: 30)",
    )
    parser.add_argument(
        "--interval", "-i",
        type=str,
        default="1d",
        choices=["all", "1d", "1w", "1m", "3m", "6m", "1y"],
        help="Price history interval (default: 1d)",
    )
    parser.add_argument(
        "--fidelity", "-f",
        type=int,
        default=20,
        help="Number of sparkline data points (default: 20)",
    )
    parser.add_argument(
        "--no-history",
        action="store_true",
        help="Skip price history/sparklines for faster refresh",
    )

    args = parser.parse_args()

    try:
        run_dashboard(
            limit=args.limit,
            tag=args.tag,
            refresh_seconds=args.refresh,
            interval=args.interval,
            fidelity=args.fidelity,
            no_history=args.no_history,
        )
    except KeyboardInterrupt:
        print("\nGoodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
