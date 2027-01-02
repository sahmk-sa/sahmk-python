"""
Command-line interface for the SAHMK Python SDK.
"""

import argparse
import asyncio
import json
import os
import sys

from ._version import __version__
from .client import (
    USER_AGENT,
    HISTORICAL_INTERVAL_ALIASES,
    HISTORICAL_INTERVALS,
    SahmkClient,
    SahmkError,
)


def _compact_arg(parser):
    """Add --compact flag to a parser."""
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Print compact JSON output.",
    )


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="sahmk",
        description="CLI for the SAHMK Developer API",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"sahmk {__version__}",
    )
    parser.add_argument(
        "--api-key",
        help="SAHMK API key. Defaults to SAHMK_API_KEY environment variable.",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Override API base URL (optional).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    quote_parser = subparsers.add_parser("quote", help="Get a single stock quote.")
    quote_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    _compact_arg(quote_parser)

    quotes_parser = subparsers.add_parser("quotes", help="Get quotes for multiple symbols.")
    quotes_parser.add_argument(
        "symbols",
        help='Comma-separated symbols, e.g. "2222,1120,2010".',
    )
    _compact_arg(quotes_parser)

    market_parser = subparsers.add_parser("market", help="Market overview endpoints.")
    market_parser.add_argument(
        "view",
        choices=["status", "summary", "gainers", "losers", "volume", "value", "sectors"],
        help="Market data view.",
    )
    market_parser.add_argument(
        "--limit",
        type=int,
        help="Optional limit for gainers/losers/volume/value.",
    )
    market_parser.add_argument(
        "--index",
        help='Optional market index: "TASI" or "NOMU" (alias "NOMUC" accepted).',
    )
    _compact_arg(market_parser)

    historical_parser = subparsers.add_parser("historical", help="Get historical OHLCV data.")
    historical_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    historical_parser.add_argument("--from", dest="from_date", help="Start date YYYY-MM-DD.")
    historical_parser.add_argument("--to", dest="to_date", help="End date YYYY-MM-DD.")
    historical_parser.add_argument(
        "--limit", type=int, default=None, help="Max bars to return (default 500, max 2000)."
    )
    historical_parser.add_argument("--offset", type=int, default=None, help="Bars to skip from the start (default 0).")
    historical_parser.add_argument(
        "--interval",
        choices=list(HISTORICAL_INTERVALS) + list(HISTORICAL_INTERVAL_ALIASES),
        help=(
            "Interval: 1min, 5min, 15min, 30min, 60min, 1d, 1w, 1mo "
            "(default 1d). Legacy aliases 30m, 60m, 1m are accepted; "
            "1m means one month, not one minute."
        ),
    )
    historical_parser.add_argument(
        "--adjustment",
        choices=["capital", "none"],
        help=(
            "capital (default): prices adjusted for bonus shares, stock splits, and rights "
            "issues; cash dividends are not deducted. none: prices as traded, with no "
            "adjustment. adjusted_close is the capital-adjusted close either way. "
            "1d, 1w, and 1mo only; intraday bars are as traded. "
            "Unavailable symbols return HTTP 422 UNADJUSTED_UNAVAILABLE."
        ),
    )
    _compact_arg(historical_parser)

    companies_parser = subparsers.add_parser("companies", help="Search the company directory and find symbols.")
    companies_parser.add_argument("--search", default=None, help="Match on symbol or name.")
    companies_parser.add_argument("--market", default=None, help='Market filter: "TASI" or "NOMU".')
    companies_parser.add_argument(
        "--accumulated-losses",
        dest="accumulated_losses",
        default=None,
        help=(
            'Accumulated-loss filter: "flagged", "not_flagged", "unknown", '
            '"not_applicable", "20_35", "35_50", or "50_plus".'
        ),
    )
    companies_parser.add_argument(
        "--include-inactive",
        dest="include_inactive",
        action="store_true",
        help="Also list delisted and transferred symbols (Starter and above).",
    )
    companies_parser.add_argument("--limit", type=int, default=100, help="Page size (default: 100).")
    companies_parser.add_argument("--offset", type=int, default=0, help="Rows to skip (default: 0).")
    _compact_arg(companies_parser)

    company_parser = subparsers.add_parser("company", help="Get company info (tiered by plan).")
    company_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    _compact_arg(company_parser)

    financials_parser = subparsers.add_parser("financials", help="Get financial statements (Starter+ plan).")
    financials_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    _compact_arg(financials_parser)

    ratios_parser = subparsers.add_parser("ratios", help="Get analytics ratios (Starter+ plan, Pro features vary).")
    ratios_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    ratios_parser.add_argument(
        "--history",
        choices=["latest", "3y", "5y", "10y", "max"],
        default="latest",
        help='History window: "latest", "3y", "5y", "10y", or "max".',
    )
    ratios_parser.add_argument(
        "--period",
        choices=["annual", "quarterly"],
        default="annual",
        help='Statement period: "annual" or "quarterly".',
    )
    ratios_parser.add_argument(
        "--metrics",
        choices=["core", "extended"],
        default="core",
        help='Metrics profile: "core" or "extended".',
    )
    _compact_arg(ratios_parser)

    compare_parser = subparsers.add_parser("compare", help="Compare analytics across multiple symbols.")
    compare_parser.add_argument(
        "symbols",
        help='Comma-separated symbols, e.g. "2222,1120,2010".',
    )
    compare_parser.add_argument(
        "--metrics",
        choices=["core", "extended"],
        default="core",
        help='Metrics profile: "core" or "extended".',
    )
    _compact_arg(compare_parser)

    dividends_parser = subparsers.add_parser("dividends", help="Get dividend history and yield (Starter+ plan).")
    dividends_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    dividends_parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="History rows per page (default: 10, max: 50).",
    )
    dividends_parser.add_argument(
        "--offset",
        type=int,
        default=None,
        help="History rows to skip, newest first (default: 0).",
    )
    _compact_arg(dividends_parser)

    actions_parser = subparsers.add_parser(
        "corporate-actions", help="Get completed bonus issues and share splits (Starter+ plan)."
    )
    actions_parser.add_argument("symbol", help='Stock symbol (e.g., "1010").')
    actions_parser.add_argument(
        "--type",
        dest="action_type",
        default=None,
        help="BONUS_ISSUE or SHARE_SPLIT (default: both).",
    )
    _compact_arg(actions_parser)

    events_parser = subparsers.add_parser("events", help="Get AI-generated stock events (Pro+ plan).")
    events_parser.add_argument(
        "--symbol",
        default=None,
        help="Filter events for a specific stock symbol.",
    )
    events_parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Number of events to return.",
    )
    events_parser.add_argument(
        "--type",
        dest="event_type",
        default=None,
        help="Filter by event type, such as DIVIDEND_ANNOUNCEMENT.",
    )
    events_parser.add_argument(
        "--importance",
        default=None,
        choices=["critical", "important", "regular"],
        help="Filter by importance.",
    )
    events_parser.add_argument(
        "--offset",
        type=int,
        default=None,
        help="Events to skip, for paging.",
    )
    _compact_arg(events_parser)

    depth_parser = subparsers.add_parser("depth", help="Get market depth / order book for a symbol.")
    depth_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    depth_parser.add_argument(
        "--levels",
        type=int,
        default=None,
        help="Number of book levels to request (1-20).",
    )
    _compact_arg(depth_parser)

    stream_parser = subparsers.add_parser("stream", help="Stream real-time quotes via WebSocket (Pro+ plan).")
    stream_parser.add_argument(
        "symbols",
        help='Comma-separated symbols to stream, e.g. "2222,1120".',
    )

    stream_depth_parser = subparsers.add_parser(
        "stream-depth",
        help="Stream real-time market depth via WebSocket.",
    )
    stream_depth_parser.add_argument(
        "symbols",
        help='Comma-separated symbols to stream, e.g. "2222,1120".',
    )
    stream_depth_parser.add_argument(
        "--levels",
        type=int,
        default=None,
        help="Number of book levels to request (1-20).",
    )

    trades_parser = subparsers.add_parser("trades", help="Get recent live trade prints for a symbol (Pro+).")
    trades_parser.add_argument("symbol", help='Stock symbol (e.g., "2222").')
    trades_parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Max trade events to return (1-200).",
    )
    trades_parser.add_argument(
        "--date",
        default=None,
        help="Read one Asia/Riyadh session (YYYY-MM-DD) from the recent tape, in receive order.",
    )
    trades_parser.add_argument(
        "--after-seq",
        dest="after_seq",
        type=int,
        default=None,
        help="Only prints with a greater trade_seq. Requires --date.",
    )
    trades_parser.add_argument(
        "--cursor",
        default=None,
        help="page.next_cursor from the previous page. Requires --date.",
    )
    _compact_arg(trades_parser)

    stream_trades_parser = subparsers.add_parser(
        "stream-trades",
        help="Stream real-time trade prints via WebSocket (Pro+).",
    )
    stream_trades_parser.add_argument(
        "symbols",
        help='Comma-separated symbols to stream, e.g. "2222,1120".',
    )

    return parser


def _resolve_api_key(cli_api_key):
    return cli_api_key or os.environ.get("SAHMK_API_KEY")


def _print_json(payload, compact=False):
    data = getattr(payload, "raw", payload)
    if compact:
        print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        return
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _run_stream(client, symbols):
    """Run the WebSocket stream, printing quotes as JSON lines."""

    async def on_quote(msg):
        symbol = msg.get("symbol", "?")
        data = msg.get("data", {})
        line = json.dumps(
            {"symbol": symbol, **data},
            ensure_ascii=False,
        )
        print(line, flush=True)

    async def on_error(error):
        err_msg = error.get("message", str(error))
        print(
            json.dumps({"error": err_msg}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def on_disconnect(reason):
        print(
            json.dumps({"status": "disconnected", "reason": reason}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def on_reconnect(attempt):
        print(
            json.dumps({"status": "reconnecting", "attempt": attempt}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def _stream():
        await client.stream(
            symbols,
            on_quote=on_quote,
            on_error=on_error,
            on_disconnect=on_disconnect,
            on_reconnect=on_reconnect,
        )

    try:
        asyncio.run(_stream())
    except KeyboardInterrupt:
        pass


def _run_stream_depth(client, symbols, levels=None):
    """Run the depth WebSocket stream, printing snapshots as JSON lines."""

    async def on_depth(msg):
        print(json.dumps(msg, ensure_ascii=False), flush=True)

    async def on_error(error):
        err_msg = error.get("message", str(error))
        code = error.get("code")
        payload = {"error": err_msg}
        if code is not None:
            payload["code"] = code
        print(json.dumps(payload, ensure_ascii=False), file=sys.stderr, flush=True)

    async def on_disconnect(reason):
        print(
            json.dumps({"status": "disconnected", "reason": reason}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def on_reconnect(attempt):
        print(
            json.dumps({"status": "reconnecting", "attempt": attempt}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def _stream():
        await client.stream_depth(
            symbols,
            on_depth=on_depth,
            on_error=on_error,
            on_disconnect=on_disconnect,
            on_reconnect=on_reconnect,
            levels=levels,
        )

    try:
        asyncio.run(_stream())
    except KeyboardInterrupt:
        pass


def _run_stream_trades(client, symbols):
    """Run the trades WebSocket stream, printing snapshots/trades as JSON lines."""

    async def on_trade(msg):
        print(json.dumps(msg, ensure_ascii=False), flush=True)

    async def on_snapshot(msg):
        print(json.dumps(msg, ensure_ascii=False), flush=True)

    async def on_error(error):
        err_msg = error.get("message", str(error))
        code = error.get("code")
        payload = {"error": err_msg}
        if code is not None:
            payload["code"] = code
        print(json.dumps(payload, ensure_ascii=False), file=sys.stderr, flush=True)

    async def on_disconnect(reason):
        print(
            json.dumps({"status": "disconnected", "reason": reason}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def on_reconnect(attempt):
        print(
            json.dumps({"status": "reconnecting", "attempt": attempt}, ensure_ascii=False),
            file=sys.stderr,
            flush=True,
        )

    async def _stream():
        await client.stream_trades(
            symbols,
            on_trade=on_trade,
            on_snapshot=on_snapshot,
            on_error=on_error,
            on_disconnect=on_disconnect,
            on_reconnect=on_reconnect,
        )

    try:
        asyncio.run(_stream())
    except KeyboardInterrupt:
        pass


def main(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)

    api_key = _resolve_api_key(args.api_key)
    if not api_key:
        parser.error("API key is required. Pass --api-key or set SAHMK_API_KEY.")

    client = SahmkClient(
        api_key=api_key,
        base_url=args.base_url,
        timeout=args.timeout,
    )
    # Name the CLI first, so its calls can be told apart from SDK calls.
    client.session.headers["User-Agent"] = f"sahmk-cli/{__version__} {USER_AGENT}"

    try:
        if args.command == "quote":
            result = client.quote(args.symbol)
        elif args.command == "quotes":
            symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
            if not symbols:
                parser.error("At least one symbol is required for quotes.")
            result = client.quotes(symbols)
        elif args.command == "market":
            if args.view == "status":
                result = client.market_status()
            elif args.view == "summary":
                result = client.market_summary(index=args.index)
            elif args.view == "gainers":
                result = client.gainers(limit=args.limit, index=args.index)
            elif args.view == "losers":
                result = client.losers(limit=args.limit, index=args.index)
            elif args.view == "volume":
                result = client.volume_leaders(limit=args.limit, index=args.index)
            elif args.view == "value":
                result = client.value_leaders(limit=args.limit, index=args.index)
            else:
                result = client.sectors(index=args.index)
        elif args.command == "historical":
            result = client.historical(
                args.symbol,
                from_date=args.from_date,
                to_date=args.to_date,
                interval=args.interval,
                limit=args.limit,
                offset=args.offset,
                adjustment=args.adjustment,
            )
        elif args.command == "companies":
            result = client.companies(
                search=args.search,
                market=args.market,
                limit=args.limit,
                offset=args.offset,
                accumulated_losses=args.accumulated_losses,
                include_inactive=args.include_inactive,
            )
        elif args.command == "company":
            result = client.company(args.symbol)
        elif args.command == "financials":
            result = client.financials(args.symbol)
        elif args.command == "ratios":
            result = client.ratios(
                args.symbol,
                history=args.history,
                period=args.period,
                metrics=args.metrics,
            )
        elif args.command == "compare":
            symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
            if not symbols:
                parser.error("At least one symbol is required for compare.")
            result = client.compare(symbols, metrics=args.metrics)
        elif args.command == "dividends":
            dividend_filters = {"limit": args.limit, "offset": args.offset}
            dividend_filters = {k: v for k, v in dividend_filters.items() if v is not None}
            result = client.dividends(args.symbol, **dividend_filters)
        elif args.command == "corporate-actions":
            result = client.corporate_actions(args.symbol, type=args.action_type)
        elif args.command == "events":
            event_filters = {
                "type": args.event_type,
                "importance": args.importance,
                "offset": args.offset,
            }
            event_filters = {k: v for k, v in event_filters.items() if v is not None}
            result = client.events(symbol=args.symbol, limit=args.limit, **event_filters)
        elif args.command == "depth":
            result = client.depth(args.symbol, levels=args.levels)
        elif args.command == "stream":
            symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
            if not symbols:
                parser.error("At least one symbol is required for stream.")
            _run_stream(client, symbols)
            return 0
        elif args.command == "stream-depth":
            symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
            if not symbols:
                parser.error("At least one symbol is required for stream-depth.")
            _run_stream_depth(client, symbols, levels=args.levels)
            return 0
        elif args.command == "trades":
            if (args.after_seq is not None or args.cursor) and not args.date:
                parser.error("--date is required with --after-seq or --cursor.")
            result = client.trades(
                args.symbol,
                limit=args.limit,
                date=args.date,
                after_seq=args.after_seq,
                cursor=args.cursor,
            )
        elif args.command == "stream-trades":
            symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
            if not symbols:
                parser.error("At least one symbol is required for stream-trades.")
            _run_stream_trades(client, symbols)
            return 0
        else:
            parser.error("Unknown command.")
            return 2
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    except SahmkError as exc:
        err = {"error": str(exc)}
        if exc.error_code:
            err["code"] = exc.error_code
        if exc.status_code:
            err["status_code"] = exc.status_code
        print(json.dumps(err, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1

    _print_json(result, compact=args.compact)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
