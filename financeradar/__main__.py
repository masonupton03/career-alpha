"""Command line: python -m financeradar <collect|history|status|run|verify|issue>."""

import argparse
import json
import os
import sys
from pathlib import Path

from . import collect, history, issues, status
from .config import DEFAULT_CONFIG, ROOT, load_config
from .http import stamp, utcnow

TOO_FEW_SOURCES = 3


def parser():
    top = argparse.ArgumentParser(prog="financeradar", description=__doc__)
    top.add_argument("--config", default=DEFAULT_CONFIG, type=Path)
    top.add_argument("--data-dir", default=ROOT / "data", type=Path)
    commands = top.add_subparsers(dest="command", required=True)
    for name in ("collect", "run"):
        command = commands.add_parser(name, help="collect snapshots" if name == "collect"
                                      else "collect, rebuild history and write status")
        command.add_argument("--only", nargs="+", help="replace only these sources")
        command.add_argument("--accept-drop", nargs="+", default=[],
                             help="accept a sharp count drop for these sources after checking it")
        command.add_argument("--report", type=Path, help="write a JSON run report here")
    commands.add_parser("history", help="rebuild history.csv from raw files")
    command = commands.add_parser("status", help="rebuild history and write status.json")
    command.add_argument("--run-time", help="UTC timestamp, YYYY-MM-DDTHH:MM:SSZ (default: now)")
    commands.add_parser("verify", help="check committed outputs against raw files")
    command = commands.add_parser("issue", help="create or update the daily GitHub Issue")
    command.add_argument("--report", type=Path, help="run report, for failure reasons")
    command.add_argument("--dry-run", action="store_true")
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    data_dir = args.data_dir

    if args.command in ("collect", "run"):
        config = load_config(args.config)
        report = collect.collect(config, data_dir, only=args.only, accept_drop=args.accept_drop)
        if args.report:
            collect.write_report(report, args.report)
        print(f"{report['succeeded']}/{report['attempted']} sources, {report['requests']} requests, "
              f"{report['stored_bytes'] / 1e6:.2f} MB stored, {report['runtime_seconds']}s")
        if args.command == "run":
            rows = history.rebuild(data_dir)
            document = status.write_status(config, data_dir, rows, report["started_at"])
            print(f"{len(rows)} history rows, {document['open']} open")
        if args.only is None and report["succeeded"] < config.min_successful_sources:
            print(f"fewer than {config.min_successful_sources} sources succeeded", file=sys.stderr)
            return TOO_FEW_SOURCES
    elif args.command == "history":
        print(f"{len(history.rebuild(data_dir))} rows")
    elif args.command == "status":
        rows = history.rebuild(data_dir)
        status.write_status(load_config(args.config), data_dir, rows, args.run_time or stamp(utcnow()))
    elif args.command == "verify":
        problems = status.verify(data_dir)
        for problem in problems:
            print(problem, file=sys.stderr)
        print("verification failed" if problems else "outputs match raw files")
        return 1 if problems else 0
    elif args.command == "issue":
        document = json.loads((data_dir / "status.json").read_text(encoding="utf-8"))
        rows = history.load_csv(data_dir / "history.csv")
        failures = []
        if args.report and args.report.exists():
            failures = [s for s in json.loads(args.report.read_text())["sources"] if not s["ok"]]
        body, comments = issues.render(rows, document, failures)
        if args.dry_run:
            print("\n".join([document["run_time"][:10], body, *comments]))
        else:
            api = issues.GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
            print(f"issue #{issues.sync(api, document['run_time'][:10], body, comments)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
