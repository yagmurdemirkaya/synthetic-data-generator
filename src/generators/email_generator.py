import csv
import io
import random
import uuid
from datetime import datetime, timedelta
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from src.generators.base_generator import BaseGenerator


class EmailGenerator(BaseGenerator):

    def generate_eml(self, output_path: Path, record_count: int = 10,
                     scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        thread_count = max(record_count, 3) if 'D01' in scenario_ids else 1
        all_sensitive = []

        # Build the main (outer) MIME message
        outer = MIMEMultipart('mixed')
        sender = f"{self.dp.full_name().replace(' ', '.').lower()}@sirket.com"
        receiver = f"yetkili@sirket.com"
        outer['From'] = sender
        outer['To'] = receiver
        outer['CC'] = f"yonetici@sirket.com"
        outer['Subject'] = f"Müşteri Bilgileri Raporu — {datetime.now().strftime('%Y-%m-%d')}"
        outer['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S +0300')
        outer['Message-ID'] = f"<{uuid.uuid4().hex}@sirket.com>"

        rec_id = 1

        # Sensitive data in headers
        hdr_tc = self._record_and_get(rec_id, 'tc_kimlik', 'tc_kimlik', self.dp.tc_kimlik(),
            'EML header X-TC-Reference', scenarios)
        rec_id += 1
        hdr_card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
            'EML header X-Card-Reference', scenarios)
        rec_id += 1
        outer['X-TC-Reference']   = hdr_tc
        outer['X-Card-Reference'] = hdr_card
        all_sensitive.extend([hdr_tc, hdr_card])

        if 'A07' in scenario_ids:
            outer['X-Debug-TC']   = hdr_tc
            outer['X-Debug-Card'] = hdr_card

        # Build HTML body with customer table
        body_records = []
        for i in range(max(record_count, 3)):
            tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'EML HTML body, table row {i + 1}, column "TC Kimlik"', scenarios)
            rec_id += 1
            card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'EML HTML body, table row {i + 1}, column "Kredi Kartı"', scenarios)
            rec_id += 1
            iban = self._record_and_get(rec_id, 'iban',        'iban',        self.dp.iban(),
                f'EML HTML body, table row {i + 1}, column "IBAN"', scenarios)
            rec_id += 1
            email = self._record_and_get(rec_id, 'email',      'email',       self.dp.email(),
                f'EML HTML body, table row {i + 1}, column "E-posta"', scenarios)
            rec_id += 1
            body_records.append({'id': i + 1, 'name': self.dp.full_name(),
                                  'tc': tc, 'card': card, 'iban': iban, 'email': email})
            all_sensitive.extend([tc, card, iban, email])

        tc_label = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.25) else 'TC Kimlik'
        en_col   = '<th>National ID</th>' if 'A10' in scenario_ids else ''

        a07_comment = ''
        if 'A07' in scenario_ids:
            a07_comment = f'<!-- debug: tc={body_records[0]["tc"]} card={body_records[0]["card"]} -->'

        rows_html = ''
        for rec in body_records:
            a04_space = '&nbsp;&nbsp;' if 'A04' in scenario_ids else ''
            rows_html += (
                f'<tr><td>{rec["id"]}</td>'
                f'<td>{rec["name"]}</td>'
                f'<td>{tc_label}: {a04_space}{rec["tc"]}</td>'
                f'<td>{rec["email"]}</td>'
                f'<td>{rec["card"]}</td>'
                f'<td>{rec["iban"]}</td></tr>'
            )

        html_body = f'''<html><head><meta charset="UTF-8"/></head>
<body>
{a07_comment}
<p>Sayın Yetkili,</p>
<p>Aşağıda müşteri bilgileri yer almaktadır:</p>
<table border="1" cellpadding="4">
  <tr><th>ID</th><th>Ad Soyad</th><th>{tc_label}</th>
      <th>E-posta</th>{en_col}<th>Kredi Kartı</th><th>IBAN</th></tr>
  {rows_html}
</table>
<p>Saygılarımla,<br/>Müşteri Hizmetleri</p>
</body></html>'''

        plain_body = '\n'.join(
            [f"Sayın Yetkili,", "", "Müşteri Bilgileri:"]
            + [f"{r['id']}. {r['name']} | {tc_label}: {r['tc']} | {r['email']} | {r['card']} | {r['iban']}"
               for r in body_records]
        )

        # C01: misleading charset declaration
        charset = 'latin-1' if 'C01' in scenario_ids else 'utf-8'

        if 'C04' in scenario_ids:
            mixed_body = ''
            for idx, line in enumerate(html_body.split('\n')):
                mixed_body += line + ('\r\n' if idx % 3 == 0 else '\n')
            html_body = mixed_body

        if 'C05' in scenario_ids:
            html_body = '﻿' + html_body

        html_part  = MIMEText(html_body,  'html',  charset)
        plain_part = MIMEText(plain_body, 'plain', 'utf-8')

        alt = MIMEMultipart('alternative')
        alt.attach(plain_part)
        alt.attach(html_part)
        outer.attach(alt)

        # Build CSV attachment
        csv_buf = io.StringIO()
        w = csv.writer(csv_buf, lineterminator='\n')
        w.writerow(['ID', 'Ad_Soyad', 'TC_Kimlik', 'Kredi_Karti', 'IBAN', 'Email'])
        for rec in body_records:
            att_tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'EML attachment "musteri_data.csv", row {rec["id"] + 1}, column TC_Kimlik', scenarios)
            rec_id += 1
            att_card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'EML attachment "musteri_data.csv", row {rec["id"] + 1}, column Kredi_Karti', scenarios)
            rec_id += 1
            w.writerow([rec['id'], rec['name'], att_tc, att_card, rec['iban'], rec['email']])
            all_sensitive.extend([att_tc, att_card])

        att = MIMEBase('application', 'octet-stream')
        att.set_payload(csv_buf.getvalue().encode('utf-8'))
        encoders.encode_base64(att)
        att.add_header('Content-Disposition', 'attachment', filename='musteri_data.csv')
        outer.attach(att)

        # D01: add thread messages (chained email simulation)
        thread_lines = []
        for t in range(thread_count - 1):
            t_tc   = self._record_and_get(rec_id, 'tc_kimlik', 'tc_kimlik', self.dp.tc_kimlik(),
                f'EML thread message #{t + 1}, quoted body TC Kimlik', scenarios)
            rec_id += 1
            all_sensitive.append(t_tc)
            d = (datetime.now() - timedelta(days=thread_count - t)).strftime('%Y-%m-%d %H:%M')
            thread_lines.append(
                f"\n\n--- Mesaj #{t + 1} [{d}] ---\n"
                f"Konu: Re: Müşteri Bilgileri\nTC: {t_tc}\n"
            )

        if thread_lines:
            thread_part = MIMEText('\n'.join(thread_lines), 'plain', 'utf-8')
            outer.attach(thread_part)

        output_path.write_bytes(outer.as_bytes())

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('eml', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'eml', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    def generate(self, output_path: Path, file_type: str = 'eml', **kwargs) -> None:
        output_path = Path(output_path)
        self.generate_eml(output_path, **kwargs)
