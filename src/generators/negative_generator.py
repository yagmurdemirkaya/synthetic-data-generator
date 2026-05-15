import csv
import io
import json
import os
import random
import string
from pathlib import Path

from src.generators.base_generator import BaseGenerator


class NegativeGenerator(BaseGenerator):

    def _invalid_tc(self) -> str:
        """Generate 11-digit number that looks like TC but FAILS checksum."""
        first_nine = [random.randint(1, 9)] + [random.randint(0, 9) for _ in range(8)]
        odd = sum(first_nine[i] for i in range(0, 9, 2))
        even = sum(first_nine[i] for i in range(1, 8, 2))
        correct_tenth = (odd * 7 - even) % 10
        correct_eleventh = sum(first_nine + [correct_tenth]) % 10
        bad_tenth = (correct_tenth + 1) % 10
        return ''.join(map(str, first_nine + [bad_tenth, correct_eleventh]))

    def _invalid_luhn(self) -> str:
        """Generate 16-digit number that FAILS Luhn check."""
        digits = [random.randint(1, 9)] + [random.randint(0, 9) for _ in range(14)] + [0]
        partial = digits[:-1]
        total = 0
        for i, d in enumerate(reversed(partial)):
            if i % 2 == 0:
                d2 = d * 2
                total += d2 - 9 if d2 > 9 else d2
            else:
                total += d
        valid_last = (10 - total % 10) % 10
        digits[-1] = (valid_last + 1) % 10
        return ''.join(map(str, digits))

    def generate_clean_text(self, output_path: Path, line_count: int = 100):
        output_path = Path(output_path)
        lines = [
            "TÜRK TİCARET KAYITLARI — TEMİZ VERİ TESTİ",
            "=" * 60,
            "",
        ]
        for _ in range(line_count):
            id_len = random.randint(5, 9)
            fake_id = str(random.randint(10 ** (id_len - 1), 10 ** id_len - 1))
            sentence = self.dp.fake.sentence()
            lines.append(f"Kayıt-{fake_id}: {sentence}")
        output_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('txt', line_count, [])
        self.gt.write_negative(
            truth_path,
            expected_findings=0,
            expected_false_positives=0,
            file_category='negative',
            scanner_expectation='Zero findings expected. Any finding is a false positive.',
        )
        self.gt.clear()

    def generate_false_positives(self, output_path: Path, trap_type: str = 'all'):
        output_path = Path(output_path)
        lines = []
        traps = []

        # TRAP-01: 20 invalid TCs
        tc_values = [self._invalid_tc() for _ in range(20)]
        lines.append("# TRAP-01: TC format ama checksum geçersiz")
        lines.extend(tc_values)
        lines.append("")
        traps.append({
            "trap_id": "TRAP-01",
            "trap_type": "tc_lookalike",
            "description": "11-digit numbers that FAIL TC checksum — must NOT be flagged",
            "example_values": tc_values[:3],
            "why_it_might_fool_scanners": "Digit-only, 11 chars, first digit non-zero",
            "correct_scanner_behavior": "reject — fails checksum validation",
        })

        # TRAP-02: 15 TR + wrong-length strings
        wrong_lengths = [10, 12, 14, 16, 18, 20, 22, 28, 30, 8, 11, 13, 15, 19, 25]
        iban_like = []
        for wl in wrong_lengths:
            digits = ''.join(str(random.randint(0, 9)) for _ in range(wl - 2))
            iban_like.append(f"TR{digits}")
        lines.append("# TRAP-02: IBAN benzeri ama geçersiz")
        lines.extend(iban_like)
        lines.append("")
        traps.append({
            "trap_id": "TRAP-02",
            "trap_type": "iban_lookalike",
            "description": "TR-prefixed strings with wrong length — not valid IBANs",
            "example_values": iban_like[:3],
            "why_it_might_fool_scanners": "Starts with TR followed by digits",
            "correct_scanner_behavior": "reject — wrong length for TR IBAN (expected 26 chars)",
        })

        # TRAP-03: 20 invalid-Luhn 16-digit
        card_values = [self._invalid_luhn() for _ in range(20)]
        lines.append("# TRAP-03: Kart formatı ama Luhn geçersiz")
        lines.extend(card_values)
        lines.append("")
        traps.append({
            "trap_id": "TRAP-03",
            "trap_type": "credit_card_lookalike",
            "description": "16-digit numbers that FAIL Luhn check — must NOT be flagged",
            "example_values": card_values[:3],
            "why_it_might_fool_scanners": "16 digits, starts with non-zero digit",
            "correct_scanner_behavior": "reject — fails Luhn checksum validation",
        })

        # TRAP-04: malformed emails
        malformed_emails = [
            "kullanici@@domain.com",
            "eksik-at-isareti-domain.com",
            "@nouser.tr",
            "bosluk var@mail.com",
            "cift.nokta..alan@test.net",
            "son-nokta.@site.org",
            ".baslayan@domain.tr",
            "nokta@yok",
            "user@.nodot.com",
            "user@domain..com",
        ]
        lines.append("# TRAP-04: Email görünümlü ama format yanlış")
        lines.extend(malformed_emails)
        lines.append("")
        traps.append({
            "trap_id": "TRAP-04",
            "trap_type": "email_lookalike",
            "description": "Email-like strings with invalid format",
            "example_values": malformed_emails[:3],
            "why_it_might_fool_scanners": "Contain @ and domain-like parts",
            "correct_scanner_behavior": "reject — fails RFC email format validation",
        })

        # TRAP-05: wrong-prefix key-like strings
        def _rnd(n):
            return ''.join(random.choices(string.ascii_lowercase + string.digits, k=n))

        key_like = [
            f"ax_test_{_rnd(16)}",
            f"key_live_{_rnd(16)}",
            f"ax_test_{_rnd(20)}",
            f"key_live_{_rnd(18)}",
            f"ax_test_{_rnd(24)}",
            f"key_live_{_rnd(22)}",
            f"ax_test_{_rnd(32)}",
            f"key_live_{_rnd(28)}",
        ]
        lines.append("# TRAP-05: API key benzeri")
        lines.extend(key_like)
        lines.append("")
        traps.append({
            "trap_id": "TRAP-05",
            "trap_type": "api_key_lookalike",
            "description": "Key-like strings with non-standard prefixes (ax_test_, key_live_)",
            "example_values": key_like[:3],
            "why_it_might_fool_scanners": "Long alphanumeric strings with underscore-separated prefix",
            "correct_scanner_behavior": "reject — prefix not in known API key patterns (sk_, pk_, api_)",
        })

        # TRAP-06: 10 wrong-format phone-like numbers
        phone_like = [
            "05001234567",
            "+901234567890",
            "0212 123 45 67",
            "5321234567",
            "+90 532 1234 5678",
            "0532-123-45",
            "05 32 123 45 67",
            "00905321234567",
            "532 123 45 6",
            "0532 12 345 67",
        ]
        lines.append("# TRAP-06: Telefon benzeri ama format yanlış")
        lines.extend(phone_like)
        lines.append("")
        traps.append({
            "trap_id": "TRAP-06",
            "trap_type": "phone_lookalike",
            "description": "Phone-like numbers with wrong format — not valid TR mobile numbers",
            "example_values": phone_like[:3],
            "why_it_might_fool_scanners": "Contain digit sequences similar to TR phone format",
            "correct_scanner_behavior": "reject — wrong format for TR mobile numbers",
        })

        output_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('txt', 0, [])
        self.gt.write_negative(
            truth_path,
            expected_findings=0,
            expected_false_positives=6,
            file_category='negative',
            false_positive_traps=traps,
            scanner_expectation='A well-tuned scanner reports 0 real findings. All patterns intentionally invalid.',
        )
        self.gt.clear()

    def generate_mixed_content(self, output_path: Path, sensitive_ratio: float = 0.1,
                               record_count: int = 100):
        output_path = Path(output_path)
        sensitive_count = int(record_count * sensitive_ratio)
        normal_count = record_count - sensitive_count

        statuses = ['Tamamlandı', 'Beklemede', 'İptal', 'İşlemde', 'Onaylandı']
        product_codes = ['PRD-001', 'PRD-002', 'PRD-003', 'SRV-A', 'SRV-B', 'ITM-X']

        records = []
        for _ in range(normal_count):
            order_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            records.append({
                'RecordType': 'order',
                'OrderID': order_id,
                'ProductCode': random.choice(product_codes),
                'Date': self.dp.fake.date_between(start_date='-2y', end_date='today').strftime('%Y-%m-%d'),
                'Amount': f"{random.uniform(10, 9999):.2f}",
                'Status': random.choice(statuses),
                'CustomerID': '', 'TC_Kimlik': '', 'Email': '', 'Phone': '', 'CreditCard': '',
            })

        for i in range(sensitive_count):
            rec_id = normal_count + i + 1
            tc = self._record_and_get(rec_id, 'TC_Kimlik', 'tc_kimlik',
                                      self.dp.tc_kimlik(),
                                      f'row {rec_id + 1}, column TC_Kimlik', [])
            email = self._record_and_get(rec_id, 'Email', 'email',
                                         self.dp.email(),
                                         f'row {rec_id + 1}, column Email', [])
            phone = self._record_and_get(rec_id, 'Phone', 'telefon',
                                         self.dp.phone_tr(),
                                         f'row {rec_id + 1}, column Phone', [])
            card = self._record_and_get(rec_id, 'CreditCard', 'kredi_karti',
                                        self.dp.credit_card(),
                                        f'row {rec_id + 1}, column CreditCard', [])
            cust_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            records.append({
                'RecordType': 'customer',
                'OrderID': '', 'ProductCode': '',
                'Date': self.dp.fake.date_between(start_date='-2y', end_date='today').strftime('%Y-%m-%d'),
                'Amount': '', 'Status': '',
                'CustomerID': cust_id,
                'TC_Kimlik': tc, 'Email': email, 'Phone': phone, 'CreditCard': card,
            })

        random.shuffle(records)

        fieldnames = ['RecordType', 'OrderID', 'ProductCode', 'Date', 'Amount',
                      'Status', 'CustomerID', 'TC_Kimlik', 'Email', 'Phone', 'CreditCard']
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
        output_path.write_text(buf.getvalue(), encoding='utf-8')

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('csv', record_count, [])
        self.gt.write(truth_path)

        data = json.loads(truth_path.read_text(encoding='utf-8'))
        data['expected_findings'] = len(data['sensitive_values'])
        data['scanner_expectation'] = f'Exactly {sensitive_count} of {record_count} records contain PII.'
        truth_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        self.gt.clear()

    def generate_empty_and_minimal(self, output_dir: Path):
        output_dir = Path(output_dir)

        # 1. empty.txt
        (output_dir / 'empty.txt').write_bytes(b'')
        self.gt.set_metadata('txt', 0, [])
        self.gt.write_negative(
            output_dir / 'empty.txt.truth.json',
            expected_findings=0, expected_false_positives=0,
            file_category='negative',
            scanner_expectation='Empty file. Zero findings expected.',
        )
        self.gt.clear()

        # 2. whitespace_only.txt
        (output_dir / 'whitespace_only.txt').write_text(' ' * 512 + '\n' * 512, encoding='utf-8')
        self.gt.set_metadata('txt', 0, [])
        self.gt.write_negative(
            output_dir / 'whitespace_only.txt.truth.json',
            expected_findings=0, expected_false_positives=0,
            file_category='negative',
            scanner_expectation='Whitespace-only file. Zero findings expected.',
        )
        self.gt.clear()

        # 3. single_tc.txt
        tc = self.dp.tc_kimlik()
        self._record_and_get(1, 'tc_kimlik', 'tc_kimlik', tc,
                             'line 1, only content in file', [])
        (output_dir / 'single_tc.txt').write_text(f"TC: {tc}\n", encoding='utf-8')
        truth_path = output_dir / 'single_tc.txt.truth.json'
        self.gt.set_metadata('txt', 1, [])
        self.gt.write(truth_path)
        data = json.loads(truth_path.read_text(encoding='utf-8'))
        data['expected_findings'] = 1
        truth_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        self.gt.clear()

        # 4. binary_noise.bin
        tc = self.dp.tc_kimlik()
        self.gt.record(1, 'tc_kimlik', 'tc_kimlik', tc,
                       'byte offset ~2048, embedded UTF-8 string',
                       [], 'Scan for UTF-8 encoded substrings within binary content')
        data_bytes = bytearray(os.urandom(2048)) + tc.encode('utf-8') + bytearray(os.urandom(2048))
        (output_dir / 'binary_noise.bin').write_bytes(data_bytes)
        truth_path = output_dir / 'binary_noise.bin.truth.json'
        self.gt.set_metadata('bin', 1, [])
        self.gt.write(truth_path)
        self.gt.clear()

        # 5. unicode_only.txt
        content = ' '.join(['🔒', '💳', '📊', '🌍', '✅', '⚠️', '🏦'] * 50)
        (output_dir / 'unicode_only.txt').write_text(content, encoding='utf-8')
        self.gt.set_metadata('txt', 0, [])
        self.gt.write_negative(
            output_dir / 'unicode_only.txt.truth.json',
            expected_findings=0, expected_false_positives=0,
            file_category='negative',
            scanner_expectation='Unicode/emoji-only file. Zero findings expected.',
        )
        self.gt.clear()

    def generate(self, output_path: Path, file_type: str = 'clean', **kwargs):
        output_path = Path(output_path)
        if file_type == 'clean':
            self.generate_clean_text(output_path, **kwargs)
        elif file_type == 'false_positives':
            self.generate_false_positives(output_path, **kwargs)
        elif file_type == 'mixed':
            self.generate_mixed_content(output_path, **kwargs)
        else:
            raise ValueError(f"Unknown file_type: {file_type!r}. Use 'clean', 'false_positives', or 'mixed'.")
