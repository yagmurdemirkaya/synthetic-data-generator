"""
CLI entry point: compare scanner output against ground truth.

Usage examples:
  sdg-compare scanner_output.json --truth-dir output --format text
  sdg-compare scanner_output.json --truth-dir output --format json
  sdg-compare scanner_output.json --truth-dir output --format csv --output report.csv
  sdg-compare scanner_output.json --strict
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import click

from src.validators.truth_comparator import TruthComparator


@click.command()
@click.argument("scanner_output_file", type=click.Path(exists=True))
@click.option("--truth-dir", default="output", show_default=True,
              help="Directory to search for .truth.json files.")
@click.option("--output", default=None,
              help="Write report to this file instead of stdout.")
@click.option("--format", "fmt",
              type=click.Choice(["text", "json", "csv"]), default="text",
              show_default=True, help="Report format.")
@click.option("--strict/--no-strict", default=False,
              help="Strict mode: location_hint must also match (not just value+type).")
def compare(scanner_output_file, truth_dir, output, fmt, strict):
    """Compare SCANNER_OUTPUT_FILE findings against ground truth files."""
    scanner_data = json.loads(Path(scanner_output_file).read_text(encoding="utf-8"))
    comp = TruthComparator(Path(truth_dir))
    result = comp.compare(scanner_data, strict=strict)

    if fmt == "json":
        report = json.dumps(result, indent=2, ensure_ascii=False)
    elif fmt == "csv":
        report = comp.format_csv_report(result)
    else:
        report = comp.format_text_report(result)

    if output:
        Path(output).write_text(report, encoding="utf-8")
        click.echo(f"Report written to {output}")
    else:
        click.echo(report)


def main():
    compare()


if __name__ == "__main__":
    main()
