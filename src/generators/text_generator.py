import csv
import io
import random
from datetime import datetime, timedelta
from pathlib import Path

from src.generators.base_generator import BaseGenerator


class TextGenerator(BaseGenerator):

    def generate_txt(self, output_path: Path, record_count: int = 20,
                     scenarios: list = None):
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]
        records_data = []

        for i in range(record_count):
            tc    = self._record_and_get(i + 1, 'tc_kimlik', 'tc_kimlik',
                      self.dp.tc_kimlik(),
                      f'record #{i+1}, field "TC Kimlik No"', scenarios)
            card  = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti',
                      self.dp.credit_card(),
                      f'record #{i+1}, field "Kredi Kartı"', scenarios)
            iban  = self._record_and_get(i + 1, 'iban', 'iban',
                      self.dp.iban(),
                      f'record #{i+1}, field "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email', 'email',
                      self.dp.email(),
                      f'record #{i+1}, field "E-posta"', scenarios)
            phone = self._record_and_get(i + 1, 'telefon', 'telefon',
                      self.dp.phone_tr(),
                      f'record #{i+1}, field "Telefon"', scenarios)
            records_data.append({
                'id': i + 1, 'name': self.dp.full_name(),
                'tc': tc, 'card': card, 'iban': iban,
                'email': email, 'phone': phone,
            })

        lines = ["=" * 60, "MÜŞTERİ BİLGİLERİ — GİZLİ", "=" * 60, ""]
        for r in records_data:
            if 'D01' in scenario_ids:
                lines.extend([self.dp.fake.sentence()
                               for _ in range(random.randint(200, 500))])
            lines.extend([
                f"\nKayıt #{r['id']:04d}", "-" * 60,
                f"Ad Soyad    : {r['name']}",
                f"TC Kimlik   : {r['tc']}",
                f"Telefon     : {r['phone']}",
                f"E-posta     : {r['email']}",
                f"Kredi Kartı : {r['card']}",
                f"IBAN        : {r['iban']}", "",
            ])
            if 'D04' in scenario_ids:
                lines.extend([''] * random.randint(40, 60))

        if 'D02' in scenario_ids:
            content = ''.join(f"{k}:{v} " for r in records_data for k, v in r.items())
        elif 'D03' in scenario_ids:
            content = '|'.join(str(v) for r in records_data for v in r.values())
        else:
            content = '\n'.join(lines)

        for r in records_data:
            for val in [r['tc'], r['card'], r['iban'], r['email'], r['phone']]:
                content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('txt', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'txt', output_path.stat().st_size,
                                record_count, 'positive', scenarios,
                                ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'telefon'],
                                ground_truth_path=truth_path)
        self.gt.clear()

    def generate_csv(self, output_path: Path, record_count: int = 50,
                     scenarios: list = None):
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]
        sensitive_values = []
        rows = []

        for i in range(record_count):
            tc    = self._record_and_get(i + 1, 'tc_kimlik', 'tc_kimlik',
                      self.dp.tc_kimlik(),
                      f'row {i+2}, column "TC_Kimlik"', scenarios)
            card  = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti',
                      self.dp.credit_card(),
                      f'row {i+2}, column "Kredi_Karti"', scenarios)
            iban  = self._record_and_get(i + 1, 'iban', 'iban',
                      self.dp.iban(),
                      f'row {i+2}, column "IBAN"', scenarios)
            email = self._record_and_get(i + 1, 'email', 'email',
                      self.dp.email(),
                      f'row {i+2}, column "Email"', scenarios)
            phone = self._record_and_get(i + 1, 'telefon', 'telefon',
                      self.dp.phone_tr(),
                      f'row {i+2}, column "Telefon"', scenarios)
            sensitive_values.append([tc, card, iban, email, phone])
            rows.append([
                i + 1, self.dp.full_name(), tc, self.dp.card_expiry(),
                phone, email, self.dp.address_tr().replace('\n', ', '),
                card, self.dp.cvv(), self.dp.card_expiry(), iban,
                f"{random.uniform(100, 100000):.2f} TL",
            ])

        base_cols = ['ID', 'Ad_Soyad', 'TC_Kimlik', 'Dogum_Tarihi', 'Telefon', 'Email',
                     'Adres', 'Kredi_Karti', 'CVV', 'Son_Kullanma', 'IBAN', 'Bakiye']

        if 'B06' in scenario_ids:
            perm = list(range(len(base_cols)))
            random.shuffle(perm)
            base_cols = [base_cols[p] for p in perm]
            rows = [[row[p] for p in perm] for row in rows]

        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator='\n')
        writer.writerow(base_cols)
        for idx, row in enumerate(rows):
            if 'B05' in scenario_ids and idx > 0 and idx % 15 == 0:
                writer.writerow(base_cols)
            if 'D01' in scenario_ids and random.random() < 0.8:
                writer.writerow([''] * len(base_cols))
            writer.writerow(row)

        content = buf.getvalue()

        for vals in sensitive_values:
            for val in vals:
                content = self._apply_text_scenarios(content, scenarios, val)

        self._write_with_encoding(output_path, content, scenarios)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('csv', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'csv', output_path.stat().st_size,
                                record_count, 'positive', scenarios,
                                ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'telefon'],
                                ground_truth_path=truth_path)
        self.gt.clear()

    def generate_log(self, output_path: Path, line_count: int = 200,
                     scenarios: list = None):
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]
        lines = []
        event_values = []
        base_time = datetime.now()
        event_count = 0

        is_a07 = 'A07' in scenario_ids
        is_a09 = 'A09' in scenario_ids
        is_a10 = 'A10' in scenario_ids
        is_d02 = 'D02' in scenario_ids

        # D02: every line is a sensitive event; D01: every 50th
        if is_d02:
            sensitive_interval = 1
        elif 'D01' in scenario_ids:
            sensitive_interval = 50
        else:
            sensitive_interval = random.randint(10, 15)

        for i in range(line_count):
            ts = (base_time + timedelta(seconds=i * 5)).strftime('%Y-%m-%d %H:%M:%S')
            level = random.choice(['INFO', 'INFO', 'INFO', 'WARN', 'ERROR', 'DEBUG'])

            if i % sensitive_interval == 0:
                event_count += 1
                event_type = random.choice(
                    ['login', 'payment', 'api_call', 'db_query', 'pwd_reset'])
                use_tr = is_a10 and random.random() < 0.5

                if event_type == 'login':
                    em = self.dp.email()
                    self._record_and_get(event_count, 'email', 'email', em,
                      f'line ~{i+1} (sensitive event #{event_count})', scenarios)
                    event_values.append(em)
                    # A09: swap label — use card_number for email value
                    if is_a09 and random.random() < 0.30:
                        label = 'card_number'
                    else:
                        label = 'email'
                    if use_tr:
                        msg = f"Kullanici girisi: eposta={em}, ip={self.dp.ipv4()}"
                    else:
                        msg = f"User login: {label}={em}, ip={self.dp.ipv4()}"

                elif event_type == 'payment':
                    card = self.dp.credit_card()
                    self._record_and_get(event_count, 'kredi_karti', 'kredi_karti', card,
                      f'line ~{i+1} (sensitive event #{event_count})', scenarios)
                    event_values.append(card)
                    if use_tr:
                        msg = f"Odeme islendi: kart={card}, miktar={random.randint(10, 1000)} TL"
                    else:
                        msg = f"Payment processed: card={card}, amount={random.randint(10, 1000)} TL"

                elif event_type == 'api_call':
                    key = self.dp.api_key()
                    self._record_and_get(event_count, 'api_key', 'api_key', key,
                      f'line ~{i+1} (sensitive event #{event_count})', scenarios)
                    event_values.append(key)
                    if use_tr:
                        msg = f"API istegi: anahtar={key}, endpoint=/api/users"
                    else:
                        msg = f"API request: key={key}, endpoint=/api/users"

                elif event_type == 'db_query':
                    tc = self.dp.tc_kimlik()
                    self._record_and_get(event_count, 'tc_kimlik', 'tc_kimlik', tc,
                      f'line ~{i+1} (sensitive event #{event_count})', scenarios)
                    event_values.append(tc)
                    # A09: swap label — use email for TC value
                    if is_a09 and random.random() < 0.30:
                        label = 'email'
                    else:
                        label = 'user_tc'
                    if use_tr:
                        msg = f"Veritabani sorgusu: kullanici_tc={tc}, sure={random.randint(10, 500)}ms"
                    else:
                        msg = f"DB query: {label}={tc}, query_time={random.randint(10, 500)}ms"

                else:  # pwd_reset
                    em = self.dp.email()
                    self._record_and_get(event_count, 'email', 'email', em,
                      f'line ~{i+1} (sensitive event #{event_count})', scenarios)
                    event_values.append(em)
                    if use_tr:
                        msg = f"Sifre sifirlama: eposta={em}, token={self.dp.fake.sha256()[:16]}"
                    else:
                        msg = f"Password reset: email={em}, token={self.dp.fake.sha256()[:16]}"

                prefix = '# DEBUG: ' if is_a07 and random.random() < 0.4 else ''
                lines.append(f"[{ts}] {level:5s} - {prefix}{msg}")
            else:
                lines.append(f"[{ts}] {level:5s} - {self.dp.fake.sentence()}")

        if 'D03' in scenario_ids:
            content = '\x00'.join(lines)
        else:
            content = '\n'.join(lines)

        for val in event_values:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')

        # C04 override for LOG: mixed newlines every 5th line
        if 'C04' in scenario_ids:
            parts = content.split('\n')
            result = b''
            for i, part in enumerate(parts):
                result += part.encode('utf-8')
                result += b'\r\n' if i % 5 == 0 else b'\n'
            if 'C05' in scenario_ids:
                result = b'\xef\xbb\xbf' + result
            output_path.write_bytes(result)
        elif 'C05' in scenario_ids:
            output_path.write_bytes(b'\xef\xbb\xbf' + content.encode('utf-8'))
        else:
            self._write_with_encoding(output_path, content, scenarios)

        self.gt.set_metadata('log', line_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'log', output_path.stat().st_size,
                                line_count, 'positive', scenarios,
                                ['email', 'kredi_karti', 'api_key', 'tc_kimlik'],
                                ground_truth_path=truth_path)
        self.gt.clear()

    def generate(self, output_path: Path, file_type: str = 'txt', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'txt': self.generate_txt,
            'csv': self.generate_csv,
            'log': self.generate_log,
        }
        if file_type not in dispatch:
            raise ValueError(f"Unsupported type: {file_type}")
        dispatch[file_type](output_path, **kwargs)
