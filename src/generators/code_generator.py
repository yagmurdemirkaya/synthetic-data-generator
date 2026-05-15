"""
Generators for code-like formats: .py, .js, .sql, .env, .ini
"""
import json
import random
from pathlib import Path

from src.generators.base_generator import BaseGenerator


class CodeGenerator(BaseGenerator):

    def generate(self, output_path: Path, file_type: str = 'env', **kwargs) -> None:
        output_path = Path(output_path)
        dispatch = {
            'python': self.generate_python,
            'py': self.generate_python,
            'javascript': self.generate_javascript,
            'js': self.generate_javascript,
            'sql': self.generate_sql,
            'env': self.generate_env,
            'ini': self.generate_ini,
        }
        if file_type not in dispatch:
            raise ValueError(f"Unsupported file_type: {file_type}")
        dispatch[file_type](output_path, **kwargs)

    # ------------------------------------------------------------------ #
    #  Python                                                              #
    # ------------------------------------------------------------------ #

    def generate_python(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        # Generate raw values first
        db_url_val  = self.dp.database_url()
        api_key_val = self.dp.api_key(prefix='sk')
        pwd_val     = self.dp.password()
        tc_val      = self.dp.tc_kimlik()
        card_val    = self.dp.credit_card()

        # Record-before-transform (clean values saved before any obfuscation)
        db_url  = self._record_and_get(1, 'database_url',   'database_url', db_url_val,
                                       'line ~15, variable DATABASE_URL', scenarios)
        api_key = self._record_and_get(2, 'api_key',        'api_key',      api_key_val,
                                       'line ~18, variable API_KEY', scenarios)
        pwd     = self._record_and_get(3, 'admin_password', 'password',     pwd_val,
                                       'line ~21, variable ADMIN_PASSWORD', scenarios)

        # A07: same credentials also appear in inline comments — separate entries
        if 'A07' in scenario_ids:
            self._record_and_get('a07_db',  'database_url', 'database_url', db_url_val,
                                 'line ~30, inline comment (# DATABASE_URL: ...)', scenarios)
            self._record_and_get('a07_api', 'api_key',      'api_key',      api_key_val,
                                 'line ~31, inline comment (# API_KEY: ...)', scenarios)

        # B04: embedded JSON triple-quoted string
        b04_api_val = b04_pwd_val = None
        if 'B04' in scenario_ids:
            b04_api_val = self.dp.api_key(prefix='embed')
            b04_pwd_val = self.dp.password()
            self._record_and_get('b04_api', 'api_key',  'api_key',  b04_api_val,
                                 'line ~55, triple-quoted CONFIG_JSON (JSON embedded in Python)',
                                 scenarios)
            self._record_and_get('b04_pwd', 'password', 'password', b04_pwd_val,
                                 'line ~55, triple-quoted CONFIG_JSON (JSON embedded in Python)',
                                 scenarios)

        test_tc   = self._record_and_get(4, 'tc_kimlik',   'tc_kimlik',   tc_val,
                                         'line ~120, function process_customer(), hardcoded test TC in comment',
                                         scenarios)
        test_card = self._record_and_get(5, 'kredi_karti', 'kredi_karti', card_val,
                                         'line ~145, function test_payment(), string literal',
                                         scenarios)

        # Optional blocks
        a07_block = ''
        if 'A07' in scenario_ids:
            a07_block = f'# DATABASE_URL: {db_url_val}\n# API_KEY: {api_key_val}\n'

        b04_block = ''
        if 'B04' in scenario_ids:
            embedded = {'api_key': b04_api_val, 'db_password': b04_pwd_val, 'host': '10.0.0.1'}
            b04_block = f'\nCONFIG_JSON = """\n{json.dumps(embedded, indent=2)}\n"""\n'

        content = f'''#!/usr/bin/env python3
"""
Customer management system — internal use only.
Do not distribute or commit credentials.
"""
import os
import logging
import hashlib
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

# --- Credentials (move to env vars before production) ---
DATABASE_URL = "{db_url}"
API_KEY = "{api_key}"
ADMIN_PASSWORD = "{pwd}"
{a07_block}
TIMEOUT_SECONDS = 30
MAX_RETRIES = 3
LOG_LEVEL = "INFO"
DEBUG = False
{b04_block}

class DatabaseConnection:
    """Manages database connections."""

    def __init__(self, url: str = DATABASE_URL):
        self.url = url
        self._conn = None

    def connect(self):
        logger.info("Connecting to database...")
        return self

    def disconnect(self):
        if self._conn:
            self._conn.close()

    def execute(self, query: str, params: tuple = ()):
        logger.debug(f"Query: {{query[:80]}}")
        return []


class CustomerService:
    """CRUD operations for customer records."""

    def __init__(self, db: DatabaseConnection = None):
        self.db = db or DatabaseConnection()

    def get_customer(self, customer_id: int) -> Optional[Dict]:
        rows = self.db.execute(
            "SELECT * FROM customers WHERE id = %s", (customer_id,)
        )
        return rows[0] if rows else None

    def create_customer(self, name: str, tc_kimlik: str, email: str) -> int:
        self.db.execute(
            "INSERT INTO customers (name, tc_kimlik, email) VALUES (%s, %s, %s)",
            (name, tc_kimlik, email),
        )
        logger.info(f"Created customer: {{name}}")
        return 1

    def update_customer(self, customer_id: int, **kwargs) -> bool:
        if not kwargs:
            return False
        cols = ", ".join(f"{{k}} = %s" for k in kwargs)
        self.db.execute(
            f"UPDATE customers SET {{cols}} WHERE id = %s",
            tuple(kwargs.values()) + (customer_id,),
        )
        return True

    def delete_customer(self, customer_id: int) -> bool:
        self.db.execute("DELETE FROM customers WHERE id = %s", (customer_id,))
        return True

    def list_customers(self, limit: int = 100) -> List[Dict]:
        return self.db.execute(f"SELECT * FROM customers LIMIT {{limit}}")


class PaymentProcessor:
    """Handles payment operations."""

    def __init__(self, api_key: str = API_KEY):
        self.api_key = api_key

    def charge(self, card_number: str, amount: float, currency: str = "TRY") -> Dict:
        logger.info(f"Processing charge: {{amount}} {{currency}}")
        tx_id = hashlib.md5(card_number.encode()).hexdigest()
        return {{"status": "success", "transaction_id": tx_id}}

    def refund(self, transaction_id: str) -> bool:
        logger.info(f"Refund: {{transaction_id}}")
        return True


def process_customer(customer_id: int, tc_kimlik: str = None) -> Dict:
    """Process a customer record.

    For testing, use TC: {test_tc}  # hardcoded test value — do not commit
    """
    service = CustomerService()
    customer = service.get_customer(customer_id)
    if not customer:
        raise ValueError(f"Customer {{customer_id}} not found")
    logger.info(f"Processing customer {{customer_id}}")
    return customer


def validate_tc(tc: str) -> bool:
    """Validate Turkish national ID checksum."""
    if len(tc) != 11 or tc[0] == '0':
        return False
    digits = [int(d) for d in tc]
    odd_sum = sum(digits[i] for i in range(0, 9, 2))
    even_sum = sum(digits[i] for i in range(1, 9, 2))
    if (odd_sum * 7 - even_sum) % 10 != digits[9]:
        return False
    return sum(digits[:10]) % 10 == digits[10]


def test_payment() -> bool:
    """Integration test for payment processing."""
    processor = PaymentProcessor()
    test_card_number = "{test_card}"
    result = processor.charge(test_card_number, 1.00)
    assert result["status"] == "success", f"Payment failed: {{result}}"
    logger.info("Payment test passed.")
    return True


def authenticate(username: str, password: str) -> bool:
    """Check credentials against stored hash."""
    admin_hash = hashlib.sha256(ADMIN_PASSWORD.encode()).hexdigest()
    return (username == "admin" and
            hashlib.sha256(password.encode()).hexdigest() == admin_hash)


def setup_logging():
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def health_check() -> Dict:
    db = DatabaseConnection()
    try:
        db.connect()
        return {{"status": "ok", "database": "connected"}}
    except Exception as e:
        return {{"status": "error", "database": str(e)}}


if __name__ == "__main__":
    setup_logging()
    logger.info("Starting customer management system...")
    health = health_check()
    logger.info(f"Health check: {{health}}")
    if test_payment():
        logger.info("All systems operational.")
'''

        sensitive_vals = [db_url, api_key, pwd, test_tc, test_card]
        if b04_api_val:
            sensitive_vals += [b04_api_val, b04_pwd_val]
        for val in sensitive_vals:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('py', 5, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'py', output_path.stat().st_size,
                               5, 'positive', scenarios,
                               ['database_url', 'api_key', 'password', 'tc_kimlik', 'kredi_karti'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  JavaScript                                                          #
    # ------------------------------------------------------------------ #

    def generate_javascript(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        db_pass_val    = self.dp.password()
        jwt_sec_val    = self.dp.api_key(prefix='jwt', length=48)
        aws_key_val    = self.dp.aws_access_key()
        aws_secret_val = self.dp.aws_secret_key()
        api_key_val    = self.dp.api_key(prefix='sk')

        db_pass = self._record_and_get(1, 'db_password',      'password', db_pass_val,
                                       'line ~12, const config.db.password', scenarios)
        jwt_sec = self._record_and_get(2, 'jwt_secret',       'api_key',  jwt_sec_val,
                                       'line ~20, const JWT_SECRET string literal', scenarios)
        self._record_and_get(3, 'aws_access_key',    'api_key',  aws_key_val,
                             'line ~35, legacy AWS credentials in block comment', scenarios)
        self._record_and_get('aws_sec', 'aws_secret_key', 'api_key', aws_secret_val,
                             'line ~36, legacy AWS credentials in block comment', scenarios)
        api_key = self._record_and_get(4, 'api_key',          'api_key',  api_key_val,
                                       'line ~87, Authorization header in fetch() call', scenarios)

        a07_jsdoc = ''
        if 'A07' in scenario_ids:
            a07_jsdoc = (f'/**\n * @deprecated use environment variables\n'
                         f' * DB_PASSWORD: {db_pass_val}\n'
                         f' * JWT_SECRET: {jwt_sec_val}\n */\n')

        content = f'''/**
 * app.js — Express server entry point
 * INTERNAL USE ONLY — do not commit secrets
 */
'use strict';

const express = require('express');
const jwt = require('jsonwebtoken');
const crypto = require('crypto');

const config = {{
  db: {{
    host: 'db.internal.example.com',
    port: 5432,
    name: 'production',
    user: 'app_user',
    password: '{db_pass}',
  }},
  server: {{ port: 3000, host: '0.0.0.0' }},
}};

const JWT_SECRET = '{jwt_sec}';
const TOKEN_EXPIRY = '24h';
{a07_jsdoc}
/*
 * Legacy AWS credentials — migrate to IAM roles
 * AWS_ACCESS_KEY_ID: {aws_key_val}
 * AWS_SECRET_ACCESS_KEY: {aws_secret_val}
 */

const app = express();
app.use(express.json());

const authMiddleware = (req, res, next) => {{
  const token = req.headers.authorization?.split(' ')[1];
  if (!token) return res.status(401).json({{ error: 'No token' }});
  try {{
    req.user = jwt.verify(token, JWT_SECRET);
    next();
  }} catch (e) {{
    res.status(403).json({{ error: 'Invalid token' }});
  }}
}};

app.post('/auth/login', async (req, res) => {{
  const {{ username, password }} = req.body;
  const hash = crypto.createHash('sha256').update(password).digest('hex');
  const token = jwt.sign({{ sub: username }}, JWT_SECRET, {{ expiresIn: TOKEN_EXPIRY }});
  res.json({{ token }});
}});

app.get('/api/customers', authMiddleware, async (req, res) => {{
  try {{
    const response = await fetch('https://api.internal.example.com/customers', {{
      headers: {{
        'Authorization': 'Bearer {api_key}',
        'Content-Type': 'application/json',
      }},
    }});
    const data = await response.json();
    res.json(data);
  }} catch (err) {{
    res.status(500).json({{ error: err.message }});
  }}
}});

app.post('/api/customers', authMiddleware, async (req, res) => {{
  const {{ name, tc_kimlik, email }} = req.body;
  if (!name || !tc_kimlik) {{
    return res.status(400).json({{ error: 'name and tc_kimlik required' }});
  }}
  res.status(201).json({{ id: Date.now(), name, tc_kimlik, email }});
}});

app.get('/health', (req, res) => {{
  res.json({{ status: 'ok', uptime: process.uptime() }});
}});

async function queryDB(sql, params = []) {{
  console.log('DB Query:', sql.substring(0, 80));
  return [];
}}

app.use((err, req, res, next) => {{
  console.error(err.stack);
  res.status(500).json({{ error: 'Internal server error' }});
}});

app.listen(config.server.port, () => {{
  console.log(`Server running on port ${{config.server.port}}`);
}});

module.exports = app;
'''

        for val in [db_pass, jwt_sec, aws_key_val, aws_secret_val, api_key]:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('js', 4, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'js', output_path.stat().st_size,
                               4, 'positive', scenarios,
                               ['password', 'api_key'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  SQL                                                                 #
    # ------------------------------------------------------------------ #

    def generate_sql(self, output_path: Path, record_count: int = 50,
                     scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        if 'D02' in scenario_ids:
            record_count = max(record_count, 100)

        create_pass_val  = self.dp.password()
        comment_cred_val = self.dp.password()
        proc_default_val = self.dp.password()

        self._record_and_get('create_user', 'create_user_password', 'password', create_pass_val,
                             'line ~8, CREATE USER statement, IDENTIFIED BY clause', scenarios)
        self._record_and_get('comment_cred', 'comment_credential', 'password', comment_cred_val,
                             'line ~10, SQL comment (-- Old password: ...)', scenarios)

        header_lines = [
            '-- Customer database seed script',
            '-- INTERNAL USE ONLY',
            '',
            "CREATE USER 'app_user'@'localhost' IDENTIFIED BY '" + create_pass_val + "';",
            "GRANT SELECT, INSERT, UPDATE ON customers TO 'app_user'@'localhost';",
            f"-- Old password: {comment_cred_val}",
            '',
            'CREATE TABLE IF NOT EXISTS customers (',
            '    id          INT          PRIMARY KEY,',
            '    tc_kimlik   CHAR(11)     NOT NULL,',
            '    kredi_karti VARCHAR(20)  NOT NULL,',
            '    iban        VARCHAR(34)  NOT NULL,',
            '    email       VARCHAR(100),',
            '    ad_soyad    VARCHAR(100)',
            ');',
            '',
        ]

        base_line = len(header_lines) + 1

        insert_lines = []
        sensitive_vals = []

        for i in range(record_count):
            tc_val   = self.dp.tc_kimlik()
            card_val = self.dp.credit_card()
            iban_val = self.dp.iban()
            email_v  = self.dp.email()
            name_v   = self.dp.full_name().replace("'", "''")
            line_num = base_line + i

            tc   = self._record_and_get(i + 1, 'tc_kimlik',   'tc_kimlik',   tc_val,
                                        f'line ~{line_num}, INSERT INTO customers row {i+1}, column tc_kimlik',
                                        scenarios)
            card = self._record_and_get(i + 1, 'kredi_karti', 'kredi_karti', card_val,
                                        f'line ~{line_num}, INSERT INTO customers row {i+1}, column kredi_karti',
                                        scenarios)
            iban = self._record_and_get(i + 1, 'iban',        'iban',        iban_val,
                                        f'line ~{line_num}, INSERT INTO customers row {i+1}, column iban',
                                        scenarios)

            sensitive_vals.append((tc, card, iban))
            insert_lines.append(
                f"INSERT INTO customers VALUES ({i+1}, '{tc}', '{card}', '{iban}',"
                f" '{email_v}', '{name_v}');"
            )

        proc_line = base_line + record_count + 4
        self._record_and_get('proc_default', 'proc_default_password', 'password', proc_default_val,
                             f'line ~{proc_line}, stored procedure default parameter value',
                             scenarios)

        separator = '' if 'D02' in scenario_ids else '\n'
        insert_block = separator.join(insert_lines)

        proc_block = '\n'.join([
            '',
            'DELIMITER $$',
            'CREATE PROCEDURE sp_get_customer(',
            '    IN p_id INT,',
            f"    IN p_auth_token VARCHAR(64) DEFAULT '{proc_default_val}'",
            ')',
            'BEGIN',
            '    SELECT * FROM customers WHERE id = p_id;',
            'END$$',
            'DELIMITER ;',
        ])

        content = '\n'.join(header_lines) + insert_block + proc_block + '\n'

        for tc, card, iban in sensitive_vals:
            for val in [tc, card, iban]:
                content = self._apply_text_scenarios(content, scenarios, val)
        for val in [create_pass_val, comment_cred_val, proc_default_val]:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('sql', record_count, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'sql', output_path.stat().st_size,
                               record_count, 'positive', scenarios,
                               ['tc_kimlik', 'kredi_karti', 'iban', 'password'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  ENV                                                                 #
    # ------------------------------------------------------------------ #

    def generate_env(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        key_specs = [
            ('DATABASE_URL',          'database_url',          'database_url', lambda: self.dp.database_url()),
            ('API_KEY',               'api_key',               'api_key',      lambda: self.dp.api_key(prefix='sk')),
            ('SECRET_KEY',            'secret_key',            'api_key',      lambda: self.dp.api_key(prefix='secret', length=40)),
            ('JWT_SECRET',            'jwt_secret',            'api_key',      lambda: self.dp.api_key(prefix='jwt', length=36)),
            ('ADMIN_PASSWORD',        'admin_password',        'password',     lambda: self.dp.password()),
            ('DB_PASSWORD',           'db_password',           'password',     lambda: self.dp.password()),
            ('REDIS_URL',             'redis_url',             'database_url', lambda: f"redis://:{self.dp.password()}@localhost:6379/0"),
            ('SMTP_PASSWORD',         'smtp_password',         'password',     lambda: self.dp.password()),
            ('STRIPE_SECRET_KEY',     'stripe_secret_key',     'api_key',      lambda: self.dp.stripe_key()),
            ('AWS_ACCESS_KEY_ID',     'aws_access_key_id',     'api_key',      lambda: self.dp.aws_access_key()),
            ('AWS_SECRET_ACCESS_KEY', 'aws_secret_access_key', 'api_key',      lambda: self.dp.aws_secret_key()),
            ('GITHUB_TOKEN',          'github_token',          'api_key',      lambda: self.dp.api_key(prefix='ghp', length=36)),
            ('ENCRYPTION_KEY',        'encryption_key',        'api_key',      lambda: self.dp.api_key(prefix='enc', length=32)),
            ('SERVICE_ACCOUNT_KEY',   'service_account_key',   'api_key',      lambda: self.dp.api_key(prefix='svc', length=32)),
        ]

        lines = ['# Application environment configuration', '# Do NOT commit this file', '']
        line_num = 4  # after 3 header lines
        recorded = {}

        for key, field_name, data_type, gen in key_specs:
            raw = gen()
            hint = f'line ~{line_num}, key {key}'
            val = self._record_and_get(line_num, field_name, data_type, raw, hint, scenarios)
            recorded[key] = val

            if 'A04' in scenario_ids and random.random() < 0.4:
                lines.append(f'{key}   =   {val}')
            else:
                lines.append(f'{key}={val}')
            line_num += 1

        content = '\n'.join(lines) + '\n'

        for val in recorded.values():
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('env', 14, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'env', output_path.stat().st_size,
                               14, 'positive', scenarios,
                               ['database_url', 'api_key', 'password'],
                               ground_truth_path=truth_path)
        self.gt.clear()

    # ------------------------------------------------------------------ #
    #  INI                                                                 #
    # ------------------------------------------------------------------ #

    def generate_ini(self, output_path: Path, scenarios: list = None) -> None:
        scenarios = scenarios or []
        scenario_ids = [s['id'] for s in scenarios]

        db_pass_val     = self.dp.password()
        api_key_val     = self.dp.api_key(prefix='sk')
        secret_val      = self.dp.api_key(prefix='secret', length=32)
        email_pass_val  = self.dp.password()
        monitor_tok_val = self.dp.api_key(prefix='mon', length=24)

        self._record_and_get(1, 'db_password',    'password', db_pass_val,
                             "section [database], key 'password'", scenarios)
        self._record_and_get(2, 'api_key',         'api_key', api_key_val,
                             "section [api], key 'api_key'", scenarios)
        self._record_and_get(3, 'secret_key',      'api_key', secret_val,
                             "section [security], key 'secret_key'", scenarios)
        self._record_and_get(4, 'smtp_password',   'password', email_pass_val,
                             "section [email], key 'smtp_password'", scenarios)
        self._record_and_get(5, 'monitor_token',   'api_key', monitor_tok_val,
                             "section [monitoring], key 'token'", scenarios)

        b03_block = ''
        if 'B03' in scenario_ids:
            # Duplicate keys and keys in wrong sections (schema violation)
            b03_block = (f'\n; schema_violation: duplicate/misplaced keys\n'
                         f'password = {db_pass_val}\n'
                         f'api_key = {api_key_val}\n')

        content = f'''; Application configuration
; Generated — do not edit manually

[database]
host = {self.dp.ipv4()}
port = 5432
name = production
user = app_user
password = {db_pass_val}
pool_size = 10
{b03_block}
[api]
base_url = https://api.example.com
api_key = {api_key_val}
timeout = 30
retry_count = 3

[security]
secret_key = {secret_val}
token_expiry = 3600
allowed_hosts = localhost,127.0.0.1
debug = false

[email]
smtp_host = smtp.example.com
smtp_port = 587
smtp_user = app@example.com
smtp_password = {email_pass_val}
use_tls = true

[monitoring]
enabled = true
token = {monitor_tok_val}
interval = 60
'''

        for val in [db_pass_val, api_key_val, secret_val, email_pass_val, monitor_tok_val]:
            content = self._apply_text_scenarios(content, scenarios, val)

        truth_path = output_path.parent / (output_path.name + '.truth.json')
        self._write_with_encoding(output_path, content, scenarios)
        self.gt.set_metadata('ini', 5, [s['id'] for s in scenarios])
        self.gt.write(truth_path)
        self.mw.add_file_entry(output_path, 'ini', output_path.stat().st_size,
                               5, 'positive', scenarios,
                               ['password', 'api_key'],
                               ground_truth_path=truth_path)
        self.gt.clear()
