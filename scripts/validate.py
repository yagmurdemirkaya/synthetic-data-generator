"""
CLI entry point: validate generated output files.

Usage:
  python scripts/validate.py output/positive/
  python scripts/validate.py output/edge_cases/batch123_csv.csv
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import click
from colorama import init as colorama_init, Fore, Style
from tabulate import tabulate

from src.validators.output_validator import validate_batch

colorama_init(autoreset=True)


@click.command()
@click.argument("target", type=click.Path(exists=True))
def main(target):
    target_path = Path(target)
    if target_path.is_dir():
        paths = sorted(target_path.iterdir())
    else:
        paths = [target_path]

    results = validate_batch(paths)
    table = [
        [
            r["file"],
            f"{r['size_bytes']:,}",
            Fore.GREEN + "OK" + Style.RESET_ALL if r["ok"] else Fore.RED + "FAIL" + Style.RESET_ALL,
            r["error"] or "",
        ]
        for r in results
    ]
    click.echo(tabulate(table, headers=["File", "Bytes", "Status", "Error"], tablefmt="rounded_outline"))
    failed = sum(1 for r in results if not r["ok"])
    click.echo(f"\n{len(results)} file(s) checked. {failed} failure(s).")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
