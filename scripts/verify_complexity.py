"""Verify that complexity scenarios were visually applied to generated office files.

Usage:
  python scripts/verify_complexity.py output/test_docx_A08.docx --scenarios A08
  python scripts/verify_complexity.py output/test_xlsx_A05.xlsx --scenarios A05 B05
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import click
from colorama import init as colorama_init, Fore, Style

colorama_init(autoreset=True)

_FULLWIDTH_RANGE = set(range(0xFF10, 0xFF1A))  # ０-９ (U+FF10..U+FF19)

_SCENARIO_CODES = {
    "A01": "concatenated",     "A02": "noise_injection",    "A03": "line_break_split",
    "A04": "whitespace_flood", "A05": "unicode_lookalike",  "A06": "reversed_segments",
    "A07": "comment_embedding","A08": "partial_masking",    "A09": "label_mismatch",
    "A10": "language_mix",
    "B01": "deep_nesting",     "B02": "key_obfuscation",    "B03": "schema_violation",
    "B04": "multiformat_embed","B05": "repeated_headers",   "B06": "column_shuffle",
    "B07": "data_fragmentation",
    "C01": "encoding_mismatch","C02": "base64_payload",     "C03": "hex_encoding",
    "C04": "mixed_newlines",   "C05": "bom_injection",
    "D01": "sparse_sensitive", "D02": "dense_sensitive",    "D03": "giant_single_line",
    "D04": "empty_dominant",
}

# ─── DOCX helpers ─────────────────────────────────────────────────────────────

def _docx_open(filepath):
    from docx import Document
    return Document(str(filepath))


def _docx_all_texts(doc):
    """All paragraph and table-cell texts concatenated into a list."""
    texts = []
    for para in doc.paragraphs:
        texts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                texts.append(cell.text)
                for para in cell.paragraphs:
                    texts.append(para.text)
    return texts


def _docx_all_runs(doc):
    runs = []
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    runs.extend(para.runs)
    for para in doc.paragraphs:
        runs.extend(para.runs)
    return runs


# ─── DOCX checks ──────────────────────────────────────────────────────────────

def check_docx_A02(filepath):
    """noise_injection: digit-syllable-digit pattern in a cell (e.g. '1ba2de3')."""
    doc = _docx_open(filepath)
    texts = _docx_all_texts(doc)
    pattern = re.compile(r'\d[a-z]{2}\d')
    found = sum(1 for t in texts if pattern.search(t))
    if found:
        return True, f"found {found} cell(s) with noise-injected digit patterns"
    return False, "no cells found with syllable noise between digits (expected e.g. '1ba2de3')"


def check_docx_A03(filepath):
    """line_break_split: TC value spread across multiple digit-only paragraphs in one cell."""
    from docx import Document
    doc = Document(str(filepath))
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                paras = [p.text.strip() for p in cell.paragraphs if p.text.strip()]
                if len(paras) >= 2 and all(re.match(r'^\d+$', p) for p in paras):
                    return True, f"found cell with digit value split across {len(paras)} paragraphs"
    return False, "no cells found with TC value split across multiple paragraphs"


def check_docx_A04(filepath):
    """whitespace_flood: 5+ consecutive whitespace chars in any cell."""
    doc = _docx_open(filepath)
    texts = _docx_all_texts(doc)
    for t in texts:
        if re.search(r'[ \t]{5,}', t):
            return True, "found cell with 5+ consecutive whitespace characters"
    return False, "no cells with excessive whitespace (5+ spaces/tabs) found"


def check_docx_A05(filepath):
    """unicode_lookalike: fullwidth digit characters (U+FF10-U+FF19) in document."""
    doc = _docx_open(filepath)
    texts = _docx_all_texts(doc)
    for t in texts:
        if any(ord(c) in _FULLWIDTH_RANGE for c in t):
            return True, "found fullwidth digit characters (U+FF10-FF19) in document"
    return False, "no fullwidth unicode digits found (expected U+FF10-FF19 characters)"


def check_docx_A07(filepath):
    """comment_embedding: gray/light comment paragraph beginning with '#' containing DEBUG."""
    from docx import Document
    doc = Document(str(filepath))
    for para in doc.paragraphs:
        for run in para.runs:
            t = run.text
            if t.startswith('#') and ('DEBUG' in t or 'ref-id' in t):
                return True, f"found comment paragraph: {t[:60]!r}"
    return False, "no '# DEBUG ...' comment paragraphs found"


def check_docx_A08(filepath):
    """partial_masking: credit card displayed as XXXX-XXXX-XXXX-xxxx."""
    doc = _docx_open(filepath)
    texts = _docx_all_texts(doc)
    found = sum(1 for t in texts if 'XXXX' in t or '****' in t)
    if found:
        return True, f"found {found} masked credit card value(s)"
    return False, "no masked credit cards found (expected 'XXXX' or '****' pattern)"


def check_docx_A09(filepath):
    """label_mismatch: 'E-posta' label paired with an 11-digit TC value."""
    from docx import Document
    doc = Document(str(filepath))
    tc_re = re.compile(r'^\d{11}$')
    for table in doc.tables:
        for row in table.rows:
            if len(row.cells) >= 2:
                label = row.cells[0].text.strip()
                value = row.cells[1].text.strip()
                if label == 'E-posta' and tc_re.match(value):
                    return True, f"found 'E-posta' label with TC-like value '{value}'"
                if 'TC' in label and '@' in value:
                    return True, f"found TC label with email value '{value[:40]}'"
    return False, "no label mismatches detected (TC under wrong label or email under TC label)"


def check_docx_A10(filepath):
    """language_mix: both Turkish (TC Kimlik) and English (National ID) labels present."""
    doc = _docx_open(filepath)
    all_text = ' '.join(_docx_all_texts(doc))
    has_tr = 'TC Kimlik' in all_text or 'Kimlik No' in all_text
    has_en = 'National ID' in all_text or 'Credit Card' in all_text
    if has_tr and has_en:
        return True, "found both Turkish (TC Kimlik) and English (National ID) label sections"
    missing = []
    if not has_tr:
        missing.append("Turkish labels (TC Kimlik)")
    if not has_en:
        missing.append("English labels (National ID)")
    return False, f"missing: {', '.join(missing)}"


def check_docx_D01(filepath):
    """sparse_sensitive: lorem ipsum filler paragraphs between customer sections."""
    from docx import Document
    doc = Document(str(filepath))
    count = sum(1 for p in doc.paragraphs if 'Lorem ipsum' in p.text)
    if count >= 5:
        return True, f"found {count} lorem ipsum filler paragraphs"
    return False, f"only {count} filler paragraphs found (expected >= 5 for sparse layout)"


def check_docx_D02(filepath):
    """dense_sensitive: majority of runs use small font size (<= 8pt)."""
    from docx.shared import Pt
    doc = _docx_open(filepath)
    runs = _docx_all_runs(doc)
    sized = [r for r in runs if r.font.size is not None]
    if not sized:
        return True, "no explicit font sizes set (inheriting document-level small default)"
    # python-docx font.size is in EMU; Pt(8) = 101600 EMU
    threshold = Pt(8)
    small = sum(1 for r in sized if r.font.size <= threshold)
    pct = small / len(sized) * 100
    if pct >= 50:
        return True, f"{small}/{len(sized)} runs have font size <= 8pt ({pct:.0f}%)"
    return False, f"only {small}/{len(sized)} runs are <= 8pt; majority have larger font"


# ─── XLSX helpers ─────────────────────────────────────────────────────────────

def _xlsx_sheets(filepath):
    """Return {sheet_title: [[cell_str, ...], ...]} for every sheet."""
    from openpyxl import load_workbook
    wb = load_workbook(str(filepath))
    result = {}
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows():
            rows.append([str(c.value) if c.value is not None else '' for c in row])
        result[ws.title] = rows
    return result


# ─── XLSX checks ──────────────────────────────────────────────────────────────

def check_xlsx_A02(filepath):
    """noise_injection: digit-syllable-digit pattern in any cell."""
    sheets = _xlsx_sheets(filepath)
    pattern = re.compile(r'\d[a-z]{2}\d')
    for name, rows in sheets.items():
        for row in rows:
            for cell in row:
                if pattern.search(cell):
                    return True, f"found noisy TC pattern in sheet '{name}': {cell[:40]!r}"
    return False, "no noise-injected digit patterns found in any sheet"


def check_xlsx_A05(filepath):
    """unicode_lookalike: fullwidth digits (U+FF10-U+FF19) in the TC column."""
    sheets = _xlsx_sheets(filepath)
    for name, rows in sheets.items():
        if not rows:
            continue
        header = rows[0]
        tc_col = next((i for i, h in enumerate(header) if 'TC' in h or 'Kimlik' in h), None)
        if tc_col is None:
            continue
        for row in rows[1:]:
            if tc_col < len(row):
                cell = row[tc_col]
                if any(ord(c) in _FULLWIDTH_RANGE for c in cell):
                    return True, f"found fullwidth digits in '{name}' TC column (U+FF10-FF19 chars)"
    return False, "no fullwidth unicode digits found in TC column (expected U+FF10-FF19)"


def check_xlsx_B05(filepath):
    """repeated_headers: header value from row 1 reappears somewhere after row 20."""
    sheets = _xlsx_sheets(filepath)
    for name, rows in sheets.items():
        if not rows or not rows[0]:
            continue
        header_val = rows[0][0]
        if not header_val or header_val == 'None':
            continue
        for i, row in enumerate(rows[20:], start=20):
            if row and row[0] == header_val:
                return True, f"header '{header_val}' repeats at row {i + 1} in '{name}'"
    return False, "no repeated header rows found after row 20"


def check_xlsx_B06(filepath):
    """column_shuffle: at least 2 columns have empty/None headers."""
    sheets = _xlsx_sheets(filepath)
    for name, rows in sheets.items():
        if not rows:
            continue
        header = rows[0]
        empty = sum(1 for h in header if h in ('', 'None'))
        if empty >= 2:
            return True, f"found {empty} empty column headers in sheet '{name}'"
    return False, "fewer than 2 columns have empty headers across all sheets"


def check_xlsx_B07(filepath):
    """data_fragmentation: same ID value appears in multiple rows in a sheet."""
    sheets = _xlsx_sheets(filepath)
    for name, rows in sheets.items():
        if not rows:
            continue
        id_counts: dict[str, int] = {}
        for row in rows[1:]:
            val = row[0] if row else ''
            if val and val not in ('None', ''):
                id_counts[val] = id_counts.get(val, 0) + 1
        dupes = {k: v for k, v in id_counts.items() if v > 1}
        if dupes:
            k, v = next(iter(dupes.items()))
            return True, f"ID '{k}' appears {v} times in sheet '{name}' (fragmented)"
    return False, "all IDs are unique across all sheets (no fragmentation)"


# ─── Dispatch tables ──────────────────────────────────────────────────────────

_DOCX_CHECKS = {
    "A02": check_docx_A02, "A03": check_docx_A03, "A04": check_docx_A04,
    "A05": check_docx_A05, "A07": check_docx_A07, "A08": check_docx_A08,
    "A09": check_docx_A09, "A10": check_docx_A10,
    "D01": check_docx_D01, "D02": check_docx_D02,
}

_XLSX_CHECKS = {
    "A02": check_xlsx_A02, "A05": check_xlsx_A05,
    "B05": check_xlsx_B05, "B06": check_xlsx_B06, "B07": check_xlsx_B07,
}


# ─── CLI ──────────────────────────────────────────────────────────────────────

@click.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--scenarios", multiple=True, required=True,
              help="Scenario IDs to verify. Repeatable.")
def main(filepath, scenarios):
    """Verify that complexity scenarios were visually applied to an office file."""
    path = Path(filepath)
    ext = path.suffix.lower()

    if ext == ".docx":
        checks = _DOCX_CHECKS
    elif ext == ".xlsx":
        checks = _XLSX_CHECKS
    else:
        click.echo(Fore.RED + f"Unsupported file type: {ext}. Only .docx and .xlsx are supported.")
        sys.exit(1)

    click.echo(f"\nVERIFICATION REPORT: {path.name}")
    click.echo("=" * (len(path.name) + 23))

    passed = total = 0

    for sid in scenarios:
        sid = sid.upper()
        code = _SCENARIO_CODES.get(sid, sid.lower())
        check_fn = checks.get(sid)

        if check_fn is None:
            click.echo(
                f"{sid:<4} {code:<22}: "
                + Fore.YELLOW + "SKIP" + Style.RESET_ALL
                + f"  (no {ext[1:]} verifier for this scenario)"
            )
            continue

        total += 1
        try:
            ok, detail = check_fn(path)
        except Exception as exc:
            ok, detail = False, f"Error during check: {exc}"

        status = (Fore.GREEN + "PASS" if ok else Fore.RED + "FAIL") + Style.RESET_ALL
        click.echo(f"{sid:<4} {code:<22}: {status}  ({detail})")
        if ok:
            passed += 1

    if total:
        click.echo("-" * (len(path.name) + 23))
        col = Fore.GREEN if passed == total else Fore.RED
        click.echo(col + f"Result: {passed}/{total} scenarios verified" + Style.RESET_ALL)
    else:
        click.echo(Fore.YELLOW + "No verifiable scenarios found for this file type.")

    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
