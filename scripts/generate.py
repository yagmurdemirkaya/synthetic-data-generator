"""
CLI entry point: generate synthetic sensitive data files.

Usage examples:
  sdg-generate all --size small --seed 42 --verbose
  sdg-generate file output/test.csv --format csv --records 25 --scenarios A02 B01
  sdg-generate list-scenarios
  sdg-validate output/
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import click
from colorama import init as colorama_init, Fore, Style
from tabulate import tabulate
from tqdm import tqdm

from config.settings import (
    SUPPORTED_FORMATS, FILE_SIZE_PRESETS, TARGET_SIZE_PRESETS,
    POSITIVE_DIR, NEGATIVE_DIR, EDGE_CASES_DIR, MANIFESTS_DIR,
    SENSITIVE_PATTERNS, GROUND_TRUTH_SUFFIX, FORMAT_CATEGORIES,
)
from src.core.size_estimator import SizeEstimator
from config.complexity_catalog import COMPLEXITY_CATALOG
from src.core.data_primitives import DataPrimitives
from src.core.scenario_engine import ScenarioEngine
from src.core.manifest_writer import ManifestWriter
from src.core.ground_truth import GroundTruthRecorder
from src.generators.text_generator import TextGenerator
from src.generators.structured_generator import StructuredGenerator
from src.generators.office_generator import OfficeGenerator
from src.generators.code_generator import CodeGenerator
from src.generators.negative_generator import NegativeGenerator
from src.generators.image_generator import ImageGenerator
from src.generators.markup_generator import MarkupGenerator
from src.generators.data_generator import DataGenerator
from src.generators.presentation_generator import PresentationGenerator
from src.generators.archive_generator import ArchiveGenerator
from src.generators.email_generator import EmailGenerator
from src.generators.cad_generator import CadGenerator
from src.generators.ebook_generator import EbookGenerator

colorama_init(autoreset=True)

_FORMAT_TO_GEN_TYPE = {
    # Existing
    "txt": "text", "csv": "text", "log": "text",
    "json": "structured", "xml": "structured", "yaml": "structured",
    "py": "code", "js": "code", "sql": "code", "env": "code", "ini": "code",
    "docx": "office", "xlsx": "office", "pdf": "office",
    # New
    "png": "image", "jpeg": "image",
    "java": "markup", "html": "markup", "css": "markup", "md": "markup",
    "parquet": "data", "xls": "data", "odb": "data",
    "pptx": "presentation", "ppt": "presentation",
    "msg": "presentation", "pub": "presentation",
    "zip": "archive", "rar": "archive", "tar": "archive",
    "eml": "email",
    "dwg": "cad", "dxf": "cad",
    "epub": "ebook",
}

_NO_RECORD_COUNT = {"py", "js", "env", "ini", "css", "java", "html", "png", "jpeg",
                    "dwg", "dxf", "zip", "rar", "tar"}

def _build_gen_kwargs(fmt: str, record_count: int, scenarios: list) -> dict:
    """Map format to the kwargs its generate() method actually accepts."""
    if fmt == "log":
        return {"file_type": fmt, "line_count": record_count, "scenarios": scenarios}
    if fmt in _NO_RECORD_COUNT:
        return {"file_type": fmt, "scenarios": scenarios}
    return {"file_type": fmt, "record_count": record_count, "scenarios": scenarios}


_CATEGORY_COLORS = {
    "text":       Fore.CYAN,
    "structural": Fore.YELLOW,
    "encoding":   Fore.MAGENTA,
    "size":       Fore.GREEN,
}


def _make_generators(seed):
    dp = DataPrimitives(seed=seed)
    se = ScenarioEngine(seed=seed)
    mw = ManifestWriter(MANIFESTS_DIR)
    gt = GroundTruthRecorder()
    return dp, se, mw, gt, {
        "text":         TextGenerator(dp, se, mw, gt),
        "structured":   StructuredGenerator(dp, se, mw, gt),
        "office":       OfficeGenerator(dp, se, mw, gt),
        "code":         CodeGenerator(dp, se, mw, gt),
        "negative":     NegativeGenerator(dp, se, mw, gt),
        "image":        ImageGenerator(dp, se, mw, gt),
        "markup":       MarkupGenerator(dp, se, mw, gt),
        "data":         DataGenerator(dp, se, mw, gt),
        "presentation": PresentationGenerator(dp, se, mw, gt),
        "archive":      ArchiveGenerator(dp, se, mw, gt),
        "email":        EmailGenerator(dp, se, mw, gt),
        "cad":          CadGenerator(dp, se, mw, gt),
        "ebook":        EbookGenerator(dp, se, mw, gt),
    }


@click.group()
def cli():
    """Synthetic data generator for testing sensitive data scanners."""
    pass


@cli.command("all")
@click.option("--size", default="small",
              type=click.Choice(["tiny", "small", "medium", "large", "xlarge"]),
              show_default=True, help="Preset record count.")
@click.option("--target-size", default=None,
              help="Target file size: 10mb, 50mb, 100mb, 500mb, 1gb. Overrides --size.")
@click.option("--seed", default=None, type=int, help="Random seed.")
@click.option("--formats", multiple=True,
              help="Specific formats to generate (default: all supported). Repeatable.")
@click.option("--scenarios", multiple=True,
              help="Specific scenario IDs to apply (default: auto). Repeatable.")
@click.option("--output-dir", default=None, type=click.Path(),
              help="Output directory (default: output/positive).")
@click.option("--verbose/--no-verbose", default=False)
def cmd_all(size, target_size, seed, formats, scenarios, output_dir, verbose):
    """Generate synthetic files for all (or selected) formats."""
    formats = list(formats) if formats else list(_FORMAT_TO_GEN_TYPE.keys())

    invalid_fmts = [f for f in formats if f not in _FORMAT_TO_GEN_TYPE]
    if invalid_fmts:
        click.echo(Fore.RED + f"Unknown formats: {invalid_fmts}")
        sys.exit(1)

    invalid_sc = [s for s in scenarios if s not in COMPLEXITY_CATALOG]
    if invalid_sc:
        click.echo(Fore.RED + f"Unknown scenarios: {invalid_sc}")
        sys.exit(1)

    dest = Path(output_dir) if output_dir else POSITIVE_DIR
    dest.mkdir(parents=True, exist_ok=True)

    # Resolve target size
    target_bytes = None
    size_estimator = SizeEstimator()
    if target_size is not None:
        key = target_size.lower()
        if key not in TARGET_SIZE_PRESETS:
            click.echo(Fore.RED + f"Unknown --target-size '{target_size}'. "
                       f"Valid: {', '.join(TARGET_SIZE_PRESETS)}")
            sys.exit(1)
        target_bytes = TARGET_SIZE_PRESETS[key]
        if size != "small":  # user explicitly set --size too
            click.echo(Fore.YELLOW + f"Warning: --target-size overrides --size.")

    dp, se, mw, gt, gens = _make_generators(seed)
    specific_ids = list(scenarios) if scenarios else None

    if target_bytes is not None:
        click.echo(Fore.CYAN + f"Batch {mw.batch_id} — {len(formats)} format(s), "
                   f"target {size_estimator.format_size(target_bytes)} each, "
                   f"scenarios: {specific_ids or ['auto']}")
    else:
        record_count_default = FILE_SIZE_PRESETS[size]
        click.echo(Fore.CYAN + f"Batch {mw.batch_id} — {len(formats)} format(s), "
                   f"{record_count_default} records, scenarios: {specific_ids or ['auto']}")

    for fmt in tqdm(formats, desc="Generating", colour="green"):
        gen = gens[_FORMAT_TO_GEN_TYPE[fmt]]
        sc = se.select_scenarios(fmt, specific_ids=specific_ids)
        out_path = dest / f"{mw.batch_id}_{fmt}.{fmt}"

        if target_bytes is not None:
            record_count = size_estimator.effective_seed_count(target_bytes, fmt, sc)
        else:
            record_count = FILE_SIZE_PRESETS[size]

        try:
            gen.generate(out_path, **_build_gen_kwargs(fmt, record_count, sc))
            if target_bytes is not None and out_path.exists():
                size_estimator.pad_file_to_target(out_path, target_bytes)
            if verbose:
                sc_ids = [s["id"] if isinstance(s, dict) else str(s) for s in sc]
                actual = size_estimator.format_size(out_path.stat().st_size) if out_path.exists() else "?"
                click.echo(Fore.GREEN + f"  OK  {out_path.name}  [{', '.join(sc_ids)}]  {actual}")
        except Exception as exc:
            click.echo(Fore.RED + f"  FAIL {fmt}: {exc}")

    click.echo(Fore.YELLOW + "\nGenerating negative files...")
    try:
        gens["negative"].generate_clean_text(NEGATIVE_DIR / "clean_content.txt")
        gens["negative"].generate_false_positives(NEGATIVE_DIR / "false_positives.txt")
        gens["negative"].generate_mixed_content(
            NEGATIVE_DIR / "mixed_10pct.csv", sensitive_ratio=0.1
        )
    except Exception as exc:
        click.echo(Fore.RED + f"  FAIL negative: {exc}")

    click.echo(Fore.YELLOW + "Generating edge cases...")
    try:
        gens["negative"].generate_empty_and_minimal(EDGE_CASES_DIR)
    except Exception as exc:
        click.echo(Fore.RED + f"  FAIL edge cases: {exc}")

    manifest_path = mw.write()
    report_path = mw.write_human_readable_report()

    # Build summary table from manifest entries
    table_rows = []
    truth_count = 0
    total_sv = 0

    for entry in mw.entries:
        file_p = Path(entry["file_path"])
        gt_abs = entry.get("_ground_truth_path_abs")
        gt_col = Fore.RED + "MISSING" + Style.RESET_ALL
        expected_findings = "-"

        if gt_abs:
            tp = Path(gt_abs)
            if tp.exists():
                gt_col = Fore.GREEN + "OK " + tp.name + Style.RESET_ALL
                truth_count += 1
                try:
                    td = json.loads(tp.read_text(encoding="utf-8"))
                    sv = td.get(
                        "expected_findings",
                        td.get("metadata", {}).get("total_sensitive_values", 0),
                    )
                    expected_findings = sv
                    total_sv += sv
                except Exception:
                    pass

        sc_str = (
            ", ".join(
                s["id"] if isinstance(s, dict) else str(s)
                for s in entry["applied_scenarios"]
            )
            or "-"
        )

        # Actual file size
        actual_size_str = "-"
        file_p_abs = Path(entry["file_path"])
        if file_p_abs.exists():
            actual_size_str = size_estimator.format_size(file_p_abs.stat().st_size)

        target_str = size_estimator.format_size(target_bytes) if target_bytes else "-"

        table_rows.append([
            file_p.name,
            entry["file_format"],
            target_str,
            actual_size_str,
            entry["record_count"],
            sc_str,
            gt_col,
            expected_findings,
        ])

    headers = ["File", "Format", "Target", "Actual Size", "Records", "Scenarios", "Ground Truth", "Expected Findings"]
    click.echo("\n" + tabulate(table_rows, headers=headers, tablefmt="simple"))
    click.echo(
        f"\nFiles generated: {len(mw.entries)} | "
        f"Ground truth files: {truth_count} | "
        f"Total sensitive values: {total_sv}"
    )
    click.echo(f"Manifest: {manifest_path}")
    click.echo(f"Report:   {report_path}")


@cli.command("file")
@click.argument("output_path", type=click.Path())
@click.option("--format", "-f", "fmt", required=True,
              type=click.Choice(list(_FORMAT_TO_GEN_TYPE.keys())), help="File format to generate.")
@click.option("--records", "-n", default=20, show_default=True, type=int,
              help="Number of records.")
@click.option("--target-size", default=None,
              help="Target file size: 10mb, 50mb, 100mb, 500mb, 1gb. Overrides --records.")
@click.option("--scenarios", multiple=True,
              help="Scenario IDs to apply. Repeatable.")
@click.option("--seed", default=None, type=int, help="Random seed.")
@click.option("--no-ground-truth", is_flag=True, default=False,
              help="Skip writing the .truth.json file.")
def cmd_file(output_path, fmt, records, target_size, scenarios, seed, no_ground_truth):
    """Generate a single synthetic file at OUTPUT_PATH."""
    invalid_sc = [s for s in scenarios if s not in COMPLEXITY_CATALOG]
    if invalid_sc:
        click.echo(Fore.RED + f"Unknown scenarios: {invalid_sc}")
        sys.exit(1)

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    dp, se, mw, gt, gens = _make_generators(seed)
    specific_ids = list(scenarios) if scenarios else None
    sc = se.select_scenarios(fmt, specific_ids=specific_ids)
    gen = gens[_FORMAT_TO_GEN_TYPE[fmt]]

    size_estimator = SizeEstimator()
    target_bytes = None
    estimated_records = records
    if target_size is not None:
        key = target_size.lower()
        if key not in TARGET_SIZE_PRESETS:
            click.echo(Fore.RED + f"Unknown --target-size '{target_size}'. "
                       f"Valid: {', '.join(TARGET_SIZE_PRESETS)}")
            sys.exit(1)
        target_bytes = TARGET_SIZE_PRESETS[key]
        estimated_records = size_estimator.estimate_record_count(target_bytes, fmt, sc)
        records = size_estimator.effective_seed_count(target_bytes, fmt, sc)
        click.echo(Fore.CYAN + f"Target: {size_estimator.format_size(target_bytes)} -> "
                   f"seed {records} records for {fmt} "
                   f"(~{estimated_records:,} needed total, padding to fill)")

    gen.generate(out_path, **_build_gen_kwargs(fmt, records, sc))

    if target_bytes and out_path.exists():
        size_estimator.pad_file_to_target(out_path, target_bytes)

    truth_path = out_path.parent / (out_path.name + GROUND_TRUTH_SUFFIX)
    if no_ground_truth and truth_path.exists():
        truth_path.unlink()
        click.echo(f"Generated: {out_path}  (ground truth suppressed)")
    else:
        click.echo(Fore.GREEN + f"Generated: {out_path}")
        if out_path.exists():
            actual_bytes = out_path.stat().st_size
            actual_str = size_estimator.format_size(actual_bytes)
            if target_bytes:
                pct = actual_bytes / target_bytes * 100
                click.echo(f"Size:      {actual_str} ({pct:.1f}% of target)")
            else:
                click.echo(f"Size:      {actual_str}")
        if truth_path.exists():
            click.echo(f"Truth:     {truth_path}")


@cli.command("list-scenarios")
def cmd_list_scenarios():
    """List all 25 complexity scenarios grouped by category."""
    categories: dict[str, list] = {}
    for sc in COMPLEXITY_CATALOG.values():
        categories.setdefault(sc["category"], []).append(sc)

    for cat in ["text", "structural", "encoding", "size"]:
        if cat not in categories:
            continue
        color = _CATEGORY_COLORS.get(cat, "")
        click.echo(color + f"\n{'-' * 70}")
        click.echo(color + f"  {cat.upper()} SCENARIOS")
        click.echo(color + f"{'-' * 70}" + Style.RESET_ALL)
        rows = []
        for sc in categories[cat]:
            desc = sc["description"][:60]
            if len(sc["description"]) > 60:
                desc += "..."
            rows.append([
                color + sc["id"] + Style.RESET_ALL,
                sc["code"],
                sc["severity"],
                desc,
            ])
        click.echo(tabulate(rows, headers=["ID", "Code", "Severity", "Description"],
                            tablefmt="simple"))

    click.echo(Fore.CYAN + f"\n{'-' * 70}")
    click.echo(Fore.CYAN + "  SUPPORTED FORMATS BY CATEGORY")
    click.echo(Fore.CYAN + f"{'-' * 70}" + Style.RESET_ALL)
    fmt_rows = [[Fore.GREEN + cat + Style.RESET_ALL, ', '.join(fmts)]
                for cat, fmts in FORMAT_CATEGORIES.items()]
    click.echo(tabulate(fmt_rows, headers=["Category", "Formats"], tablefmt="simple"))


@cli.command("validate")
@click.argument("directory", default="output", type=click.Path(exists=True))
def cmd_validate(directory):
    """Scan DIRECTORY for sensitive patterns and compare to ground truth."""
    dir_path = Path(directory)
    scannable_exts = {
        ".txt", ".csv", ".log", ".json", ".xml",
        ".yaml", ".yml", ".py", ".js", ".sql", ".env", ".ini",
    }
    files = [
        f for f in dir_path.rglob("*")
        if f.is_file()
        and not f.name.endswith(".truth.json")
        and f.suffix in scannable_exts
    ]

    if not files:
        click.echo(Fore.YELLOW + "No scannable files found.")
        return

    rows = []
    for fpath in sorted(files):
        try:
            content = fpath.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue

        counts: dict[str, int] = {}
        for dtype, pattern in SENSITIVE_PATTERNS.items():
            matches = re.findall(pattern, content)
            if matches:
                counts[dtype] = len(matches)

        truth_path = fpath.parent / (fpath.name + ".truth.json")
        expected = "-"
        match_col = ""
        if truth_path.exists():
            try:
                td = json.loads(truth_path.read_text(encoding="utf-8"))
                expected = td.get(
                    "expected_findings",
                    td.get("metadata", {}).get("total_sensitive_values", "?"),
                )
                total_found = sum(counts.values())
                if isinstance(expected, int):
                    if total_found >= expected:
                        match_col = Fore.GREEN + "OK" + Style.RESET_ALL
                    else:
                        match_col = Fore.RED + f"FAIL ({total_found}/{expected})" + Style.RESET_ALL
            except Exception:
                pass

        found_str = ", ".join(f"{k}:{v}" for k, v in counts.items()) or "(none)"
        rows.append([fpath.relative_to(dir_path), found_str, expected, match_col])

    headers = ["File", "Found patterns", "Expected", "OK?"]
    click.echo(tabulate(rows, headers=headers, tablefmt="simple"))


def main():
    cli()


if __name__ == "__main__":
    main()
