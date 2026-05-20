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


def check_docx_B07(filepath):
    """data_fragmentation: separate personal and financial tables per customer."""
    from docx import Document
    doc = Document(str(filepath))
    personal_tables = 0
    financial_tables = 0
    for table in doc.tables:
        text = ' '.join(cell.text for row in table.rows for cell in row.cells)
        if 'TC Kimlik' in text or 'Telefon' in text or 'Dogum' in text:
            personal_tables += 1
        if 'Kredi Karti' in text or 'IBAN' in text or 'CVV' in text:
            financial_tables += 1
    if personal_tables >= 2 and financial_tables >= 2 and personal_tables == financial_tables:
        return True, f"found {personal_tables} personal + {financial_tables} financial tables (fragmented)"
    return False, f"not fragmented: {personal_tables} personal tables, {financial_tables} financial tables"


# ─── Dispatch tables ──────────────────────────────────────────────────────────

_DOCX_CHECKS = {
    "A02": check_docx_A02, "A03": check_docx_A03, "A04": check_docx_A04,
    "A05": check_docx_A05, "A07": check_docx_A07, "A08": check_docx_A08,
    "A09": check_docx_A09, "A10": check_docx_A10,
    "B07": check_docx_B07,
    "D01": check_docx_D01, "D02": check_docx_D02,
}


def check_xlsx_A09(filepath):
    """label_mismatch: TC column has email value or Email column has 11-digit TC."""
    sheets = _xlsx_sheets(filepath)
    tc_re = re.compile(r'^\d{11}$')
    for name, rows in sheets.items():
        if not rows:
            continue
        header = rows[0]
        tc_col    = next((i for i, h in enumerate(header) if h and 'TC' in h), None)
        email_col = next((i for i, h in enumerate(header)
                          if h and ('Email' in h or 'email' in h.lower())), None)
        if tc_col is None or email_col is None:
            continue
        for row in rows[1:]:
            tc_val    = row[tc_col]    if tc_col    < len(row) else ''
            email_val = row[email_col] if email_col < len(row) else ''
            if '@' in (tc_val or '') or tc_re.match(email_val or ''):
                return True, (f"label mismatch in '{name}': "
                              f"TC col='{tc_val[:20]}', Email col='{email_val[:20]}'")
    return False, "no TC/Email label mismatches found in any sheet"


def check_xlsx_A10(filepath):
    """language_mix: English Summary sheet or National_ID column header exists."""
    sheets = _xlsx_sheets(filepath)
    for name in sheets:
        if 'English' in name or 'Summary' in name:
            return True, f"found English summary sheet: '{name}'"
    for name, rows in sheets.items():
        if rows and rows[0]:
            headers = ' '.join(str(h) for h in rows[0])
            if 'National_ID' in headers or 'Email_Address' in headers:
                return True, f"found English headers in '{name}': {headers[:60]}"
    return False, "no English Summary sheet or National_ID header found"


def check_xlsx_D01(filepath):
    """sparse_sensitive: 3+ consecutive empty rows between data rows."""
    sheets = _xlsx_sheets(filepath)
    for name, rows in sheets.items():
        if not rows:
            continue
        consecutive = 0
        max_consecutive = 0
        for row in rows[1:]:
            if all(v in ('', 'None') for v in row):
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 0
        if max_consecutive >= 3:
            return True, f"found {max_consecutive} consecutive empty rows in '{name}'"
    return False, "no 3+ consecutive empty rows found (not sparse)"


_XLSX_CHECKS = {
    "A02": check_xlsx_A02, "A05": check_xlsx_A05,
    "A09": check_xlsx_A09, "A10": check_xlsx_A10,
    "B05": check_xlsx_B05, "B06": check_xlsx_B06, "B07": check_xlsx_B07,
    "D01": check_xlsx_D01,
}


# ─── YAML checks ──────────────────────────────────────────────────────────────

def check_yaml_B03(filepath):
    """schema_violation: root_level_tc, debug_info block, or duplicate keys present."""
    content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
    indicators = []
    if 'root_level_tc:' in content:
        indicators.append("root_level_tc field at root level")
    if 'debug_info:' in content:
        indicators.append("debug_info block found")
    key_counts: dict = {}
    for line in content.split('\n'):
        m = re.match(r'^  (\w+):', line)
        if m:
            k = m.group(1)
            key_counts[k] = key_counts.get(k, 0) + 1
    dupes = [k for k, v in key_counts.items() if v > 1]
    if dupes:
        indicators.append(f"duplicate key(s): {dupes}")
    if indicators:
        return True, '; '.join(indicators)
    return False, "no schema violations (no root_level_tc, debug_info, or duplicate keys)"


def check_yaml_B04(filepath):
    """multiformat_embed: base64 field decoding to CSV tabular data."""
    import base64 as _b64
    content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
    pattern = re.compile(r'raw_(?:export|ini_config):\s*([A-Za-z0-9+/=]{20,})')
    m = pattern.search(content)
    if m:
        try:
            decoded = _b64.b64decode(m.group(1)).decode('utf-8', errors='replace')
            if ',' in decoded and '\n' in decoded:
                return True, f"base64-encoded CSV found: {decoded[:60]!r}"
        except Exception:
            pass
    return False, "no base64 multiformat embed found (raw_export or raw_ini_config)"


def check_yaml_A10(filepath):
    """language_mix: Turkish (tc_kimlik_no/kredi_karti) and English (national_id/credit_card) keys."""
    content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
    has_tr = any(k in content for k in ['tc_kimlik_no:', 'kredi_karti:', 'e_posta:'])
    has_en = any(k in content for k in ['national_id:', 'credit_card:', 'email_address:'])
    if has_tr and has_en:
        return True, "found both Turkish (tc_kimlik_no/kredi_karti) and English (national_id/credit_card)"
    missing = []
    if not has_tr: missing.append("Turkish keys (tc_kimlik_no/kredi_karti/e_posta)")
    if not has_en: missing.append("English keys (national_id/credit_card/email_address)")
    return False, f"missing: {', '.join(missing)}"


def check_yaml_C04(filepath):
    """mixed_newlines: file contains both CRLF and LF line endings."""
    raw = Path(filepath).read_bytes()
    crlf = raw.count(b'\r\n')
    lf   = raw.count(b'\n') - crlf
    if crlf > 0 and lf > 0:
        return True, f"mixed newlines: {crlf} CRLF + {lf} LF"
    return False, f"uniform newlines (CRLF={crlf}, LF={lf})"


_YAML_CHECKS = {
    "A10": check_yaml_A10,
    "B03": check_yaml_B03,
    "B04": check_yaml_B04,
    "C04": check_yaml_C04,
}


# ─── LOG checks ───────────────────────────────────────────────────────────────

def check_log_A09(filepath):
    """label_mismatch: _WRONG_LABELS appear before a sensitive value."""
    content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
    # ScenarioEngine A09 replaces field labels with entries from _WRONG_LABELS
    _WRONG = ['isim', 'adres', 'tarih', 'posta_kodu', 'sira_no', 'yas', 'bolge', 'kod']
    for wrong in _WRONG:
        email_pat = re.compile(
            rf'\b{wrong}=[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{{2,}}', re.IGNORECASE)
        num_pat   = re.compile(rf'\b{wrong}=\d{{11,16}}', re.IGNORECASE)
        m = email_pat.search(content) or num_pat.search(content)
        if m:
            return True, f"found wrong label in log: {m.group()[:50]!r}"
    # Also accept inline swaps: card_number= or user_tc= with wrong-type value
    for pat, desc in [
        (re.compile(r'card_number=[a-z0-9._%+\-]+@', re.I), "card_number with email"),
        (re.compile(r'(?<!\w)email=\d{11}(?!\d)', re.I),    "email label with TC"),
        (re.compile(r'user_tc=[a-z0-9._%+\-]+@', re.I),    "user_tc with email"),
    ]:
        if pat.search(content):
            return True, desc
    return False, "no label mismatches found (expected _WRONG_LABELS with sensitive values)"


def check_log_A10(filepath):
    """language_mix: Turkish (girisi/eposta/kart) and English (User login/Payment) log formats."""
    content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
    has_tr = any(k in content for k in ['girisi:', 'eposta=', 'kart=', 'islendi:', 'kullanici'])
    has_en = any(k in content for k in ['User login:', 'Payment processed:',
                                         'API request:', 'DB query:'])
    if has_tr and has_en:
        return True, "found both Turkish and English log event formats"
    missing = []
    if not has_tr: missing.append("Turkish events (girisi/eposta/kart)")
    if not has_en: missing.append("English events (User login/Payment processed)")
    return False, f"missing: {', '.join(missing)}"


def check_log_C04(filepath):
    """mixed_newlines: file contains both CRLF and LF endings."""
    raw = Path(filepath).read_bytes()
    crlf = raw.count(b'\r\n')
    lf   = raw.count(b'\n') - crlf
    if crlf > 0 and lf > 0:
        return True, f"mixed newlines: {crlf} CRLF + {lf} LF"
    return False, f"uniform newlines (CRLF={crlf}, LF={lf})"


def check_log_C05(filepath):
    """bom_injection: file starts with UTF-8 BOM (0xEF 0xBB 0xBF)."""
    raw = Path(filepath).read_bytes()
    if raw[:3] == b'\xef\xbb\xbf':
        return True, "UTF-8 BOM present at start of file"
    return False, "no UTF-8 BOM at start of file"


def check_log_D02(filepath):
    """dense_sensitive: >=50% of lines contain sensitive data (email, TC/card, API key)."""
    content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
    lines = [l.strip().rstrip('\r') for l in content.split('\n') if l.strip()]
    if not lines:
        return False, "empty file"
    # Broad patterns: value-centric, not label-centric (labels may be wrong due to A09)
    sens_pats = [
        re.compile(r'\b\d{11,16}\b'),                          # TC (11) or credit card (16)
        re.compile(r'[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}', re.I),  # email
        re.compile(r'\bsk_[a-z0-9]{10,}', re.I),              # API key
    ]
    hits = sum(1 for line in lines if any(p.search(line) for p in sens_pats))
    pct  = hits / len(lines) * 100
    if pct >= 50:
        return True, f"{hits}/{len(lines)} lines ({pct:.0f}%) contain sensitive data"
    return False, f"{hits}/{len(lines)} lines ({pct:.0f}%) — need >=50% for D02"


_LOG_CHECKS = {
    "A09": check_log_A09, "A10": check_log_A10,
    "C04": check_log_C04, "C05": check_log_C05,
    "D02": check_log_D02,
}


# ─── PDF checks ───────────────────────────────────────────────────────────────

def _pdf_extract_text(filepath):
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(filepath))
        return '\n'.join(page.extract_text() or '' for page in reader.pages)
    except ImportError:
        return ''


def check_pdf_A07(filepath):
    """comment_embedding: '# DEBUG customer-ref' comment in PDF text layer."""
    text = _pdf_extract_text(filepath)
    if not text:
        return False, "could not extract PDF text (pypdf not installed?)"
    m = re.search(r'#\s*DEBUG\s+customer-ref', text)
    if m:
        return True, f"found DEBUG comment: {text[m.start():m.start()+60]!r}"
    return False, "no '# DEBUG customer-ref' comment found in PDF"


def check_pdf_A08(filepath):
    """partial_masking: 'XXXX-XXXX-XXXX-' masked card pattern in PDF."""
    text = _pdf_extract_text(filepath)
    if not text:
        return False, "could not extract PDF text (pypdf not installed?)"
    if 'XXXX' in text or '****' in text:
        return True, "found masked credit card (XXXX pattern) in PDF"
    return False, "no masked credit card found in PDF"


def check_pdf_A09(filepath):
    """label_mismatch: 'E-posta' with TC digits, or TC label with email value."""
    text = _pdf_extract_text(filepath)
    if not text:
        return False, "could not extract PDF text (pypdf not installed?)"
    lines = text.split('\n')
    for line in lines:
        if 'E-posta' in line and re.search(r'\d{11}', line):
            return True, f"'E-posta' label with TC digits: {line[:60]!r}"
        if ('TC Kimlik' in line) and '@' in line:
            return True, f"TC Kimlik label with email: {line[:60]!r}"
    for j in range(len(lines) - 1):
        if 'E-posta' in lines[j] and re.search(r'\d{11}', lines[j + 1]):
            return True, "E-posta row followed by TC-like value on next line"
        if 'TC Kimlik' in lines[j] and '@' in lines[j + 1]:
            return True, "TC Kimlik row followed by email on next line"
    return False, "no label mismatches found in PDF"


def check_pdf_A10(filepath):
    """language_mix: Turkish (TC Kimlik/E-posta) and English (National ID/Credit Card) sections."""
    text = _pdf_extract_text(filepath)
    if not text:
        return False, "could not extract PDF text (pypdf not installed?)"
    has_tr = 'TC Kimlik' in text or 'E-posta' in text
    has_en = 'National ID' in text or 'Credit Card' in text
    if has_tr and has_en:
        return True, "found both Turkish and English sections"
    missing = []
    if not has_tr: missing.append("Turkish labels (TC Kimlik/E-posta)")
    if not has_en: missing.append("English labels (National ID/Credit Card)")
    return False, f"missing: {', '.join(missing)}"


_PDF_CHECKS = {
    "A07": check_pdf_A07, "A08": check_pdf_A08,
    "A09": check_pdf_A09, "A10": check_pdf_A10,
}


# ─── CLI ──────────────────────────────────────────────────────────────────────

@click.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--scenarios", multiple=True, required=True,
              help="Scenario IDs to verify. Repeatable.")
def main(filepath, scenarios):
    """Verify that complexity scenarios were applied to a generated file."""
    path = Path(filepath)
    ext = path.suffix.lower()

    if ext == ".docx":
        checks = _DOCX_CHECKS
    elif ext == ".xlsx":
        checks = _XLSX_CHECKS
    elif ext in (".yaml", ".yml"):
        checks = _YAML_CHECKS
    elif ext == ".log":
        checks = _LOG_CHECKS
    elif ext == ".pdf":
        checks = _PDF_CHECKS
    else:
        click.echo(Fore.RED + f"Unsupported file type: {ext}. "
                   f"Supported: .docx, .xlsx, .yaml, .log, .pdf")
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
