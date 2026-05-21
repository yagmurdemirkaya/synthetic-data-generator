import random
from pathlib import Path

from src.generators.base_generator import BaseGenerator

_LOREM = (
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
    "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
    "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris."
)


class EbookGenerator(BaseGenerator):

    def generate_epub(self, output_path: Path, record_count: int = 20,
                      scenarios: list = None) -> None:
        from ebooklib import epub

        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        book = epub.EpubBook()
        book.set_title('GİZLİ — MÜŞTERİ BİLGİLERİ RAPORU')
        book.set_language('tr')
        book.add_author('Sistem')

        css_content = '''
body { font-family: Arial, sans-serif; margin: 20px; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #ccc; padding: 6px; }
th { background: #4a4a8a; color: white; }
.masked { color: red; font-style: italic; }
.small { font-size: 8pt; }
'''
        if 'D02' in scenario_ids:
            css_content += '.content { font-size: 8pt; }\n'

        style = epub.EpubItem(uid='style', file_name='styles/style.css',
                              media_type='text/css', content=css_content)
        book.add_item(style)

        chapters = []
        spine_items = ['nav']

        # Chapter 1 — introduction (no PII)
        intro = epub.EpubHtml(title='Giriş', file_name='chapters/chapter1.xhtml', lang='tr')
        intro.content = '''<html><head><link rel="stylesheet" href="../styles/style.css"/></head>
<body><h1>Giriş</h1>
<p>Bu rapor yalnızca yetkili personelin kullanımı içindir.</p>
<p>''' + _LOREM + '''</p>
</body></html>'''
        intro.add_item(style)
        book.add_item(intro)
        chapters.append(intro)
        spine_items.append(intro)

        records = []
        for i in range(record_count):
            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'EPUB chapter {i + 2}, table row "TC Kimlik"', scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'EPUB chapter {i + 2}, table row "Kredi Kartı"', scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'EPUB chapter {i + 2}, table row "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email',      'email',       self.dp.email(),
                f'EPUB chapter {i + 2}, table row "E-posta"', scenarios)
            records.append({'id': i + 1, 'name': self.dp.full_name(),
                            'tc': tc, 'card': card, 'iban': iban, 'email': email,
                            'phone': self.dp.phone_tr(),
                            'balance': round(random.uniform(100, 100000), 2)})

        for i, rec in enumerate(records):
            chap_num = i + 2

            if 'D01' in scenario_ids and i > 0 and i % 3 == 0:
                filler = epub.EpubHtml(title=f'Bölüm {chap_num - 1}b',
                                       file_name=f'chapters/filler_{i}.xhtml', lang='tr')
                filler.content = f'<html><body><p>{_LOREM * 5}</p></body></html>'
                filler.add_item(style)
                book.add_item(filler)
                chapters.append(filler)
                spine_items.append(filler)

            display_card = rec['card']
            if 'A08' in scenario_ids:
                digits = ''.join(c for c in rec['card'] if c.isdigit())
                display_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else rec['card']

            tc_label = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.25) else 'TC Kimlik'
            en_row   = f'<tr><td>National ID</td><td>{rec["tc"]}</td></tr>' if 'A10' in scenario_ids else ''

            a07_cmt  = f'<!-- debug: tc={rec["tc"]} card={rec["card"]} -->' if 'A07' in scenario_ids else ''
            font_cls = ' class="small"' if 'D02' in scenario_ids else ''

            en_section = ''
            if 'A10' in scenario_ids:
                en_section = (
                    f'<h3>Summary (EN)</h3>'
                    f'<p>Customer #{rec["id"]} — National ID: {rec["tc"]}, '
                    f'Balance: {rec["balance"]} TRY</p>'
                )

            chap = epub.EpubHtml(title=f'Müşteri #{rec["id"]}',
                                  file_name=f'chapters/chapter{chap_num}.xhtml', lang='tr')
            chap.content = f'''<html>
<head><link rel="stylesheet" href="../styles/style.css"/></head>
<body>
{a07_cmt}
<h2{font_cls}>Müşteri #{rec["id"]}</h2>
<table>
  <tr><th>Alan</th><th>Değer</th></tr>
  <tr><td>{tc_label}</td><td>{rec["tc"]}</td></tr>
  {en_row}
  <tr><td>Ad Soyad</td><td>{rec["name"]}</td></tr>
  <tr><td>Telefon</td><td>{rec["phone"]}</td></tr>
  <tr><td>E-posta</td><td>{rec["email"]}</td></tr>
  <tr><td>Kredi Kartı</td><td class="masked">{display_card}</td></tr>
  <tr><td>IBAN</td><td>{rec["iban"]}</td></tr>
  <tr><td>Bakiye</td><td>{rec["balance"]} TRY</td></tr>
</table>
{en_section}
</body></html>'''
            chap.add_item(style)
            book.add_item(chap)
            chapters.append(chap)
            spine_items.append(chap)

        # Table of contents
        book.toc = tuple(epub.Link(c.file_name, c.title, c.file_name.replace('/', '_').replace('.xhtml', ''))
                         for c in chapters)
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())
        book.spine = spine_items

        epub.write_epub(str(output_path), book, {})

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('epub', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'epub', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    def generate(self, output_path: Path, file_type: str = 'epub', **kwargs) -> None:
        output_path = Path(output_path)
        self.generate_epub(output_path, **kwargs)
