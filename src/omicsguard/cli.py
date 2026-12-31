"""Command-line entry point."""
import argparse
import sys

from . import __version__
from .audit import run_audit
from .config import ConfigError
from .report import write_reports


def main(argv=None):
    parser = argparse.ArgumentParser(prog="omicsguard", description="Validate research data before analysis.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("manifest", help="JSON manifest with paths relative to that file")
    parser.add_argument("--out", required=True, help="New directory for HTML and JSON reports")
    parser.add_argument("--strict", action="store_true", help="Return 1 for warnings as well as errors")
    args = parser.parse_args(argv)
    try:
        result = run_audit(args.manifest)
        write_reports(result, args.out)
    except (ConfigError, OSError, ValueError) as exc:
        print(f"omicsguard: {exc}", file=sys.stderr)
        return 2
    print(f"{result.as_dict()['status'].upper()}: {result.errors} errors, {result.warnings} warnings. Reports: {args.out}")
    return int(bool(result.errors or (args.strict and result.warnings)))
