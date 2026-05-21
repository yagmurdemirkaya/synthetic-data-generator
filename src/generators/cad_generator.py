import random
from pathlib import Path

from src.generators.base_generator import BaseGenerator

_LOREM_WORDS = ['Lorem', 'ipsum', 'dolor', 'sit', 'amet', 'consectetur', 'adipiscing']


class CadGenerator(BaseGenerator):

    # ------------------------------------------------------------------ #
    #  DXF                                                                 #
    # ------------------------------------------------------------------ #

    def generate_dxf(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        rec_id = 1
        sensitive = []

        tc_vals   = []
        card_vals = []
        iban_vals = []
        email_vals = []

        count = 2 if 'D01' in scenario_ids else (8 if 'D02' in scenario_ids else 4)

        for i in range(count):
            tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'DXF TEXT entity #{i + 1} in ENTITIES section, field "TC_KIMLIK"', scenarios)
            rec_id += 1
            card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'DXF COMMENT (999 group) near entity #{i + 1}', scenarios)
            rec_id += 1
            iban = self._record_and_get(rec_id, 'iban',        'iban',        self.dp.iban(),
                f'DXF ATTRIB entity #{i + 1}, tag "IBAN_NO"', scenarios)
            rec_id += 1
            email = self._record_and_get(rec_id, 'email',      'email',       self.dp.email(),
                f'DXF HEADER variable $LASTSAVEDBY, record #{i + 1}', scenarios)
            rec_id += 1
            tc_vals.append(tc); card_vals.append(card)
            iban_vals.append(iban); email_vals.append(email)
            sensitive.extend([tc, card, iban, email])

        header_section = f'''  0
SECTION
  2
HEADER
  9
$ACADVER
  1
AC1015
  9
$DWGCODEPAGE
  3
ANSI_1254
  9
$LASTSAVEDBY
  1
{email_vals[0]}
  0
ENDSEC
'''

        entities = []
        entity_id = 100

        for i in range(count):
            disp_tc = tc_vals[i]
            if 'A02' in scenario_ids and random.random() < 0.35:
                disp_tc = self._transform_value(tc_vals[i], scenarios, 'tc_kimlik')

            attr_tag = 'EMAIL_ADDR' if ('A09' in scenario_ids and random.random() < 0.3) else 'TC_KIMLIK'

            if 'A07' in scenario_ids:
                entities.append(f'999\nTC_KIMLIK: {tc_vals[i]}\n999\nKREDI_KARTI: {card_vals[i]}')

            x = random.uniform(0, 100)
            y = random.uniform(0, 100)

            entities.append(f'''  0
TEXT
  5
{entity_id:X}
  8
0
 10
{x:.4f}
 20
{y:.4f}
 30
0.0
 40
2.5
  1
{disp_tc}
  7
STANDARD''')
            entity_id += 1

            entities.append(f'''  0
ATTRIB
  5
{entity_id:X}
  8
CUSTOMER_DATA
 10
{x + 5:.4f}
 20
{y:.4f}
 30
0.0
 40
2.0
  1
{iban_vals[i]}
  2
{attr_tag}''')
            entity_id += 1

            if 'D01' in scenario_ids:
                for _ in range(random.randint(5, 15)):
                    cx, cy = random.uniform(0, 200), random.uniform(0, 200)
                    entities.append(f'''  0
LINE
  5
{entity_id:X}
  8
0
 10
{cx:.4f}
 20
{cy:.4f}
 30
0.0
 11
{cx + random.uniform(1, 20):.4f}
 21
{cy + random.uniform(1, 20):.4f}
 31
0.0''')
                    entity_id += 1

        entity_section = '  0\nSECTION\n  2\nENTITIES\n' + '\n'.join(entities) + '\n  0\nENDSEC\n'

        content = f'''  0
SECTION
  2
COMMENT
999
DXF generated for security scanner testing — GIZLI
  0
ENDSEC
{header_section}{entity_section}  0
EOF
'''
        # Apply A02 text scenarios to tc values
        for val in sensitive:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('dxf', count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'dxf', output_path.stat().st_size,
                               count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  DWG (binary header + embedded ASCII text)                         #
    # ------------------------------------------------------------------ #

    def generate_dwg(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        rec_id = 1
        count = 2 if 'D02' in scenario_ids else 3

        text_blocks = []
        for i in range(count):
            tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'DWG binary file, embedded text block #{i + 1}, field TC_KIMLIK', scenarios)
            rec_id += 1
            card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'DWG binary file, embedded text block #{i + 1}, field KREDI_KARTI', scenarios)
            rec_id += 1
            iban = self._record_and_get(rec_id, 'iban',        'iban',        self.dp.iban(),
                f'DWG binary file, embedded text block #{i + 1}, field IBAN', scenarios)
            rec_id += 1

            disp_tc = tc
            if 'A09' in scenario_ids and random.random() < 0.3:
                label = 'EMAIL_ADDR'
            else:
                label = 'TC_KIMLIK'

            block = (
                f"RECORD_{i + 1}\x00"
                f"{label}:{disp_tc}\x00"
                f"KREDI_KARTI:{card}\x00"
                f"IBAN:{iban}\x00"
                f"OWNER:{self.dp.full_name()}\x00"
            )
            text_blocks.append(block.encode('utf-8', errors='replace'))

        # Fake DWG binary header: AC1032 = AutoCAD 2018 format
        header = b'AC1032' + b'\x00' * 6 + b'\x1f\x00\x00\x00'

        # Binary section separator
        sep = b'\xfe\xfe\xfe\xfe'

        buf = bytearray(header)
        for block in text_blocks:
            buf += sep
            buf += block
            buf += b'\x00' * random.randint(8, 32)

        output_path.write_bytes(bytes(buf))

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('dwg', count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'dwg', output_path.stat().st_size,
                               count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  dispatch                                                            #
    # ------------------------------------------------------------------ #

    def generate(self, output_path: Path, file_type: str = 'dxf', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {'dxf': self.generate_dxf, 'dwg': self.generate_dwg}
        if file_type not in dispatch:
            raise ValueError(f"CadGenerator does not handle: {file_type}")
        dispatch[file_type](output_path, **kwargs)
