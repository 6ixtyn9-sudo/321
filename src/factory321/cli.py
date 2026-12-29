"""ESPN sports automation command line interface."""

import argparse
import sys
from datetime import UTC, date, datetime
from pathlib import Path

from .automation.runner import (
    DEFAULT_FREEZE_BEFORE_MINUTES,
    DEFAULT_FREEZE_OPENS_BEFORE_HOURS,
    DEFAULT_OUTPUT,
    DEFAULT_STATE,
    run,
)
from .automation.source import SAST


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="321 ESPN sports analytics")
    commands = parser.add_subparsers(dest="command", required=True)
    automation = commands.add_parser("automation", help="ESPN predictions, settlement and walk-forward diagnostics")
    automation.add_argument("--action", choices=["auto", "predict", "settle", "benchmark", "factors"], default="auto")
    automation.add_argument("--date", help="First SAST date (YYYY-MM-DD); defaults to today in South Africa")
    automation.add_argument("--as-of", help="Timezone-aware ISO timestamp (fixture/benchmark only for live mode)")
    automation.add_argument("--days", type=int, default=3, help="Prediction horizon (1–14 SAST dates)")
    automation.add_argument("--freeze-before-minutes", type=int, default=DEFAULT_FREEZE_BEFORE_MINUTES, help="Close new picks this many minutes before kickoff (0–1440; default: 60)")
    automation.add_argument("--freeze-opens-before-hours", type=int, default=DEFAULT_FREEZE_OPENS_BEFORE_HOURS, help="Open new picks this many hours before kickoff (1–72; default: 12)")
    automation.add_argument("--sports", default="all", help="all (default), soccer, nba, nfl, nhl, or comma-separated sports; NBA/NFL/NHL are experimental")
    automation.add_argument("--leagues", default="all", help="All discovered leagues or comma-separated filters")
    automation.add_argument("--workers", type=int, default=6, help="Concurrent ESPN requests (1–12)")
    automation.add_argument("--max-leagues", type=int, default=0, help="Optional discovery limit; zero scans all matches")
    automation.add_argument("--mode", choices=["fixture", "live"], default="fixture", help="Fixture is offline; live requires confirmation")
    automation.add_argument("--confirm-live", action="store_true", help="Confirm live ESPN requests")
    automation.add_argument("--state", type=Path, default=DEFAULT_STATE, help="Durable decision ledger")
    automation.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Diagnostic and raw snapshot directory")
    automation.add_argument("--fixture-dir", type=Path, default=Path("tests/fixtures/automation"), help="Offline ESPN-shaped snapshots")
    automation.add_argument("--settlement-policy", choices=["crosscheck"], default="crosscheck", help="ESPN settlement policy")
    return parser.parse_args()


def check_mode(args: argparse.Namespace) -> None:
    if args.action == "factors":
        return
    if args.mode == "live" and not args.confirm_live:
        print("Error: --mode live requires --confirm-live flag to prevent accidental live runs.", file=sys.stderr)
        raise SystemExit(1)


def get_as_of(args: argparse.Namespace) -> datetime:
    if args.as_of:
        return datetime.fromisoformat(args.as_of)
    return datetime.now(UTC)


def do_automation(args: argparse.Namespace) -> None:
    if args.mode == "fixture" and args.action not in {"benchmark", "factors"} and args.state.resolve() == DEFAULT_STATE.resolve():
        raise SystemExit("Error: fixture mode cannot write the canonical ledger; pass --state outside data/automation/ledger.json.")
    try:
        now = get_as_of(args)
        if now.tzinfo is None:
            raise ValueError("--as-of must include a timezone (for example 2026-12-26T10:00:00Z)")
        target = date.fromisoformat(args.date) if args.date else now.astimezone(SAST).date()
        _, ok = run(action=args.action, target=target, days=args.days, leagues=args.leagues, mode=args.mode, state_path=args.state, output=args.output, fixture_dir=args.fixture_dir, settlement_policy=args.settlement_policy, now=now, workers=args.workers, max_leagues=args.max_leagues, sports=args.sports, freeze_before_minutes=args.freeze_before_minutes, freeze_opens_before_hours=args.freeze_opens_before_hours)
    except ValueError as exc:
        raise SystemExit(f"Error: {exc}") from None
    target_file = args.output / "factor_census.txt" if args.action == "factors" else args.output / "latest.txt"
    print(target_file.read_text(encoding="utf-8"))
    if not ok:
        raise SystemExit(1)


def main() -> None:
    args = parse_args()
    check_mode(args)
    do_automation(args)


if __name__ == "__main__":
    main()
