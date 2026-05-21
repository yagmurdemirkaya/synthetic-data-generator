import csv
import io
import json
import random
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

from src.generators.base_generator import BaseGenerator


def _csv_bytes(records: list, headers: list) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(headers)
    for r in records:
        w.writerow(r)
    return buf.getvalue().encode('utf-8')


def _env_bytes(pairs: list) -> bytes:
    return '\n'.join(f"{k}={v}" for k, v in pairs).encode('utf-8')


def _json_bytes(obj) -> bytes:
    return json.dumps(obj, indent=2, ensure_ascii=False).encode('utf-8')


def _txt_bytes(lines: list) -> bytes:
    return '\n'.join(lines).encode('utf-8')


def _log_bytes(lines: list) -> bytes:
    return '\n'.join(lines).encode('utf-8')


class ArchiveGenerator(BaseGenerator):

    def _build_members(self, scenarios: list) -> dict[str, bytes]:
        """Generate in-memory member file contents and record all PII."""
        scenario_ids = [s['id'] for s in scenarios]
        members: dict[str, bytes] = {}
        rec_id = 1

        # --- musteri_listesi.csv ---
        csv_headers = ['ID', 'Ad_Soyad', 'TC_Kimlik', 'Kredi_Karti', 'IBAN', 'Email', 'Telefon']
        csv_rows = []
        n = 5 if 'D01' in scenario_ids else 20
        for i in range(n):
            tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'archive member "musteri_listesi.csv", row {i + 2}, column TC_Kimlik', scenarios)
            card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'archive member "musteri_listesi.csv", row {i + 2}, column Kredi_Karti', scenarios)
            iban = self._record_and_get(rec_id, 'iban',        'iban',        self.dp.iban(),
                f'archive member "musteri_listesi.csv", row {i + 2}, column IBAN', scenarios)
            email = self._record_and_get(rec_id, 'email',      'email',       self.dp.email(),
                f'archive member "musteri_listesi.csv", row {i + 2}, column Email', scenarios)
            rec_id += 1
            csv_rows.append([i + 1, self.dp.full_name(), tc, card, iban, email, self.dp.phone_tr()])
            if 'D01' in scenario_ids:
                for _ in range(random.randint(50, 100)):
                    csv_rows.append([''] * len(csv_headers))
        members['musteri_listesi.csv'] = _csv_bytes(csv_rows, csv_headers)

        # --- credentials.env ---
        api_key = self._record_and_get(rec_id, 'api_key',       'api_key',  self.dp.api_key(prefix='sk'),
            'archive member "credentials.env", key API_KEY', scenarios)
        rec_id += 1
        db_pwd  = self._record_and_get(rec_id, 'db_password',   'password', self.dp.password(),
            'archive member "credentials.env", key DB_PASSWORD', scenarios)
        rec_id += 1
        jwt_sec = self._record_and_get(rec_id, 'jwt_secret',    'api_key',  self.dp.api_key(prefix='jwt', length=36),
            'archive member "credentials.env", key JWT_SECRET', scenarios)
        rec_id += 1
        members['credentials.env'] = _env_bytes([
            ('API_KEY', api_key), ('DB_PASSWORD', db_pwd),
            ('JWT_SECRET', jwt_sec), ('DEBUG', 'false'),
        ])

        # --- api_response.json ---
        api_tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
            'archive member "api_response.json", field customers[0].tc_kimlik', scenarios)
        rec_id += 1
        api_card = self._record_and_get(rec_id, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
            'archive member "api_response.json", field customers[0].kredi_karti', scenarios)
        rec_id += 1
        api_key2 = self._record_and_get(rec_id, 'api_key',     'api_key',     self.dp.api_key(prefix='resp'),
            'archive member "api_response.json", field meta.api_key', scenarios)
        rec_id += 1
        members['api_response.json'] = _json_bytes({
            'status': 'ok',
            'meta': {'api_key': api_key2, 'version': '2.1'},
            'customers': [{'id': 1, 'tc_kimlik': api_tc, 'kredi_karti': api_card,
                           'email': self.dp.email()}],
        })

        # --- report.txt ---
        txt_tc   = self._record_and_get(rec_id, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
            'archive member "report.txt", field "TC Kimlik No"', scenarios)
        rec_id += 1
        txt_iban = self._record_and_get(rec_id, 'iban',        'iban',        self.dp.iban(),
            'archive member "report.txt", field "IBAN"', scenarios)
        rec_id += 1
        members['report.txt'] = _txt_bytes([
            'RAPOR — GİZLİ', '=' * 40,
            f'TC Kimlik No : {txt_tc}',
            f'IBAN         : {txt_iban}',
            f'Ad Soyad     : {self.dp.full_name()}',
        ])

        # --- config/database.ini ---
        ini_pwd = self._record_and_get(rec_id, 'db_password', 'password', self.dp.password(),
            'archive member "config/database.ini", key password', scenarios)
        rec_id += 1
        members['config/database.ini'] = _txt_bytes([
            '[database]',
            f'host = {self.dp.ipv4()}',
            'port = 5432',
            f'password = {ini_pwd}',
        ])

        # --- logs/app.log ---
        log_email = self._record_and_get(rec_id, 'email', 'email', self.dp.email(),
            'archive member "logs/app.log", login event line', scenarios)
        rec_id += 1
        members['logs/app.log'] = _log_bytes([
            '[2024-01-15 10:00:01] INFO  - Server started',
            f'[2024-01-15 10:05:23] INFO  - User login: email={log_email}',
            '[2024-01-15 10:05:24] INFO  - Session created',
        ])

        # D01: add filler files
        if 'D01' in scenario_ids:
            members['readme.txt']    = b'This archive is for internal testing purposes only.'
            members['changelog.txt'] = b'v1.0 - initial release'

        return members

    # ------------------------------------------------------------------ #
    #  ZIP                                                                 #
    # ------------------------------------------------------------------ #

    def generate_zip(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        members = self._build_members(scenarios)

        with zipfile.ZipFile(str(output_path), 'w', zipfile.ZIP_DEFLATED) as zf:
            for name, data in members.items():
                zf.writestr(name, data)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('zip', len(members), [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'zip', output_path.stat().st_size,
                               len(members), 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'api_key', 'password'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  TAR                                                                 #
    # ------------------------------------------------------------------ #

    def generate_tar(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        members = self._build_members(scenarios)

        mode = 'w:gz' if str(output_path).endswith('.tar.gz') else 'w'
        with tarfile.open(str(output_path), mode) as tf:
            for name, data in members.items():
                buf = io.BytesIO(data)
                info = tarfile.TarInfo(name=name)
                info.size = len(data)
                buf.seek(0)
                tf.addfile(info, buf)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('tar', len(members), [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'tar', output_path.stat().st_size,
                               len(members), 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'api_key', 'password'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  RAR (falls back to ZIP-compatible if rar not available)            #
    # ------------------------------------------------------------------ #

    def generate_rar(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        members = self._build_members(scenarios)

        rar_available = False
        try:
            result = subprocess.run(['rar'], capture_output=True, timeout=5)
            rar_available = (result.returncode in (0, 1))
        except (FileNotFoundError, subprocess.TimeoutExpired):
            rar_available = False

        if rar_available:
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                for name, data in members.items():
                    p = tmp / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(data)
                subprocess.run(['rar', 'a', str(output_path), str(tmp) + '/'],
                               capture_output=True, check=False)
        else:
            # ZIP-compatible fallback with .rar extension
            with zipfile.ZipFile(str(output_path), 'w', zipfile.ZIP_DEFLATED) as zf:
                zf.comment = b'RAR-compatible ZIP structure (rar tool not available)'
                for name, data in members.items():
                    zf.writestr(name, data)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('rar', len(members), [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'rar', output_path.stat().st_size,
                               len(members), 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'api_key', 'password'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  dispatch                                                            #
    # ------------------------------------------------------------------ #

    def generate(self, output_path: Path, file_type: str = 'zip', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'zip': self.generate_zip,
            'tar': self.generate_tar,
            'rar': self.generate_rar,
        }
        if file_type not in dispatch:
            raise ValueError(f"ArchiveGenerator does not handle: {file_type}")
        dispatch[file_type](output_path, **kwargs)
