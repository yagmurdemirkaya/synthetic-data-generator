import random
from datetime import datetime
from pathlib import Path

from src.generators.base_generator import BaseGenerator

_LOREM = (
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
    "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua."
)


class PresentationGenerator(BaseGenerator):

    # ------------------------------------------------------------------ #
    #  PPTX                                                                #
    # ------------------------------------------------------------------ #

    def generate_pptx(self, output_path: Path, record_count: int = 10,
                      scenarios: list = None) -> None:
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor

        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        prs = Presentation()
        prs.slide_width  = Inches(10)
        prs.slide_height = Inches(7.5)

        blank_layout = prs.slide_layouts[6]
        title_layout = prs.slide_layouts[0]

        # Slide 1 — title
        slide = prs.slides.add_slide(title_layout)
        slide.shapes.title.text = "GİZLİ — MÜŞTERİ BİLGİLERİ SUNUMU"
        slide.placeholders[1].text = f"{datetime.now().strftime('%Y-%m-%d')} — YETKİLİ KULLANIM"

        per_slide = 3 if 'D02' in scenario_ids else 1
        records = []

        for i in range(record_count):
            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'slide {i // per_slide + 2}, table row "TC Kimlik"', scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'slide {i // per_slide + 2}, table row "Kredi Kartı"', scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'slide {i // per_slide + 2}, table row "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email',      'email',       self.dp.email(),
                f'slide {i // per_slide + 2}, table row "E-posta"', scenarios)
            records.append({'id': i + 1, 'name': self.dp.full_name(),
                            'tc': tc, 'card': card, 'iban': iban, 'email': email,
                            'phone': self.dp.phone_tr(),
                            'balance': round(random.uniform(100, 100000), 2)})

        for idx in range(0, len(records), per_slide):
            chunk = records[idx:idx + per_slide]

            if 'D01' in scenario_ids:
                filler = prs.slides.add_slide(blank_layout)
                tf = filler.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(5))
                tf.text_frame.text = _LOREM

            slide = prs.slides.add_slide(blank_layout)
            slide_num = idx // per_slide + 2

            title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(9), Inches(0.6))
            title_box.text_frame.text = (
                f"Müşteri #{chunk[0]['id']}"
                + (f"—{chunk[-1]['id']}" if len(chunk) > 1 else "")
            )
            title_box.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
            title_box.text_frame.paragraphs[0].runs[0].font.bold = True
            title_box.text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x2e, 0x2e, 0x5e)

            y_pos = 0.9
            for rec in chunk:
                display_card = rec['card']
                if 'A08' in scenario_ids:
                    digits = ''.join(c for c in rec['card'] if c.isdigit())
                    display_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else rec['card']

                tc_label  = 'E-posta'     if ('A09' in scenario_ids and random.random() < 0.25) else 'TC Kimlik'
                en_suffix = ' / National ID' if 'A10' in scenario_ids else ''

                rows_data = [
                    (f"TC Kimlik{en_suffix}", tc_label, rec['tc']),
                    ("Ad Soyad", "Name" if 'A10' in scenario_ids else "Ad Soyad", rec['name']),
                    ("Telefon", "Phone" if 'A10' in scenario_ids else "Telefon", rec['phone']),
                    ("E-posta", "Email" if 'A10' in scenario_ids else "E-posta", rec['email']),
                    ("Kredi Kartı", "Credit Card" if 'A10' in scenario_ids else "Kredi Kartı", display_card),
                    ("IBAN", "IBAN", rec['iban']),
                ]

                tbl_rows = len(rows_data) + 1
                tbl_cols = 2
                tbl_h    = Inches(min(tbl_rows * 0.3, 2.8))
                tbl_w    = Inches(8)

                table = slide.shapes.add_table(tbl_rows, tbl_cols, Inches(1), Inches(y_pos), tbl_w, tbl_h).table
                table.cell(0, 0).text = 'Alan'
                table.cell(0, 1).text = 'Değer'
                for r, (_, label, val) in enumerate(rows_data):
                    table.cell(r + 1, 0).text = label
                    cell = table.cell(r + 1, 1)
                    cell.text = str(val)
                    if 'A08' in scenario_ids and 'XXXX' in str(val):
                        cell.text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(0xcc, 0x00, 0x00)
                    if 'D02' in scenario_ids:
                        for paragraph in cell.text_frame.paragraphs:
                            for run in paragraph.runs:
                                run.font.size = Pt(8)

                y_pos += (tbl_rows * 0.3 + 0.2)

        prs.save(str(output_path))

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('pptx', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'pptx', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  PPT (legacy — structured text with .ppt extension)                 #
    # ------------------------------------------------------------------ #

    def generate_ppt(self, output_path: Path, record_count: int = 10,
                     scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        lines = ["Slide 1", "Title: GİZLİ — MÜŞTERİ BİLGİLERİ", "---", ""]

        for i in range(record_count):
            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'PPT slide {i + 2}, field "TC Kimlik"', scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'PPT slide {i + 2}, field "Kredi Kartı"', scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'PPT slide {i + 2}, field "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email',      'email',       self.dp.email(),
                f'PPT slide {i + 2}, field "E-posta"', scenarios)

            display_card = card
            if 'A08' in scenario_ids:
                digits = ''.join(c for c in card if c.isdigit())
                display_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else card

            tc_label = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.25) else 'TC Kimlik'
            en_sfx   = ' / National ID' if 'A10' in scenario_ids else ''

            if 'D01' in scenario_ids:
                lines += [f"Slide {i * 2 + 1}", "Title: (boş sayfa)", _LOREM, "---", ""]

            lines += [
                f"Slide {i + 2}",
                f"Title: Müşteri #{i + 1}",
                f"{tc_label}{en_sfx}: {tc}",
                f"Ad Soyad: {self.dp.full_name()}",
                f"Telefon: {self.dp.phone_tr()}",
                f"E-posta: {email}",
                f"Kredi Kartı: {display_card}",
                f"IBAN: {iban}",
                "---", "",
            ]

        content = '\n'.join(lines)
        for val in [tc, card, iban, email]:
            content = self._apply_text_scenarios(content, scenarios, val)

        output_path.write_text(content, encoding='utf-8')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('ppt', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'ppt', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  MSG (Outlook message — structured text)                            #
    # ------------------------------------------------------------------ #

    def generate_msg(self, output_path: Path, record_count: int = 10,
                     scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        messages = []
        for i in range(record_count):
            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'MSG body, message #{i + 1}, field "TC Kimlik"', scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'MSG body, message #{i + 1}, field "Kredi Kartı"', scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'MSG body, message #{i + 1}, field "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email',      'email',       self.dp.email(),
                f'MSG header X-Customer-Email, message #{i + 1}', scenarios)

            disp_card = card
            if 'A08' in scenario_ids:
                digits = ''.join(c for c in card if c.isdigit())
                disp_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else card

            tc_label  = 'E-posta'  if ('A09' in scenario_ids and random.random() < 0.25) else 'TC Kimlik'
            en_line   = f"National ID: {tc}\n" if 'A10' in scenario_ids else ''
            a07_hdr   = f"X-Debug-TC: {tc}\nX-Debug-Card: {card}\n" if 'A07' in scenario_ids else ''
            a04_space = '   ' if 'A04' in scenario_ids else ''

            whitespace_tc = f"  {tc}  " if 'A04' in scenario_ids else tc

            body_lines = [
                "Sayın Yetkili,",
                "",
                "Aşağıda müşteri bilgileri yer almaktadır:",
                "",
                f"Ad Soyad{a04_space}: {self.dp.full_name()}",
                f"{tc_label}{a04_space}: {whitespace_tc}",
                en_line,
                f"Telefon{a04_space}: {self.dp.phone_tr()}",
                f"E-posta{a04_space}: {email}",
                f"Kredi Kartı{a04_space}: {disp_card}",
                f"IBAN{a04_space}: {iban}",
                "",
                "Saygılarımla,",
                "Müşteri Hizmetleri",
            ]

            msg_block = (
                f"FROM: musteri.hizmetleri@sirket.com\n"
                f"TO: yetkili@sirket.com\n"
                f"SUBJECT: Müşteri Bilgileri Raporu #{i + 1}\n"
                f"DATE: {self.dp.fake.date_time_this_year().strftime('%a, %d %b %Y %H:%M:%S +0300')}\n"
                f"X-Customer-Email: {email}\n"
                f"{a07_hdr}"
                f"\n[BODY START]\n"
                + '\n'.join(body_lines)
                + f"\n[BODY END]\n"
                + "=" * 60 + "\n"
            )
            messages.append(msg_block)

        content = '\n'.join(messages)
        for val in [tc, card, iban, email]:
            content = self._apply_text_scenarios(content, scenarios, val)

        output_path.write_text(content, encoding='utf-8')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('msg', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'msg', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  PUB (Publisher — HTML-structured content with .pub extension)      #
    # ------------------------------------------------------------------ #

    def generate_pub(self, output_path: Path, record_count: int = 5,
                     scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        api_key_val = self.dp.api_key(prefix='sk')
        api_key = self._record_and_get(1, 'api_key', 'api_key', api_key_val,
                                       'PUB sidebar, credentials box', scenarios)

        items = []
        for i in range(record_count):
            tc   = self._record_and_get(i + 2, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'PUB text box #{i + 1}, field "TC Kimlik"', scenarios)
            card = self._record_and_get(i + 2, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'PUB text box #{i + 1}, field "Kredi Kartı"', scenarios)
            iban = self._record_and_get(i + 2, 'iban',        'iban',        self.dp.iban(),
                f'PUB text box #{i + 1}, field "IBAN"', scenarios)
            email = self._record_and_get(i + 2, 'email',      'email',       self.dp.email(),
                f'PUB text box #{i + 1}, field "E-posta"', scenarios)

            disp_card = card
            if 'A08' in scenario_ids:
                digits = ''.join(c for c in card if c.isdigit())
                disp_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else card

            tc_label  = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.25) else 'TC Kimlik'
            en_label  = ' (National ID)' if 'A10' in scenario_ids else ''
            items.append(
                f'    <div class="customer-block">'
                f'<h3>Müşteri #{i + 1}</h3>'
                f'<p>{tc_label}{en_label}: {tc}</p>'
                f'<p>Ad: {self.dp.full_name()}</p>'
                f'<p>Kart: {disp_card}</p>'
                f'<p>IBAN: {iban}</p>'
                f'<p>E-posta: {email}</p>'
                f'</div>'
            )

        content = f'''<!-- PUB format — generated as HTML-structured content -->
<!-- publisher-version: 2016 -->
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/><title>GİZLİ BÜLTEN — MÜŞTERİ RAPORU</title></head>
<body>
  <header><h1>GİZLİ BÜLTEN — MÜŞTERİ RAPORU</h1></header>
  <aside class="sidebar">
    <h2>Credentials</h2>
    <p>API Key: {api_key}</p>
  </aside>
  <main>
{''.join(items)}
  </main>
</body>
</html>'''

        sensitive_vals = [api_key] + [v for i in range(record_count) for v in []]
        for val in [api_key]:
            content = self._apply_text_scenarios(content, scenarios, val)

        output_path.write_text(content, encoding='utf-8')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('pub', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'pub', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'api_key'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  dispatch                                                            #
    # ------------------------------------------------------------------ #

    def generate(self, output_path: Path, file_type: str = 'pptx', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'pptx': self.generate_pptx,
            'ppt':  self.generate_ppt,
            'msg':  self.generate_msg,
            'pub':  self.generate_pub,
        }
        if file_type not in dispatch:
            raise ValueError(f"PresentationGenerator does not handle: {file_type}")
        dispatch[file_type](output_path, **kwargs)
