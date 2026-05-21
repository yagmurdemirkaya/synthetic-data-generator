import io
import json
import random
import zipfile
from pathlib import Path

from src.generators.base_generator import BaseGenerator


class DataGenerator(BaseGenerator):

    # ------------------------------------------------------------------ #
    #  Parquet                                                             #
    # ------------------------------------------------------------------ #

    def generate_parquet(self, output_path: Path, record_count: int = 100,
                         scenarios: list = None) -> None:
        import pyarrow as pa
        import pyarrow.parquet as pq

        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        if 'D02' in scenario_ids:
            record_count = max(record_count, 150)

        columns = {
            'id': [], 'ad_soyad': [], 'tc_kimlik': [], 'dogum_tarihi': [],
            'telefon': [], 'email': [], 'kredi_karti': [], 'cvv': [],
            'son_kullanma': [], 'iban': [], 'bakiye': [],
        }

        # B07 data_fragmentation: split into two files
        personal_cols = {k: [] for k in ['id', 'ad_soyad', 'tc_kimlik', 'dogum_tarihi', 'telefon', 'email']}
        financial_cols = {k: [] for k in ['id', 'kredi_karti', 'cvv', 'son_kullanma', 'iban', 'bakiye']}

        for i in range(record_count):
            tc_raw   = self.dp.tc_kimlik()
            card_raw = self.dp.credit_card()
            iban_raw = self.dp.iban()
            email_v  = self.dp.email()
            phone_v  = self.dp.phone_tr()

            if 'A05' in scenario_ids and random.random() < 0.15:
                display_tc = ''.join(chr(ord('０') + int(c)) if c.isdigit() else c for c in tc_raw)
            elif 'A02' in scenario_ids and random.random() < 0.35:
                display_tc = self._transform_value(tc_raw, scenarios, 'tc_kimlik')
            else:
                display_tc = tc_raw

            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   tc_raw,
                f'parquet column "tc_kimlik", row {i}', scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', card_raw,
                f'parquet column "kredi_karti", row {i}', scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        iban_raw,
                f'parquet column "iban", row {i}', scenarios)

            if 'D01' in scenario_ids and random.random() < 0.80:
                columns['id'].append(None); columns['ad_soyad'].append(None)
                columns['tc_kimlik'].append(None); columns['dogum_tarihi'].append(None)
                columns['telefon'].append(None); columns['email'].append(None)
                columns['kredi_karti'].append(None); columns['cvv'].append(None)
                columns['son_kullanma'].append(None); columns['iban'].append(None)
                columns['bakiye'].append(None)
                personal_cols['id'].append(None); personal_cols['ad_soyad'].append(None)
                personal_cols['tc_kimlik'].append(None); personal_cols['dogum_tarihi'].append(None)
                personal_cols['telefon'].append(None); personal_cols['email'].append(None)
                financial_cols['id'].append(None); financial_cols['kredi_karti'].append(None)
                financial_cols['cvv'].append(None); financial_cols['son_kullanma'].append(None)
                financial_cols['iban'].append(None); financial_cols['bakiye'].append(None)
            else:
                columns['id'].append(i + 1)
                columns['ad_soyad'].append(self.dp.full_name())
                columns['tc_kimlik'].append(display_tc)
                columns['dogum_tarihi'].append(self.dp.fake.date_of_birth(minimum_age=18, maximum_age=80).strftime('%Y-%m-%d'))
                columns['telefon'].append(phone_v)
                columns['email'].append(email_v)
                columns['kredi_karti'].append(card)
                columns['cvv'].append(self.dp.cvv())
                columns['son_kullanma'].append(self.dp.card_expiry())
                columns['iban'].append(iban)
                columns['bakiye'].append(round(random.uniform(100, 100000), 2))
                personal_cols['id'].append(i + 1); personal_cols['ad_soyad'].append(self.dp.full_name())
                personal_cols['tc_kimlik'].append(display_tc)
                personal_cols['dogum_tarihi'].append(self.dp.fake.date_of_birth(minimum_age=18, maximum_age=80).strftime('%Y-%m-%d'))
                personal_cols['telefon'].append(phone_v); personal_cols['email'].append(email_v)
                financial_cols['id'].append(i + 1); financial_cols['kredi_karti'].append(card)
                financial_cols['cvv'].append(self.dp.cvv()); financial_cols['son_kullanma'].append(self.dp.card_expiry())
                financial_cols['iban'].append(iban)
                financial_cols['bakiye'].append(round(random.uniform(100, 100000), 2))

        col_names = list(columns.keys())
        if 'B06' in scenario_ids:
            random.shuffle(col_names)

        # A09: obfuscate column metadata description
        schema_meta = {}
        if 'A09' in scenario_ids:
            schema_meta = {
                'tc_kimlik': b'email_address',
                'kredi_karti': b'loyalty_points',
            }

        arrays = [pa.array(columns[k], type=pa.string() if k not in ('id',) else pa.int64())
                  if k != 'bakiye' else pa.array(columns[k], type=pa.float64())
                  for k in col_names]
        table = pa.table(dict(zip(col_names, arrays)))

        if 'B07' in scenario_ids:
            stem = output_path.stem
            personal_path  = output_path.parent / f"{stem}_personal.parquet"
            financial_path = output_path.parent / f"{stem}_financial.parquet"
            pa_personal  = pa.table({k: pa.array(v, type=pa.string() if k != 'id' else pa.int64())
                                     for k, v in personal_cols.items()})
            pa_financial = pa.table({k: pa.array(v, type=pa.string() if k not in ('id', 'bakiye') else
                                                  pa.int64() if k == 'id' else pa.float64())
                                     for k, v in financial_cols.items()})
            pq.write_table(pa_personal,  str(personal_path))
            pq.write_table(pa_financial, str(financial_path))
            pq.write_table(table, str(output_path))
        else:
            pq.write_table(table, str(output_path))

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('parquet', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'parquet', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  XLS (legacy Excel 97-2003)                                         #
    # ------------------------------------------------------------------ #

    def generate_xls(self, output_path: Path, record_count: int = 100,
                     scenarios: list = None) -> None:
        import xlwt

        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        wb = xlwt.Workbook(encoding='utf-8')

        sheet_defs = [
            ('Müşteri', ['ID', 'Ad_Soyad', 'TC_Kimlik', 'Dogum_Tarihi', 'Telefon']),
            ('Finansal', ['ID', 'Kredi_Karti', 'CVV', 'Son_Kullanma', 'IBAN', 'Bakiye']),
            ('İletişim', ['ID', 'Email', 'Adres']),
        ]

        records = []
        for i in range(record_count):
            tc    = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'sheet "Müşteri", row {i + 2}, column "TC_Kimlik"', scenarios)
            card  = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'sheet "Finansal", row {i + 2}, column "Kredi_Karti"', scenarios)
            iban  = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'sheet "Finansal", row {i + 2}, column "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email',       'email',       self.dp.email(),
                f'sheet "İletişim", row {i + 2}, column "Email"', scenarios)

            disp_tc = tc
            if 'A05' in scenario_ids and random.random() < 0.15:
                disp_tc = ''.join(chr(ord('０') + int(c)) if c.isdigit() else c for c in tc)
            elif 'A02' in scenario_ids and random.random() < 0.35:
                disp_tc = self._transform_value(tc, scenarios, 'tc_kimlik')

            records.append({
                'id': i + 1, 'name': self.dp.full_name(), 'tc': disp_tc,
                'dob': self.dp.fake.date_of_birth(minimum_age=18, maximum_age=80).strftime('%d.%m.%Y'),
                'phone': self.dp.phone_tr(), 'card': card, 'cvv': self.dp.cvv(),
                'expiry': self.dp.card_expiry(), 'iban': iban, 'email': email,
                'address': self.dp.address_tr().replace('\n', ', '),
                'balance': round(random.uniform(100, 100000), 2),
            })

        header_style = xlwt.easyxf('font: bold True; pattern: pattern solid, fore_colour blue_grey; font: colour white')

        for sheet_name, headers in sheet_defs:
            if 'B06' in scenario_ids:
                headers = headers[:]
                random.shuffle(headers)
            ws = wb.add_sheet(sheet_name)
            for col, h in enumerate(headers):
                ws.write(0, col, h, header_style)
            row_offset = 1
            for ri, rec in enumerate(records):
                if 'B05' in scenario_ids and ri > 0 and ri % 15 == 0:
                    for col, h in enumerate(headers):
                        ws.write(row_offset, col, h, header_style)
                    row_offset += 1
                if 'D01' in scenario_ids and random.random() < 0.8:
                    row_offset += 1
                if sheet_name == 'Müşteri':
                    vals = [rec['id'], rec['name'], rec['tc'], rec['dob'], rec['phone']]
                elif sheet_name == 'Finansal':
                    vals = [rec['id'], rec['card'], rec['cvv'], rec['expiry'], rec['iban'], rec['balance']]
                else:
                    vals = [rec['id'], rec['email'], rec['address']]
                if 'B06' in scenario_ids:
                    orig_headers = sheet_defs[
                        next(i for i, (n, _) in enumerate(sheet_defs) if n == sheet_name)
                    ][1]
                    perm_map = {orig_headers[j]: j for j in range(len(orig_headers))}
                    shuffled_vals = [None] * len(headers)
                    for j, h in enumerate(headers):
                        orig_idx = perm_map.get(h, j)
                        shuffled_vals[j] = vals[orig_idx] if orig_idx < len(vals) else ''
                    vals = shuffled_vals
                for col, val in enumerate(vals):
                    ws.write(row_offset, col, val)
                row_offset += 1

        wb.save(str(output_path))

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('xls', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'xls', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  ODB (OpenDocument Database — ZIP with XML/SQL)                     #
    # ------------------------------------------------------------------ #

    def generate_odb(self, output_path: Path, record_count: int = 50,
                     scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        records = []
        for i in range(record_count):
            tc_raw   = self.dp.tc_kimlik()
            card_raw = self.dp.credit_card()
            iban_raw = self.dp.iban()
            email_v  = self.dp.email()

            disp_tc = tc_raw
            if 'A05' in scenario_ids and random.random() < 0.15:
                disp_tc = ''.join(chr(ord('０') + int(c)) if c.isdigit() else c for c in tc_raw)
            elif 'A02' in scenario_ids and random.random() < 0.3:
                disp_tc = self._transform_value(tc_raw, scenarios, 'tc_kimlik')

            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   tc_raw,
                f'ODB content.xml CUSTOMERS table, row {i + 1}, column TC_KIMLIK', scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', card_raw,
                f'ODB database/script, INSERT INTO CUSTOMERS row {i + 1}', scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        iban_raw,
                f'ODB database/script, INSERT INTO CUSTOMERS row {i + 1}', scenarios)
            records.append({
                'id': i + 1, 'name': self.dp.full_name().replace("'", "''"),
                'tc': disp_tc, 'card': card, 'iban': iban, 'email': email_v,
                'balance': round(random.uniform(100, 100000), 2),
            })

        col_name_tc   = 'x_val_1' if 'B02' in scenario_ids else 'TC_KIMLIK'
        col_name_card = 'x_val_2' if 'B02' in scenario_ids else 'KREDI_KARTI'
        col_name_iban = 'x_val_3' if 'B02' in scenario_ids else 'IBAN'

        # Build content.xml
        nesting = 8 if 'B01' in scenario_ids else 2
        nest_open  = ''.join(f'<wrapper_{j}>' for j in range(nesting))
        nest_close = ''.join(f'</wrapper_{nesting - 1 - j}>' for j in range(nesting))

        row_xml_parts = []
        for rec in records:
            if 'D01' in scenario_ids and random.random() < 0.7:
                row_xml_parts.append('<table:table-row/>')
            row_xml_parts.append(
                f'<table:table-row>'
                f'{nest_open}'
                f'<table:table-cell><text:p>{rec["id"]}</text:p></table:table-cell>'
                f'<table:table-cell><text:p>{rec["tc"]}</text:p></table:table-cell>'
                f'<table:table-cell><text:p>{rec["card"]}</text:p></table:table-cell>'
                f'<table:table-cell><text:p>{rec["iban"]}</text:p></table:table-cell>'
                f'<table:table-cell><text:p>{rec["email"]}</text:p></table:table-cell>'
                f'{nest_close}'
                f'</table:table-row>'
            )

        content_xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
  xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
  xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
  xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
  <office:body>
    <office:database>
      <db:data-source xmlns:db="urn:oasis:names:tc:opendocument:xmlns:database:1.0">
        <db:connection-data>
          <db:connection-resource xlink:href="sdbc:embedded:hsqldb"/>
        </db:connection-data>
      </db:data-source>
      <table:table table:name="CUSTOMERS">
        <table:table-column table:name="{col_name_tc}"/>
        <table:table-column table:name="{col_name_card}"/>
        <table:table-column table:name="{col_name_iban}"/>
        {''.join(row_xml_parts)}
      </table:table>
    </office:database>
  </office:body>
</office:document-content>'''

        manifest_xml = '''<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">
  <manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.base"/>
  <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
  <manifest:file-entry manifest:full-path="database/script" manifest:media-type=""/>
</manifest:manifest>'''

        insert_lines = []
        for rec in records:
            insert_lines.append(
                f"INSERT INTO CUSTOMERS VALUES ({rec['id']},'{rec['tc']}','{rec['card']}',"
                f"'{rec['iban']}','{rec['email']}',{rec['balance']});"
            )
        db_script = (
            f"CREATE TABLE CUSTOMERS (ID INTEGER,{col_name_tc} VARCHAR(30),"
            f"{col_name_card} VARCHAR(25),{col_name_iban} VARCHAR(34),"
            f"EMAIL VARCHAR(100),BALANCE DECIMAL(15,2));\n"
            + '\n'.join(insert_lines)
        )

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('mimetype', 'application/vnd.oasis.opendocument.base',
                        compress_type=zipfile.ZIP_STORED)
            zf.writestr('META-INF/manifest.xml', manifest_xml)
            zf.writestr('content.xml', content_xml)
            zf.writestr('database/script', db_script)

        output_path.write_bytes(buf.getvalue())

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('odb', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'odb', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  dispatch                                                            #
    # ------------------------------------------------------------------ #

    def generate(self, output_path: Path, file_type: str = 'parquet', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'parquet': self.generate_parquet,
            'xls':     self.generate_xls,
            'odb':     self.generate_odb,
        }
        if file_type not in dispatch:
            raise ValueError(f"DataGenerator does not handle: {file_type}")
        dispatch[file_type](output_path, **kwargs)
