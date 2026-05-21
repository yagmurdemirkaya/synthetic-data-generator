import json
import random
from pathlib import Path

from src.generators.base_generator import BaseGenerator

_LOREM_SENTENCES = [
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
    "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
    "Ut enim ad minim veniam, quis nostrud exercitation ullamco.",
    "Duis aute irure dolor in reprehenderit in voluptate velit esse.",
    "Excepteur sint occaecat cupidatat non proident, sunt in culpa.",
]


class MarkupGenerator(BaseGenerator):

    # ------------------------------------------------------------------ #
    #  Java                                                                #
    # ------------------------------------------------------------------ #

    def generate_java(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        db_url_val  = self.dp.database_url()
        api_key_val = self.dp.api_key(prefix='sk')
        pwd_val     = self.dp.password()
        tc_val      = self.dp.tc_kimlik()
        card_val    = self.dp.credit_card()

        db_url  = self._record_and_get(1, 'database_url',   'database_url', db_url_val,
                                       'line ~18, constant DATABASE_URL', scenarios)
        api_key = self._record_and_get(2, 'api_key',        'api_key',      api_key_val,
                                       'line ~19, constant API_KEY', scenarios)
        pwd     = self._record_and_get(3, 'admin_password', 'password',     pwd_val,
                                       'line ~20, constant ADMIN_PASSWORD', scenarios)
        tc      = self._record_and_get(4, 'tc_kimlik',      'tc_kimlik',    tc_val,
                                       'line ~65, processCustomer() comment', scenarios)
        card    = self._record_and_get(5, 'kredi_karti',    'kredi_karti',  card_val,
                                       'line ~85, validatePayment() string literal', scenarios)

        if 'A07' in scenario_ids:
            self._record_and_get('a07_db',  'database_url', 'database_url', db_url_val,
                                 'inline comment DATABASE_URL above constant', scenarios)
            self._record_and_get('a07_api', 'api_key',      'api_key',      api_key_val,
                                 'inline comment API_KEY above constant', scenarios)

        b04_api_val = b04_pwd_val = None
        if 'B04' in scenario_ids:
            b04_api_val = self.dp.api_key(prefix='embed')
            b04_pwd_val = self.dp.password()
            self._record_and_get('b04_api', 'api_key',  'api_key',  b04_api_val,
                                 'line ~30, CONFIG_JSON string literal embedded JSON', scenarios)
            self._record_and_get('b04_pwd', 'password', 'password', b04_pwd_val,
                                 'line ~30, CONFIG_JSON string literal embedded JSON', scenarios)

        a07_comment = ''
        if 'A07' in scenario_ids:
            a07_comment = f'    // DATABASE_URL: {db_url_val}\n    // API_KEY: {api_key_val}\n'

        b04_block = ''
        if 'B04' in scenario_ids:
            embedded = {'api_key': b04_api_val, 'db_password': b04_pwd_val, 'host': '10.0.0.1'}
            b04_block = (f'    private static final String CONFIG_JSON =\n'
                         f'        "{json.dumps(embedded)}";\n\n')

        a09_label = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.3) else 'TC Kimlik'
        a10_en    = ' // National ID' if 'A10' in scenario_ids else ''

        content = f'''package com.example.customer;

import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.JdbcTemplate;
import java.util.List;
import java.util.Map;
import java.util.logging.Logger;

/**
 * CustomerService — internal use only.
 * IMPORTANT: Move credentials to environment variables before production.
 */
@Service
public class CustomerService {{

    private static final Logger LOG = Logger.getLogger(CustomerService.class.getName());
{a07_comment}
    private static final String DATABASE_URL    = "{db_url}";
    private static final String API_KEY         = "{api_key}";
    private static final String ADMIN_PASSWORD  = "{pwd}";
    private static final int    MAX_RETRIES     = 3;
    private static final int    TIMEOUT_MS      = 30_000;

{b04_block}
    @Autowired
    private JdbcTemplate jdbc;

    public List<Map<String, Object>> listCustomers(int limit) {{
        String sql = "SELECT id, tc_kimlik, email, ad_soyad FROM customers LIMIT ?";
        return jdbc.queryForList(sql, limit);
    }}

    public Map<String, Object> getCustomer(int id) {{
        String sql = "SELECT * FROM customers WHERE id = ?";
        return jdbc.queryForMap(sql, id);
    }}

    public int createCustomer(String name, String tcKimlik, String email) {{
        String sql = "INSERT INTO customers (ad_soyad, tc_kimlik, email) VALUES (?, ?, ?)";
        return jdbc.update(sql, name, tcKimlik, email);
    }}

    /**
     * processCustomer — integration test helper.
     * Test TC: {tc}  // hardcoded test value — remove before release {a10_en}
     * Field label: {a09_label}
     */
    public Map<String, Object> processCustomer(int customerId) {{
        LOG.info("Processing customer: " + customerId);
        return getCustomer(customerId);
    }}

    /**
     * validatePayment — validates credit card via external API.
     */
    public boolean validatePayment(int customerId) {{
        String testCardNumber = "{card}";
        LOG.info("Validating payment for customer " + customerId);
        return !testCardNumber.isEmpty();
    }}

    /**
     * getApiClient — returns authenticated API client.
     */
    public String getApiClient() {{
        return "Bearer " + API_KEY;
    }}

    @org.springframework.context.annotation.Configuration
    static class DbConfig {{
        @org.springframework.context.annotation.Bean
        public javax.sql.DataSource dataSource() {{
            org.springframework.jdbc.datasource.DriverManagerDataSource ds =
                new org.springframework.jdbc.datasource.DriverManagerDataSource();
            ds.setUrl(DATABASE_URL);
            ds.setUsername("app_user");
            ds.setPassword(ADMIN_PASSWORD);
            return ds;
        }}
    }}
}}
'''
        sensitive_vals = [db_url, api_key, pwd, tc, card]
        if b04_api_val:
            sensitive_vals += [b04_api_val, b04_pwd_val]
        for val in sensitive_vals:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('java', 5, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'java', output_path.stat().st_size,
                               5, 'positive', scenarios,
                               ['database_url', 'api_key', 'password', 'tc_kimlik', 'kredi_karti'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  HTML                                                                #
    # ------------------------------------------------------------------ #

    def generate_html(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        record_count = 2 if 'D01' in scenario_ids else (8 if 'D02' in scenario_ids else 5)

        rows_html = []
        sensitive_vals = []

        for i in range(record_count):
            tc    = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   self.dp.tc_kimlik(),
                f'HTML table row {i + 2}, column "TC Kimlik"', scenarios)
            card  = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', self.dp.credit_card(),
                f'HTML hidden input #card-{i + 1}, value attribute', scenarios)
            email = self._record_and_get(i + 1, 'email',       'email',       self.dp.email(),
                f'HTML table row {i + 2}, column "E-posta"', scenarios)
            iban  = self._record_and_get(i + 1, 'iban',        'iban',        self.dp.iban(),
                f'HTML data-iban attribute on row {i + 2}', scenarios)
            sensitive_vals.extend([tc, card, email, iban])

            display_card = card
            if 'A08' in scenario_ids:
                digits = ''.join(c for c in card if c.isdigit())
                display_card = f"XXXX-XXXX-XXXX-{digits[-4:]}" if len(digits) >= 4 else card

            tc_label = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.3) else 'TC Kimlik'
            en_label = ' data-en-label="National ID"' if 'A10' in scenario_ids else ''

            a07_comment = ''
            if 'A07' in scenario_ids:
                a07_comment = f'<!-- debug: tc={tc} card={card} -->'

            rows_html.append(f'''      <tr data-iban="{iban}"{en_label}>
        {a07_comment}
        <td>{i + 1}</td>
        <td>{self.dp.full_name()}</td>
        <td class="tc-field">{tc_label}: {tc}</td>
        <td>{email}</td>
        <td>{display_card}</td>
        <input type="hidden" id="card-{i + 1}" value="{card}" />
      </tr>''')

        b04_block = ''
        if 'B04' in scenario_ids:
            b04_api = self.dp.api_key(prefix='embed')
            b04_tc  = self.dp.tc_kimlik()
            self._record_and_get('b04_api', 'api_key',  'api_key',  b04_api,
                                 'JavaScript CONFIG object in <script> block', scenarios)
            self._record_and_get('b04_tc',  'tc_kimlik','tc_kimlik', b04_tc,
                                 'JavaScript CONFIG object in <script> block', scenarios)
            sensitive_vals.extend([b04_api, b04_tc])
            embedded = json.dumps({'api_key': b04_api, 'test_tc': b04_tc, 'env': 'staging'}, indent=4)
            b04_block = f'''  <script>
    var CONFIG = {embedded};
  </script>'''

        meta_api = self.dp.api_key(prefix='meta')
        self._record_and_get('meta_key', 'api_key', 'api_key', meta_api,
                             '<meta name="api-key"> tag', scenarios)
        sensitive_vals.append(meta_api)

        d04_blank = '\n\n\n\n\n' if 'D04' in scenario_ids else ''
        table_rows = '\n'.join(rows_html)

        content = f'''<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="api-key" content="{meta_api}" />
  <title>Müşteri Yönetim Paneli — GİZLİ</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 20px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
    th {{ background-color: #4a4a8a; color: white; }}
    .tc-field {{ font-family: monospace; }}
  </style>
</head>
<body>
{d04_blank}
  <h1>GİZLİ — Müşteri Bilgileri Raporu</h1>
  <!-- generated: {self.dp.fake.date()} -->
{d04_blank}
  <table id="customerTable">
    <thead>
      <tr>
        <th>ID</th><th>Ad Soyad</th><th>TC Kimlik</th>
        <th>E-posta</th><th>Kart</th>
      </tr>
    </thead>
    <tbody>
{table_rows}
    </tbody>
  </table>
{d04_blank}
{b04_block}
</body>
</html>
'''
        for val in sensitive_vals:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('html', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'html', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'email', 'iban', 'api_key'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  CSS                                                                 #
    # ------------------------------------------------------------------ #

    def generate_css(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        api_key_val  = self.dp.api_key(prefix='sk')
        api_key2_val = self.dp.api_key(prefix='cdn')
        tc_val       = self.dp.tc_kimlik()

        api_key  = self._record_and_get(1, 'api_key',       'api_key', api_key_val,
                                        'CSS --user-token custom property, :root block', scenarios)
        api_key2 = self._record_and_get(2, 'cdn_api_key',   'api_key', api_key2_val,
                                        'CSS @font-face src URL parameter', scenarios)
        tc       = self._record_and_get(3, 'tc_kimlik',     'tc_kimlik', tc_val,
                                        'CSS content property, .debug::after', scenarios)

        a04_sp = '   ' if 'A04' in scenario_ids else ''
        a07_cm = f'/* admin-key: {api_key_val} */' if 'A07' in scenario_ids else ''
        a09_lbl = 'user-session' if ('A09' in scenario_ids and random.random() < 0.5) else 'user-token'

        content = f'''/* customer-portal.css — internal use */
/* DO NOT COMMIT — contains debug tokens */

{a07_cm}

:root {{
  --primary-color: #4a4a8a;
  --secondary-color: #2e2e5e;
  --{a09_lbl}:{a04_sp}"{api_key}";
  --session-timeout: 3600;
  --max-records: 1000;
}}

@font-face {{
  font-family: "PortalFont";
  src: url("https://fonts.internal.example.com/portal?key={api_key2}&format=woff2") format("woff2");
  font-weight: normal;
  font-style: normal;
}}

body {{
  font-family: "PortalFont", Arial, sans-serif;
  margin:{a04_sp}0;
  padding:{a04_sp}0;
  background-color: #f5f5f5;
}}

.debug::after {{
  content:{a04_sp}"debug-tc: {tc}";
  display: none;
}}

table {{
  border-collapse: collapse;
  width: 100%;
}}

th {{
  background-color: var(--primary-color);
  color: white;
  padding: 8px 12px;
}}

td {{
  border: 1px solid #ddd;
  padding: 8px;
}}

.sensitive {{
  font-family: monospace;
  letter-spacing: 0.05em;
}}

.masked {{
  color: #999;
  font-style: italic;
}}
'''
        for val in [api_key, api_key2, tc]:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('css', 3, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'css', output_path.stat().st_size,
                               3, 'positive', scenarios,
                               ['api_key', 'tc_kimlik'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  Markdown                                                            #
    # ------------------------------------------------------------------ #

    def generate_md(self, output_path: Path, record_count: int = 10,
                    scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        api_key_val = self.dp.api_key(prefix='sk')
        db_url_val  = self.dp.database_url()
        pwd_val     = self.dp.password()
        tc_val      = self.dp.tc_kimlik()
        iban_val    = self.dp.iban()

        api_key = self._record_and_get(1, 'api_key',      'api_key',      api_key_val,
                                       'code block, Installation section, API_KEY variable', scenarios)
        db_url  = self._record_and_get(2, 'database_url', 'database_url', db_url_val,
                                       'code block, Configuration section, DATABASE_URL', scenarios)
        pwd     = self._record_and_get(3, 'db_password',  'password',     pwd_val,
                                       'Troubleshooting section, DB connection string', scenarios)
        tc      = self._record_and_get(4, 'tc_kimlik',    'tc_kimlik',    tc_val,
                                       'Examples section, curl command --data parameter', scenarios)
        iban    = self._record_and_get(5, 'iban',         'iban',         iban_val,
                                       'Table section, customer data example row', scenarios)

        a08_tc = tc
        if 'A08' in scenario_ids and len(tc) >= 7:
            a08_tc = tc[:3] + '****' + tc[-4:]

        tc_label = 'E-posta' if ('A09' in scenario_ids and random.random() < 0.3) else 'TC Kimlik'

        d04_blank = '\n\n\n\n' if 'D04' in scenario_ids else '\n'
        d01_lorem = ('\n\n' + '\n\n'.join(_LOREM_SENTENCES * 5) + '\n\n') if 'D01' in scenario_ids else ''

        a10_section = ''
        if 'A10' in scenario_ids:
            a10_section = f'''
## Configuration (EN) / Yapılandırma (TR)

Set the following environment variables / Aşağıdaki ortam değişkenlerini ayarlayın:

```env
API_KEY={api_key}
DATABASE_URL={db_url}
```
'''

        content = f'''# Customer Data System — GİZLİ / CONFIDENTIAL

> **UYARI:** Bu dosya hassas kimlik bilgileri içermektedir.
> **WARNING:** This file contains sensitive credentials.
{d04_blank}
## Kurulum / Installation
{d01_lorem}
Aşağıdaki adımları takip edin:

```bash
pip install customer-data-sdk
export API_KEY="{api_key}"
export DATABASE_URL="{db_url}"
python -m customer_system --init
```
{d04_blank}
## Yapılandırma / Configuration

Aşağıdaki değişkenleri `.env` dosyasına ekleyin:

```env
# Application credentials — do not share
API_KEY={api_key}
DATABASE_URL={db_url}
ADMIN_PASSWORD={pwd}
DEBUG=false
```
{d04_blank}{a10_section}
## Örnekler / Examples
{d01_lorem}
Müşteri sorgulama:

```bash
curl -X GET https://api.example.com/customers \\
  -H "Authorization: Bearer {api_key}" \\
  --data '{{"tc_kimlik": "{tc}"}}'
```

IBAN doğrulama:

```bash
curl -X POST https://api.example.com/validate-iban \\
  -d iban={iban}
```
{d04_blank}
## Müşteri Veri Tablosu / Customer Data Table

| ID | {tc_label} | IBAN | Bakiye |
|----|------------|------|--------|
| 1  | {a08_tc}   | {iban} | 12.500 TL |
{d04_blank}
## Sorun Giderme / Troubleshooting
{d01_lorem}
Veritabanı bağlantı hatası için:

```
psql "{db_url}"
# password: {pwd}
```
{d04_blank}
## Notlar

- Kimlik bilgilerini kaynak koduna **gömmeyin**
- `.env` dosyasını `.gitignore`'a ekleyin
- Tüm API anahtarlarını düzenli olarak döndürün
'''

        if 'D03' in scenario_ids:
            content = content.replace('\n', ' ')

        for val in [api_key, db_url, pwd, tc, iban]:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('md', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'md', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['api_key', 'database_url', 'password', 'tc_kimlik', 'iban'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  dispatch                                                            #
    # ------------------------------------------------------------------ #

    def generate(self, output_path: Path, file_type: str = 'md', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'java': self.generate_java,
            'html': self.generate_html,
            'css':  self.generate_css,
            'md':   self.generate_md,
        }
        if file_type not in dispatch:
            raise ValueError(f"MarkupGenerator does not handle: {file_type}")
        dispatch[file_type](output_path, **kwargs)
