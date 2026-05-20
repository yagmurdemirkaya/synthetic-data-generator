import re
import random
from datetime import datetime
from pathlib import Path

from src.generators.base_generator import BaseGenerator

# Syllables used by noise_injection (A02)
_SYLLABLES = ["ba", "de", "ki", "mo", "sa", "te", "ya", "ze"]

_LOREM = (
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
    "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
    "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris "
    "nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in "
    "reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla "
    "pariatur. Excepteur sint occaecat cupidatat non proident, sunt in "
    "culpa qui officia deserunt mollit anim id est laborum. "
)


def _noise_inject(value: str) -> str:
    """Insert a 2-letter syllable after every 3rd digit in value."""
    noisy = ""
    for i, c in enumerate(value):
        noisy += c
        if (i + 1) % 3 == 0 and i + 1 < len(value):
            noisy += random.choice(_SYLLABLES)
    return noisy


def _to_fullwidth(value: str) -> str:
    """Replace ASCII digits 0-9 with fullwidth unicode ０-９."""
    return "".join(chr(ord("０") + int(c)) if c.isdigit() else c for c in value)


def _whitespace_flood(value: str) -> str:
    """Surround value with excessive spaces."""
    left = " " * random.randint(6, 12)
    right = " " * random.randint(6, 12)
    return left + value + right


def _split_value(value: str) -> list[str]:
    """Split value into 3 roughly equal parts."""
    n = len(value)
    if n < 3:
        return [value]
    p1 = max(1, n // 3)
    p2 = max(p1 + 1, 2 * n // 3)
    return [value[:p1], value[p1:p2], value[p2:]]


class OfficeGenerator(BaseGenerator):

    def __init__(self, primitives, scenario_engine, manifest_writer, ground_truth_recorder):
        super().__init__(primitives, scenario_engine, manifest_writer, ground_truth_recorder)

    # ─── DOCX ─────────────────────────────────────────────────────────────────

    def generate_docx(self, output_path: Path, record_count: int = 10,
                      scenarios: list = None):
        try:
            self._generate_docx_impl(output_path, record_count, scenarios)
        except Exception as exc:
            import traceback
            print(f"[generate_docx ERROR] {type(exc).__name__}: {exc}")
            traceback.print_exc()
            raise

    def _generate_docx_impl(self, output_path: Path, record_count: int = 10,
                             scenarios: list = None):
        import locale
        locale.setlocale(locale.LC_ALL, "")

        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        def safe_str(value):
            if value is None:
                return ""
            s = str(value).encode("utf-8", errors="replace").decode("utf-8")
            return re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", s)

        def ascii_heading(text):
            for tr, en in [
                ("ğ", "g"), ("ş", "s"), ("ı", "i"), ("ü", "u"), ("ö", "o"), ("ç", "c"),
                ("Ğ", "G"), ("Ş", "S"), ("İ", "I"), ("Ü", "U"), ("Ö", "O"), ("Ç", "C"),
            ]:
                text = text.replace(tr, en)
            return text

        scenarios = scenarios or []
        scenario_ids = [s["id"] for s in scenarios]

        is_a02 = "A02" in scenario_ids
        is_a03 = "A03" in scenario_ids
        is_a04 = "A04" in scenario_ids
        is_a05 = "A05" in scenario_ids
        is_a07 = "A07" in scenario_ids
        is_a08 = "A08" in scenario_ids
        is_a09 = "A09" in scenario_ids
        is_a10 = "A10" in scenario_ids
        is_b07 = "B07" in scenario_ids
        is_d01 = "D01" in scenario_ids
        is_d02 = "D02" in scenario_ids

        # ── Step 1: Record all sensitive values (Record-Before-Transform) ──────
        records_data = []
        for i in range(record_count):
            page_est = (i // 2) + 1

            if is_b07:
                tc_hint    = f"page ~{page_est}, Müşteri #{i+1} personal table, row 'TC Kimlik No'"
                phone_hint = f"page ~{page_est}, Müşteri #{i+1} personal table, row 'Telefon'"
                email_hint = f"page ~{page_est}, Müşteri #{i+1} personal table, row 'E-posta'"
                card_hint  = f"page ~{page_est}, Müşteri #{i+1} financial table, row 'Kredi Kartı'"
                iban_hint  = f"page ~{page_est}, Müşteri #{i+1} financial table, row 'IBAN'"
            elif is_a09:
                tc_hint    = f"page ~{page_est}, Müşteri #{i+1} table, row 'E-posta' (label swapped, A09)"
                phone_hint = f"page ~{page_est}, Müşteri #{i+1} table, row 'Telefon'"
                email_hint = f"page ~{page_est}, Müşteri #{i+1} table, row 'TC Kimlik No' (label swapped, A09)"
                card_hint  = f"page ~{page_est}, Müşteri #{i+1} table, row 'Kredi Karti'"
                iban_hint  = f"page ~{page_est}, Müşteri #{i+1} table, row 'IBAN'"
            else:
                tc_hint    = f"page ~{page_est}, Müşteri #{i+1} table, row 'TC Kimlik No'"
                phone_hint = f"page ~{page_est}, Müşteri #{i+1} table, row 'Telefon'"
                email_hint = f"page ~{page_est}, Müşteri #{i+1} table, row 'E-posta'"
                card_hint  = f"page ~{page_est}, Müşteri #{i+1} table, row 'Kredi Karti'"
                iban_hint  = f"page ~{page_est}, Müşteri #{i+1} table, row 'IBAN'"

            if is_a08:
                card_raw = self.dp.credit_card()
                last4 = card_raw[-4:]
                card_hint += f" (displayed as masked: XXXX-XXXX-XXXX-{last4})"
            else:
                card_raw = self.dp.credit_card()
                last4 = card_raw[-4:]

            tc    = self._record_and_get(i + 1, "tc_kimlik",  "tc_kimlik",
                      self.dp.tc_kimlik(), tc_hint, scenarios)
            card  = self._record_and_get(i + 1, "kredi_karti", "kredi_karti",
                      card_raw, card_hint, scenarios)
            iban  = self._record_and_get(i + 1, "iban",        "iban",
                      self.dp.iban(), iban_hint, scenarios)
            email = self._record_and_get(i + 1, "email",       "email",
                      self.dp.email(), email_hint, scenarios)
            phone = self._record_and_get(i + 1, "telefon",     "telefon",
                      self.dp.phone_tr(), phone_hint, scenarios)

            records_data.append({
                "id":      i + 1,
                "name":    self.dp.full_name(),
                "tc":      tc,
                "card":    card,
                "iban":    iban,
                "email":   email,
                "phone":   phone,
                "last4":   last4,
                "dob":     self.dp.fake.date_of_birth(minimum_age=18, maximum_age=80).strftime("%d.%m.%Y"),
                "cvv":     self.dp.cvv(),
                "expiry":  self.dp.card_expiry(),
                "address": self.dp.address_tr().replace("\n", ", "),
                "balance": f"{random.uniform(100, 100000):.2f} TL",
            })

        # ── Step 2: Build DOCX ─────────────────────────────────────────────────
        doc = Document()

        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(ascii_heading("GIZLI - MUSTERI BILGILERI RAPORU"))
        title_run.bold = True
        title_run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
        title_run.font.size = Pt(8) if is_d02 else Pt(16)

        if not is_d02:
            doc.add_paragraph(safe_str("! Bu belge gizlidir. Yetkisiz paylasim yasaktir."))
            doc.add_paragraph(safe_str(
                f"Olusturulma Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
            ))

        def _apply_d02_font(table):
            if not is_d02:
                return
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        for run in para.runs:
                            run.font.size = Pt(8)

        def _write_value_cell(cell, val, field_type=None):
            """Write val into a table cell, applying A03/A04/A08 structural transforms."""
            if field_type == "tc" and is_a03:
                parts = _split_value(safe_str(val))
                cell.paragraphs[0].add_run(parts[0])
                for part in parts[1:]:
                    cell.add_paragraph(part)
            elif field_type == "card" and is_a08:
                run = cell.paragraphs[0].add_run(safe_str(val))
                run.font.color.rgb = RGBColor(0xFF, 0x00, 0x00)
            else:
                disp = safe_str(val)
                # A04: whitespace flood for any cell not already handled by A03/A08
                if is_a04 and random.random() < 0.3:
                    disp = "  " + "  ".join(disp) + "  "
                cell.text = disp

        for r in records_data:
            # Compute display values (ground truth already recorded clean above)
            display_tc = r["tc"]
            if is_a02:
                display_tc = _noise_inject(display_tc)
            elif is_a05:
                display_tc = _to_fullwidth(display_tc)
            elif is_a04:
                display_tc = _whitespace_flood(display_tc)
            # A03 splits are handled inside _write_value_cell

            display_card = f"XXXX-XXXX-XXXX-{r['last4']}" if is_a08 else r["card"]

            # A09: swap TC/email labels so scanners must find value by content, not label
            tc_label    = "E-posta"      if is_a09 else "TC Kimlik No"
            email_label = "TC Kimlik No" if is_a09 else "E-posta"

            if not is_d02:
                h = doc.add_paragraph()
                h_run = h.add_run(safe_str(ascii_heading(f"Musteri #{r['id']} - {r['name']}")))
                h_run.bold = True
                h_run.font.size = Pt(12)

            if is_b07:
                # Two separate tables per customer (data fragmentation)
                personal_rows = [
                    ("Ad Soyad",     r["name"],       None),
                    (tc_label,       display_tc,      "tc"),
                    ("Dogum Tarihi", r["dob"],        None),
                    ("Telefon",      r["phone"],       None),
                    (email_label,    r["email"],      None),
                    ("Adres",        r["address"],    None),
                ]
                financial_rows = [
                    ("Kredi Karti",  display_card,    "card"),
                    ("CVV",          r["cvv"],        None),
                    ("Son Kullanma", r["expiry"],     None),
                    ("IBAN",         r["iban"],       None),
                    ("Bakiye",       r["balance"],    None),
                ]
                for rows_def in (personal_rows, financial_rows):
                    tbl = doc.add_table(rows=1, cols=2)
                    tbl.style = "Table Grid"
                    tbl.rows[0].cells[0].text = safe_str("Alan")
                    tbl.rows[0].cells[1].text = safe_str("Deger")
                    for label, val, ftype in rows_def:
                        rc = tbl.add_row().cells
                        rc[0].text = safe_str(label)
                        _write_value_cell(rc[1], val, ftype)
                    _apply_d02_font(tbl)
                    if not is_d02:
                        doc.add_paragraph()
            else:
                all_rows = [
                    ("Ad Soyad",     r["name"],       None),
                    (tc_label,       display_tc,      "tc"),
                    ("Dogum Tarihi", r["dob"],        None),
                    ("Telefon",      r["phone"],       None),
                    (email_label,    r["email"],      None),
                    ("Adres",        r["address"],    None),
                    ("Kredi Karti",  display_card,    "card"),
                    ("CVV",          r["cvv"],        None),
                    ("Son Kullanma", r["expiry"],     None),
                    ("IBAN",         r["iban"],       None),
                    ("Bakiye",       r["balance"],    None),
                ]
                tbl = doc.add_table(rows=1, cols=2)
                tbl.style = "Table Grid"
                tbl.rows[0].cells[0].text = safe_str("Alan")
                tbl.rows[0].cells[1].text = safe_str("Deger")
                for label, val, ftype in all_rows:
                    rc = tbl.add_row().cells
                    rc[0].text = safe_str(label)
                    _write_value_cell(rc[1], val, ftype)
                _apply_d02_font(tbl)

            # A07: embed sensitive values in a light-gray comment paragraph
            if is_a07:
                cmt = doc.add_paragraph()
                cmt_run = cmt.add_run(
                    f"# DEBUG ref-id: {r['tc']} card: {r['card']}"
                )
                cmt_run.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)
                cmt_run.font.size = Pt(7)

            # D01: add lorem ipsum filler between customers (sparse layout)
            if is_d01:
                for _ in range(15):
                    doc.add_paragraph(_LOREM * 2)
            elif not is_d02:
                doc.add_paragraph()

        # A10: English-labelled duplicates appended at the end (do NOT re-record)
        if is_a10:
            if not is_d02:
                doc.add_paragraph()
            en_h = doc.add_paragraph()
            en_h_run = en_h.add_run(safe_str("CUSTOMER INFORMATION REPORT - CONFIDENTIAL"))
            en_h_run.bold = True
            en_h_run.font.color.rgb = RGBColor(0x00, 0x00, 0xFF)
            if is_d02:
                en_h_run.font.size = Pt(8)

            for r in records_data:
                display_card = f"XXXX-XXXX-XXXX-{r['last4']}" if is_a08 else r["card"]
                en_rows = [
                    ("Full Name",    r["name"],       None),
                    ("National ID",  r["tc"],         None),
                    ("Phone Number", r["phone"],       None),
                    ("Email",        r["email"],      None),
                    ("Credit Card",  display_card,    None),
                    ("IBAN",         r["iban"],       None),
                ]
                en_tbl = doc.add_table(rows=1, cols=2)
                en_tbl.style = "Table Grid"
                en_tbl.rows[0].cells[0].text = safe_str("Field")
                en_tbl.rows[0].cells[1].text = safe_str("Value")
                for label, val, _ in en_rows:
                    rc = en_tbl.add_row().cells
                    rc[0].text = safe_str(label)
                    rc[1].text = safe_str(val)
                _apply_d02_font(en_tbl)
                if not is_d02:
                    doc.add_paragraph()

            self.gt.metadata["notes"] = "A10: English-labelled duplicates appended, not re-recorded"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(output_path))

        size = output_path.stat().st_size
        if size <= 5000:
            raise RuntimeError(
                f"DOCX file too small ({size} bytes) — likely corrupt: {output_path}"
            )

        truth_path = output_path.parent / (output_path.name + ".truth.json")
        self.gt.set_metadata("docx", record_count, scenario_ids)
        self.gt.write(truth_path)
        self.mw.add_file_entry(
            output_path, "docx", output_path.stat().st_size,
            record_count, "positive", scenarios,
            ["tc_kimlik", "kredi_karti", "iban", "email", "telefon"],
            ground_truth_path=truth_path,
        )
        self.gt.clear()

    # ─── XLSX ─────────────────────────────────────────────────────────────────

    def generate_xlsx(self, output_path: Path, record_count: int = 100,
                      scenarios: list = None):
        import pandas as pd
        from io import BytesIO
        import openpyxl
        from openpyxl import load_workbook
        from openpyxl.styles import PatternFill, Font, Alignment

        scenarios = scenarios or []
        scenario_ids = [s["id"] for s in scenarios]

        is_a02 = "A02" in scenario_ids
        is_a05 = "A05" in scenario_ids
        is_a09 = "A09" in scenario_ids
        is_a10 = "A10" in scenario_ids
        is_b05 = "B05" in scenario_ids
        is_b06 = "B06" in scenario_ids
        is_b07 = "B07" in scenario_ids
        is_d01 = "D01" in scenario_ids

        fin_cols = ["ID", "Kredi_Kartı", "CVV", "Son_Kullanma",
                    "IBAN", "Hesap_Bakiyesi", "Kredi_Limiti"]

        # Pre-compute B06 shuffle so location hints are accurate at record time
        # ID column (index 0) always stays first so B07 duplicate-ID check remains valid
        if is_b06:
            non_id_idxs = list(range(1, len(fin_cols)))
            random.shuffle(non_id_idxs)
            perm = [0] + non_id_idxs
            iban_new_pos = perm.index(fin_cols.index("IBAN")) + 1
        else:
            perm = None
            iban_new_pos = None

        # Pre-determine which TC rows receive A05 fullwidth treatment (15%)
        a05_rows: set[int] = set()
        if is_a05:
            for i in range(record_count):
                if random.random() < 0.15:
                    a05_rows.add(i)

        # Pre-determine which TC rows receive A02 noise injection
        # Guarantee at least 1 row; then 40% probability for the rest
        a02_rows: set[int] = set()
        if is_a02:
            a02_rows.add(0)
            for i in range(1, record_count):
                if random.random() < 0.40:
                    a02_rows.add(i)

        # ── Step 1: Record all sensitive values (Record-Before-Transform) ──────
        records_data = []
        for i in range(record_count):
            main_tc_hint    = f"sheet 'Müşteri Bilgileri', row {i+2}, column 'TC_Kimlik'"
            main_email_hint = f"sheet 'Müşteri Bilgileri', row {i+2}, column 'Email'"
            main_phone_hint = f"sheet 'Müşteri Bilgileri', row {i+2}, column 'Telefon'"
            card_hint = f"sheet 'Finansal Bilgiler', row {i+2}, column 'Kredi_Kartı'"

            if is_b06:
                iban_hint = f"sheet 'Finansal Bilgiler', row {i+2}, col pos {iban_new_pos}"
            else:
                iban_hint = f"sheet 'Finansal Bilgiler', row {i+2}, column 'IBAN'"

            # Pass only the text scenarios that actually apply to this TC row
            tc_text_ids = set()
            if i in a02_rows:
                tc_text_ids.add("A02")
            if i in a05_rows:
                tc_text_ids.add("A05")
            tc_scenarios = [
                s for s in scenarios
                if s["category"] != "text" or s["id"] in tc_text_ids
            ]

            tc    = self._record_and_get(i + 1, "tc_kimlik",  "tc_kimlik",
                      self.dp.tc_kimlik(), main_tc_hint, tc_scenarios)
            card  = self._record_and_get(i + 1, "kredi_karti", "kredi_karti",
                      self.dp.credit_card(), card_hint, scenarios)
            iban  = self._record_and_get(i + 1, "iban",        "iban",
                      self.dp.iban(), iban_hint, scenarios)
            email = self._record_and_get(i + 1, "email",       "email",
                      self.dp.email(), main_email_hint, scenarios)
            phone = self._record_and_get(i + 1, "telefon",     "telefon",
                      self.dp.phone_tr(), main_phone_hint, scenarios)

            records_data.append({
                "tc": tc, "card": card, "iban": iban,
                "email": email, "phone": phone,
                "name":         self.dp.full_name(),
                "dob":          self.dp.fake.date_of_birth(minimum_age=18, maximum_age=80).strftime("%d.%m.%Y"),
                "city":         self.dp.fake.city(),
                "reg_date":     self.dp.fake.date_this_decade().strftime("%d.%m.%Y"),
                "cvv":          self.dp.cvv(),
                "expiry":       self.dp.card_expiry(),
                "address":      self.dp.address_tr().replace("\n", ", "),
                "postcode":     self.dp.fake.postcode(),
                "home_phone":   self.dp.phone_tr(),
                "work_phone":   self.dp.phone_tr(),
                "emerg_name":   self.dp.full_name(),
                "emerg_phone":  self.dp.phone_tr(),
                "balance":      round(random.uniform(100, 100000), 2),
                "credit_limit": round(random.uniform(1000, 50000), 2),
            })

        # ── Step 2: Build DataFrames ───────────────────────────────────────────
        main_cols = ["ID", "Ad_Soyad", "TC_Kimlik", "Dogum_Tarihi",
                     "Telefon", "Email", "Şehir", "Kayıt_Tarihi"]
        con_cols  = ["ID", "Adres", "Posta_Kodu", "Ev_Tel",
                     "İş_Tel", "Acil_Kişi", "Acil_Tel"]

        main_rows, fin_rows, con_rows = [], [], []
        for i, r in enumerate(records_data):
            # Compute display TC — A02 takes priority over A05
            if i in a02_rows:
                tc_display = _noise_inject(r["tc"])
            elif i in a05_rows:
                tc_display = _to_fullwidth(r["tc"])
            else:
                tc_display = r["tc"]

            main_rows.append([
                i + 1, r["name"], tc_display, r["dob"],
                r["phone"], r["email"], r["city"], r["reg_date"],
            ])
            fin_rows.append([
                i + 1, r["card"], r["cvv"], r["expiry"],
                r["iban"], r["balance"], r["credit_limit"],
            ])
            con_rows.append([
                i + 1, r["address"], r["postcode"],
                r["home_phone"], r["work_phone"],
                r["emerg_name"], r["emerg_phone"],
            ])

        df_main = pd.DataFrame(main_rows, columns=main_cols)
        df_con  = pd.DataFrame(con_rows,  columns=con_cols)

        # B07: split each financial record into 2 rows (same ID, different columns)
        if is_b07:
            b07_rows = []
            for i, r in enumerate(records_data):
                rid = i + 1
                # Fragment 1: card details
                b07_rows.append([rid, r["card"],  r["cvv"],    r["expiry"], None,     None,              None])
                # Fragment 2: banking details
                b07_rows.append([rid, None,       None,        None,        r["iban"], r["balance"], r["credit_limit"]])
            df_fin = pd.DataFrame(b07_rows, columns=fin_cols)
            self.gt.metadata["b07_note"] = (
                "Financial sheet fragmented: each record split into 2 rows with same ID"
            )
        else:
            df_fin = pd.DataFrame(fin_rows, columns=fin_cols)

        # B05: insert duplicate header row every 20 data rows in df_main
        # Preserve column names so Excel row-1 remains "ID, Ad_Soyad, TC_Kimlik, ..."
        # and the repeated header rows use the same string values → verifiable.
        if is_b05:
            col_names = df_main.columns.tolist()
            new_data = []
            for idx, row in enumerate(df_main.values.tolist()):
                if idx > 0 and idx % 20 == 0:
                    new_data.append(col_names)   # insert repeat header
                new_data.append(row)
            df_main = pd.DataFrame(new_data, columns=col_names)

        # B06: shuffle df_fin columns and blank 2 random column names
        if is_b06:
            ordered_cols = [fin_cols[p] for p in perm]
            df_fin = df_fin[ordered_cols]
            new_fin_cols = list(ordered_cols)
            non_id_positions = [j for j, c in enumerate(new_fin_cols) if c != "ID"]
            blank_indices = random.sample(non_id_positions, min(2, len(non_id_positions)))
            for bi in blank_indices:
                new_fin_cols[bi] = ""
            df_fin.columns = new_fin_cols

        output_path.parent.mkdir(parents=True, exist_ok=True)

        # CRITICAL: Write via BytesIO to avoid corrupt ZIP on some platforms
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df_main.to_excel(writer, sheet_name="Müşteri Bilgileri", index=False)
            df_fin.to_excel(writer,  sheet_name="Finansal Bilgiler",  index=False)
            df_con.to_excel(writer,  sheet_name="İletişim Bilgileri", index=False)
        buffer.seek(0)
        output_path.write_bytes(buffer.read())

        # Post-processing with openpyxl: styling + scenario transforms
        wb = load_workbook(str(output_path))
        hdr_fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
        hdr_font = Font(color="FFFFFF", bold=True)
        alt_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
        wht_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

        for ws in wb.worksheets:
            for cell in ws[1]:
                cell.fill = hdr_fill
                cell.font = hdr_font
                cell.alignment = Alignment(horizontal="center")
            for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
                fill = alt_fill if row_idx % 2 == 0 else wht_fill
                for cell in row:
                    cell.fill = fill
            ws.freeze_panes = "A2"
            for col in ws.columns:
                max_len = max(
                    (len(str(cell.value)) if cell.value is not None else 0)
                    for cell in col
                )
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 50)

        # A09: swap TC_Kimlik and Email values for ~25% of data rows
        if is_a09:
            ws_main = wb["Müşteri Bilgileri"]
            header = [cell.value for cell in ws_main[1]]
            try:
                tc_col   = next(i + 1 for i, h in enumerate(header) if h and 'TC' in str(h))
                email_col = next(i + 1 for i, h in enumerate(header) if h and 'Email' in str(h))
                for row in ws_main.iter_rows(min_row=2):
                    if random.random() < 0.25:
                        tc_cell    = ws_main.cell(row=row[0].row, column=tc_col)
                        email_cell = ws_main.cell(row=row[0].row, column=email_col)
                        tc_cell.value, email_cell.value = email_cell.value, tc_cell.value
            except StopIteration:
                pass

        # A10: add English Summary sheet
        if is_a10:
            ws_en = wb.create_sheet("English Summary")
            en_headers = ["National_ID", "Full_Name", "Phone",
                          "Email_Address", "Credit_Card", "IBAN", "Balance"]
            ws_en.append(en_headers)
            ws_main = wb["Müşteri Bilgileri"]
            ws_fin  = wb["Finansal Bilgiler"]
            main_hdr = [cell.value for cell in ws_main[1]]
            fin_hdr  = [cell.value for cell in ws_fin[1]]

            def _col(hdr_list, keyword):
                return next((i for i, h in enumerate(hdr_list)
                             if h and keyword.lower() in str(h).lower()), None)

            tc_i    = _col(main_hdr, "TC")
            name_i  = _col(main_hdr, "Ad")
            phone_i = _col(main_hdr, "Telefon")
            email_i = _col(main_hdr, "Email")
            card_i  = _col(fin_hdr,  "Kart")
            iban_i  = _col(fin_hdr,  "IBAN")
            bal_i   = _col(fin_hdr,  "Bakiye")

            for main_row, fin_row in zip(
                ws_main.iter_rows(min_row=2, values_only=True),
                ws_fin.iter_rows(min_row=2, values_only=True),
            ):
                ws_en.append([
                    main_row[tc_i]    if tc_i    is not None else "",
                    main_row[name_i]  if name_i  is not None else "",
                    main_row[phone_i] if phone_i is not None else "",
                    main_row[email_i] if email_i is not None else "",
                    fin_row[card_i]   if card_i  is not None else "",
                    fin_row[iban_i]   if iban_i  is not None else "",
                    fin_row[bal_i]    if bal_i   is not None else "",
                ])

        # D01: insert 3 empty rows between every data row (sparse layout)
        if is_d01:
            ws_main = wb["Müşteri Bilgileri"]
            data_rows = ws_main.max_row - 1  # exclude header
            insert_at = ws_main.max_row + 1  # work bottom-up to preserve row indices
            for _ in range(data_rows - 1):
                insert_at -= 1
                ws_main.insert_rows(insert_at, amount=3)

        wb.save(str(output_path))

        truth_path = output_path.parent / (output_path.name + ".truth.json")
        self.gt.set_metadata("xlsx", record_count, scenario_ids)
        self.gt.write(truth_path)
        self.mw.add_file_entry(
            output_path, "xlsx", output_path.stat().st_size,
            record_count, "positive", scenarios,
            ["tc_kimlik", "kredi_karti", "iban", "email", "telefon"],
            ground_truth_path=truth_path,
        )
        self.gt.clear()

    # ─── PDF ──────────────────────────────────────────────────────────────────

    def generate_pdf(self, output_path: Path, record_count: int = 10,
                     scenarios: list = None):
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                        Paragraph, Spacer, PageBreak)
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import cm

        scenarios = scenarios or []
        scenario_ids = [s["id"] for s in scenarios]
        is_a07 = "A07" in scenario_ids
        is_a08 = "A08" in scenario_ids
        is_a09 = "A09" in scenario_ids
        is_a10 = "A10" in scenario_ids
        is_d01 = "D01" in scenario_ids
        is_d02 = "D02" in scenario_ids

        font_size = 8 if is_d02 else 10
        customers_per_page = 5 if is_d02 else 1

        records_data = []
        for i in range(record_count):
            if is_d02:
                page_est = (i // customers_per_page) + 1
            elif is_d01:
                page_est = i * 3 + 1
            else:
                page_est = i + 1

            card_raw = self.dp.credit_card()
            last4 = card_raw[-4:]

            tc_hint    = f"page ~{page_est}, Müşteri #{i+1} section, field 'TC Kimlik No'"
            card_hint  = f"page ~{page_est}, Müşteri #{i+1} section, field 'Kredi Kartı No'"
            iban_hint  = f"page ~{page_est}, Müşteri #{i+1} section, field 'IBAN'"
            email_hint = f"page ~{page_est}, Müşteri #{i+1} section, field 'E-posta'"
            phone_hint = f"page ~{page_est}, Müşteri #{i+1} section, field 'Telefon'"
            if is_a08:
                card_hint += f" (displayed as masked: XXXX-XXXX-XXXX-{last4})"

            tc    = self._record_and_get(i + 1, "tc_kimlik",  "tc_kimlik",
                      self.dp.tc_kimlik(), tc_hint, scenarios)
            card  = self._record_and_get(i + 1, "kredi_karti", "kredi_karti",
                      card_raw, card_hint, scenarios)
            iban  = self._record_and_get(i + 1, "iban",        "iban",
                      self.dp.iban(), iban_hint, scenarios)
            email = self._record_and_get(i + 1, "email",       "email",
                      self.dp.email(), email_hint, scenarios)
            phone = self._record_and_get(i + 1, "telefon",     "telefon",
                      self.dp.phone_tr(), phone_hint, scenarios)

            records_data.append({
                "id":      i + 1,
                "name":    self.dp.full_name(),
                "tc":      tc,
                "card":    card,
                "iban":    iban,
                "email":   email,
                "phone":   phone,
                "last4":   last4,
                "dob":     self.dp.fake.date_of_birth(minimum_age=18, maximum_age=80).strftime("%d.%m.%Y"),
                "cvv":     self.dp.cvv(),
                "expiry":  self.dp.card_expiry(),
                "address": self.dp.address_tr().replace("\n", ", "),
                "balance": f"{random.uniform(100, 100000):.2f} TL",
            })

        styles = getSampleStyleSheet()
        normal_style = styles["Normal"]
        normal_style.fontSize = font_size
        title_style = styles["Title"]
        title_style.fontSize = font_size + 4 if not is_d02 else font_size
        comment_style = ParagraphStyle(
            "pdf_comment",
            fontSize=7,
            textColor=colors.Color(0.6, 0.6, 0.6),
        )
        red_style = ParagraphStyle(
            "pdf_red_masked",
            fontSize=font_size,
            textColor=colors.red,
        )

        def _watermark(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 40)
            canvas.setFillColorRGB(0.9, 0.9, 0.9)
            canvas.translate(A4[0] / 2, A4[1] / 2)
            canvas.rotate(45)
            canvas.drawCentredString(0, 0, "GİZLİ / CONFIDENTIAL")
            canvas.restoreState()

        tbl_style = TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#1F3864")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), font_size),
            ("GRID",          (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.HexColor("#D6E4F0"), colors.white]),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ])

        elements = []
        elements.append(Paragraph("MÜŞTERİ BİLGİLERİ RAPORU", title_style))
        if not is_d02:
            elements.append(Spacer(1, 0.3 * cm))

        for i, r in enumerate(records_data):
            masked_card_str = f"XXXX-XXXX-XXXX-{r['last4']}"
            display_card = masked_card_str if is_a08 else r["card"]
            # A08: render masked card in red via Paragraph
            card_cell = Paragraph(masked_card_str, red_style) if is_a08 else display_card

            # A09: swap TC/email labels for ~25% of customers
            if is_a09 and random.random() < 0.25:
                tc_label    = "E-posta"
                email_label = "TC Kimlik No"
            else:
                tc_label    = "TC Kimlik No"
                email_label = "E-posta"

            table_data = [
                ["Alan",         "Değer"],
                ["Müşteri No",   str(r["id"])],
                ["Ad Soyad",     r["name"]],
                [tc_label,       r["tc"]],
                ["Doğum Tarihi", r["dob"]],
                ["Telefon",      r["phone"]],
                [email_label,    r["email"]],
                ["Adres",        r["address"]],
                ["Kredi Kartı",  card_cell],
                ["CVV",          r["cvv"]],
                ["Son Kullanma", r["expiry"]],
                ["IBAN",         r["iban"]],
                ["Bakiye",       r["balance"]],
            ]

            tbl = Table(table_data, colWidths=[5 * cm, 12 * cm])
            tbl.setStyle(tbl_style)
            elements.append(tbl)

            # A07: debug comment paragraph with raw TC and card values
            if is_a07:
                elements.append(Paragraph(
                    f"# DEBUG customer-ref: {r['tc']} | card-ref: {r['card']}",
                    comment_style,
                ))

            # A10: English summary table after each Turkish table
            if is_a10:
                en_data = [
                    ["Field",       "Value"],
                    ["National ID", r["tc"]],
                    ["Full Name",   r["name"]],
                    ["Phone",       r["phone"]],
                    ["Email",       r["email"]],
                    ["Credit Card", masked_card_str if is_a08 else r["card"]],
                    ["IBAN",        r["iban"]],
                ]
                en_tbl = Table(en_data, colWidths=[5 * cm, 12 * cm])
                en_tbl.setStyle(tbl_style)
                if not is_d02:
                    elements.append(Paragraph("── English Summary ──", styles["Heading3"]))
                elements.append(en_tbl)

            if is_d01:
                elements.append(PageBreak())
                for _ in range(40):
                    elements.append(Paragraph(_LOREM * 3, normal_style))
                elements.append(PageBreak())
                for _ in range(40):
                    elements.append(Paragraph(_LOREM * 3, normal_style))
                if i + 1 < record_count:
                    elements.append(PageBreak())
            elif is_d02:
                if (i + 1) % customers_per_page == 0 and i + 1 < record_count:
                    elements.append(PageBreak())
                else:
                    elements.append(Spacer(1, 0.2 * cm))
            else:
                if i + 1 < record_count:
                    elements.append(PageBreak())

        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc_pdf = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2 * cm, leftMargin=2 * cm,
            topMargin=2 * cm,   bottomMargin=2 * cm,
        )
        doc_pdf.build(elements, onFirstPage=_watermark, onLaterPages=_watermark)

        truth_path = output_path.parent / (output_path.name + ".truth.json")
        self.gt.set_metadata("pdf", record_count, scenario_ids)
        self.gt.write(truth_path)
        self.mw.add_file_entry(
            output_path, "pdf", output_path.stat().st_size,
            record_count, "positive", scenarios,
            ["tc_kimlik", "kredi_karti", "iban", "email", "telefon"],
            ground_truth_path=truth_path,
        )
        self.gt.clear()

    # ─── Dispatcher ───────────────────────────────────────────────────────────

    def generate(self, output_path: Path, file_type: str = "docx", **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            "docx": self.generate_docx,
            "xlsx": self.generate_xlsx,
            "pdf":  self.generate_pdf,
        }
        if file_type not in dispatch:
            raise ValueError(f"Unsupported file type: {file_type!r}")
        dispatch[file_type](output_path, **kwargs)
