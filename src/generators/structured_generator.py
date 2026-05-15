import base64
import configparser
import csv
import io
import json
import random
from datetime import datetime
from pathlib import Path

import yaml
from lxml import etree

from src.generators.base_generator import BaseGenerator


class StructuredGenerator(BaseGenerator):

    def __init__(self, primitives, scenario_engine, manifest_writer, ground_truth_recorder):
        super().__init__(primitives, scenario_engine, manifest_writer, ground_truth_recorder)

    # ─── JSON ─────────────────────────────────────────────────────────────────

    def generate_json(self, output_path: Path, record_count: int = 20,
                      scenarios: list = None):
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]
        is_b01 = 'B01' in scenario_ids
        is_b02 = 'B02' in scenario_ids

        # Step 1: Record ALL sensitive values first (Record-Before-Transform)
        api_key_val = self.dp.api_key('sk')
        self._record_and_get('config', 'api_key', 'api_key', api_key_val,
                             'api_credentials.api_key', scenarios)
        db_pass = self.dp.password()
        self._record_and_get('config', 'password', 'password', db_pass,
                             'database.password', scenarios)

        customers_data = []
        for i in range(record_count):
            if is_b01:
                loc_prefix = ('level1.level2.level3.level4'
                              '.level5.level6.level7.level8.data.personal_info')
            else:
                loc_prefix = f'customers[{i}].personal_info'

            tc_field = ('ref_x1 (obfuscated: originally tc_kimlik)'
                        if is_b02 else 'tc_no')
            card_key = 'tmp_fin' if is_b02 else 'credit_card'
            iban_key = 'acc_id_b' if is_b02 else 'iban'

            tc    = self._record_and_get(i, 'tc_kimlik',  'tc_kimlik',
                      self.dp.tc_kimlik(),
                      f'{loc_prefix}.{tc_field}', scenarios)
            card  = self._record_and_get(i, 'kredi_karti', 'kredi_karti',
                      self.dp.credit_card(),
                      f'customers[{i}].financial_info.{card_key}.number', scenarios)
            iban  = self._record_and_get(i, 'iban',        'iban',
                      self.dp.iban(),
                      f'customers[{i}].financial_info.{iban_key}', scenarios)
            email = self._record_and_get(i, 'email',       'email',
                      self.dp.email(),
                      f'customers[{i}].personal_info.email', scenarios)
            phone = self._record_and_get(i, 'telefon',     'telefon',
                      self.dp.phone_tr(),
                      f'customers[{i}].personal_info.phone', scenarios)

            if 'C02' in scenario_ids:
                self.gt.record(
                    i, 'encoded_profile', 'tc_kimlik', tc,
                    f'customers[{i}].encoded_profile (base64-encoded JSON, field: tc)',
                    ['C02'],
                    'Base64-decode encoded_profile then parse JSON, extract "tc" field',
                )

            if 'C03' in scenario_ids:
                self.gt.record(
                    i, 'tc_hex', 'tc_kimlik', tc,
                    f'customers[{i}].tc_hex (hex-encoded tc_kimlik)',
                    ['C03'],
                    "Hex-decode: bytes.fromhex(value).decode('utf-8')",
                )

            customers_data.append({
                'tc': tc, 'card': card, 'iban': iban,
                'email': email, 'phone': phone,
                'name': self.dp.full_name(),
            })

        # B04: embed first 5 customers as base64-encoded CSV in metadata
        raw_export = None
        if 'B04' in scenario_ids:
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(['tc', 'card', 'iban'])
            for j, c in enumerate(customers_data[:5]):
                w.writerow([c['tc'], c['card'], c['iban']])
                self.gt.record(
                    j, 'tc_kimlik_embedded', 'tc_kimlik', c['tc'],
                    f'metadata.raw_export (base64-encoded CSV, row {j+1}, column tc_kimlik)',
                    ['B04'],
                    'Base64-decode the raw_export field, parse as CSV, read column "tc"',
                )
            raw_export = base64.b64encode(buf.getvalue().encode()).decode()

        # Step 2: Build JSON structure
        def _build_customer(idx, c):
            personal_key = 'ref_x1' if is_b02 else 'tc_no'
            c_card_key   = 'tmp_fin' if is_b02 else 'credit_card'
            c_iban_key   = 'acc_id_b' if is_b02 else 'iban'

            personal_info = {
                personal_key: c['tc'],
                'email':      c['email'],
                'phone':      c['phone'],
                'name':       c['name'],
            }
            financial_info = {
                c_card_key: {'number': c['card']},
                c_iban_key: c['iban'],
            }

            if is_b01:
                inner = {'data': {'personal_info': personal_info,
                                  'financial_info': financial_info}}
                for level in range(8, 0, -1):
                    inner = {f'level{level}': inner}
                customer = {'id': idx + 1, **inner}
            else:
                customer = {
                    'id':             idx + 1,
                    'personal_info':  personal_info,
                    'financial_info': financial_info,
                }

            if 'C02' in scenario_ids:
                customer['encoded_profile'] = base64.b64encode(
                    json.dumps({'tc': c['tc'], 'card': c['card']}).encode()
                ).decode()
            if 'C03' in scenario_ids:
                customer['tc_hex'] = c['tc'].encode('utf-8').hex()
            return customer

        data = {
            'metadata': {
                'generated_at':   datetime.now().isoformat(),
                'total_records':  record_count,
                'classification': 'HIGHLY_SENSITIVE',
            },
            'api_credentials': {
                'api_key':  api_key_val,
                'provider': 'openai',
            },
            'database': {
                'host':     self.dp.ipv4(),
                'port':     5432,
                'password': db_pass,
                'name':     'production_db',
            },
            'customers': [_build_customer(i, c) for i, c in enumerate(customers_data)],
        }
        if raw_export is not None:
            data['metadata']['raw_export'] = raw_export

        # Step 3: Serialize, apply text scenarios, write
        json_content = json.dumps(data, indent=2, ensure_ascii=True)
        all_vals = ([api_key_val, db_pass]
                    + [v for c in customers_data
                       for v in [c['tc'], c['card'], c['iban'], c['email'], c['phone']]])
        for val in all_vals:
            json_content = self._apply_text_only(json_content, scenarios, val)
        output_path.write_text(json_content, encoding='utf-8')
        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('json', record_count, scenario_ids)
        self.gt.write(truth_path)
        self.mw.add_file_entry(
            output_path, 'json', output_path.stat().st_size,
            record_count, 'positive', scenarios,
            ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'telefon', 'api_key', 'password'],
            ground_truth_path=truth_path,
        )
        self.gt.clear()

    # ─── XML ──────────────────────────────────────────────────────────────────

    def generate_xml(self, output_path: Path, record_count: int = 20,
                     scenarios: list = None):
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]
        is_b01 = 'B01' in scenario_ids
        is_b02 = 'B02' in scenario_ids
        is_a07 = 'A07' in scenario_ids

        # Step 1: Record all sensitive values
        customers_data = []
        for i in range(record_count):
            cid = i + 1
            if is_a07:
                tc_loc = (f"XML comment before Customer[@id='{cid}']"
                          f" <!-- customer-ref: VALUE -->")
            elif is_b01:
                tc_tag = 'RefX1' if is_b02 else 'TCKimlik'
                tc_loc = (f"/CustomerDatabase/Customers/Customer[@id='{cid}']"
                          f"/L1/L2/L3/L4/L5/L6/L7/L8/PersonalData/{tc_tag}")
            elif is_b02:
                tc_loc = (f"/CustomerDatabase/Customers/Customer[@id='{cid}']/PI/RefX1")
            else:
                tc_loc = (f"/CustomerDatabase/Customers/Customer[@id='{cid}']"
                          f"/PersonalInfo/TCKimlik")

            tc    = self._record_and_get(cid, 'tc_kimlik',  'tc_kimlik',
                      self.dp.tc_kimlik(), tc_loc, scenarios)
            card  = self._record_and_get(cid, 'kredi_karti', 'kredi_karti',
                      self.dp.credit_card(),
                      f"/CustomerDatabase/Customers/Customer[@id='{cid}']/FinancialInfo/CreditCard",
                      scenarios)
            iban  = self._record_and_get(cid, 'iban',        'iban',
                      self.dp.iban(),
                      f"/CustomerDatabase/Customers/Customer[@id='{cid}']/FinancialInfo/IBAN",
                      scenarios)
            email = self._record_and_get(cid, 'email',       'email',
                      self.dp.email(),
                      f"/CustomerDatabase/Customers/Customer[@id='{cid}']/PersonalInfo/Email",
                      scenarios)
            phone = self._record_and_get(cid, 'telefon',     'telefon',
                      self.dp.phone_tr(),
                      f"/CustomerDatabase/Customers/Customer[@id='{cid}']/PersonalInfo/Phone",
                      scenarios)
            customers_data.append({
                'id': cid, 'tc': tc, 'card': card, 'iban': iban,
                'email': email, 'phone': phone,
                'name': self.dp.full_name(),
            })

        # Step 2: Build XML tree
        root = etree.Element("CustomerDatabase")
        root.set("classification", "HIGHLY_SENSITIVE")
        customers_el = etree.SubElement(root, "Customers")

        for c in customers_data:
            if is_a07:
                customers_el.append(etree.Comment(f" customer-ref: {c['tc']} "))

            customer_el = etree.SubElement(customers_el, "Customer")
            customer_el.set("id", str(c['id']))
            customer_el.set("name", c['name'])

            if is_b01:
                current = customer_el
                for level in range(1, 9):
                    current = etree.SubElement(current, f"L{level}")
                personal_tag = 'PersonalData' if is_b02 else 'PersonalInfo'
                personal_el = etree.SubElement(current, personal_tag)
            elif is_b02:
                personal_el = etree.SubElement(customer_el, "PI")
            else:
                personal_el = etree.SubElement(customer_el, "PersonalInfo")

            if not is_a07:
                tc_tag = 'RefX1' if is_b02 else 'TCKimlik'
                etree.SubElement(personal_el, tc_tag).text = c['tc']

            etree.SubElement(personal_el, "Email").text  = c['email']
            etree.SubElement(personal_el, "Phone").text  = c['phone']

            fin_el = etree.SubElement(customer_el, "FinancialInfo")
            etree.SubElement(fin_el, "CreditCard").text = c['card']
            etree.SubElement(fin_el, "IBAN").text       = c['iban']

        # Step 3: Serialize, apply text scenarios, write
        xml_content = etree.tostring(root, pretty_print=True, encoding='unicode')
        for c in customers_data:
            for val in [c['tc'], c['card'], c['iban'], c['email'], c['phone']]:
                xml_content = self._apply_text_only(xml_content, scenarios, val)
        output_path.write_text(xml_content, encoding='utf-8')
        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('xml', record_count, scenario_ids)
        self.gt.write(truth_path)
        self.mw.add_file_entry(
            output_path, 'xml', output_path.stat().st_size,
            record_count, 'positive', scenarios,
            ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'telefon'],
            ground_truth_path=truth_path,
        )
        self.gt.clear()

    # ─── YAML ─────────────────────────────────────────────────────────────────

    def generate_yaml(self, output_path: Path, record_count: int = 10,
                      scenarios: list = None):
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]
        is_b02 = 'B02' in scenario_ids

        # Step 1: Record all sensitive values
        customers_data = []
        for i in range(record_count):
            tc_key   = 'r1' if is_b02 else 'tc_no'
            card_key = 'cc' if is_b02 else 'credit_card'
            iban_key = 'ab' if is_b02 else 'iban'

            tc    = self._record_and_get(i, 'tc_kimlik',  'tc_kimlik',
                      self.dp.tc_kimlik(),
                      f'customers[{i}].{tc_key}', scenarios)
            card  = self._record_and_get(i, 'kredi_karti', 'kredi_karti',
                      self.dp.credit_card(),
                      f'customers[{i}].{card_key}', scenarios)
            iban  = self._record_and_get(i, 'iban',        'iban',
                      self.dp.iban(),
                      f'customers[{i}].{iban_key}', scenarios)
            email = self._record_and_get(i, 'email',       'email',
                      self.dp.email(),
                      f'customers[{i}].email', scenarios)
            phone = self._record_and_get(i, 'telefon',     'telefon',
                      self.dp.phone_tr(),
                      f'customers[{i}].phone', scenarios)
            customers_data.append({
                'tc': tc, 'card': card, 'iban': iban,
                'email': email, 'phone': phone,
                'name': self.dp.full_name(),
            })

        # Step 2: Build YAML structure
        customers_list = []
        for i, c in enumerate(customers_data):
            if is_b02:
                entry = {
                    'id': i + 1, 'nm': c['name'],
                    'r1': c['tc'],  'cc': c['card'],
                    'ab': c['iban'], 'em': c['email'], 'ph': c['phone'],
                }
            else:
                entry = {
                    'id': i + 1,       'name': c['name'],
                    'tc_no': c['tc'],  'credit_card': c['card'],
                    'iban': c['iban'], 'email': c['email'], 'phone': c['phone'],
                }
            customers_list.append(entry)

        data = {
            'config': {
                'environment':   'production',
                'version':       '2.0',
                'classification': 'HIGHLY_SENSITIVE',
            },
            'customers': customers_list,
        }

        if 'B04' in scenario_ids:
            config = configparser.ConfigParser()
            config['database'] = {
                'tc_list': ','.join(c['tc'] for c in customers_data[:3]),
            }
            ini_buf = io.StringIO()
            config.write(ini_buf)
            raw_ini = base64.b64encode(ini_buf.getvalue().encode()).decode()
            data['metadata'] = {'raw_ini_config': raw_ini}
            for j, c in enumerate(customers_data[:3]):
                self.gt.record(
                    j, 'tc_in_ini', 'tc_kimlik', c['tc'],
                    f'metadata.raw_ini_config (base64-encoded INI,'
                    f' [database] tc_list, index {j})',
                    ['B04'],
                    'Base64-decode raw_ini_config, parse as INI, read [database].tc_list',
                )

        content = yaml.dump(data, allow_unicode=True, default_flow_style=False)
        for c in customers_data:
            for val in [c['tc'], c['card'], c['iban'], c['email'], c['phone']]:
                content = self._apply_text_only(content, scenarios, val)
        self._write_with_encoding(output_path, content, scenarios)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self.gt.set_metadata('yaml', record_count, scenario_ids)
        self.gt.write(truth_path)
        self.mw.add_file_entry(
            output_path, 'yaml', output_path.stat().st_size,
            record_count, 'positive', scenarios,
            ['tc_kimlik', 'kredi_karti', 'iban', 'email', 'telefon'],
            ground_truth_path=truth_path,
        )
        self.gt.clear()

    # ─── Dispatcher ───────────────────────────────────────────────────────────

    def generate(self, output_path: Path, file_type: str = 'json', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'json': self.generate_json,
            'xml':  self.generate_xml,
            'yaml': self.generate_yaml,
            'yml':  self.generate_yaml,
        }
        if file_type not in dispatch:
            raise ValueError(f"Unsupported file type: {file_type!r}")
        dispatch[file_type](output_path, **kwargs)
