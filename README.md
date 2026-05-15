# Sentetik Hassas Veri Üretici

Hassas veri tarama araçlarını **nicel olarak test etmek** için karmaşık sentetik PII dosyaları üreten Python projesi. Her üretim işlemi, tarayıcı doğruluğunu ölçmek için makine tarafından okunabilir ground truth referanslarıyla birlikte gelir.

---

## Amaç

Gerçek veri kullanmadan tarama araçlarının güçlü ve zayıf yönlerini ölçmek. Proje şu soruları sayısal olarak yanıtlar:

- Tarayıcım Base64 kodlu TC kimlik numaralarını buluyor mu?
- Gürültü enjeksiyonu sonra precision düşüyor mu?
- Yanlış pozitif oranım ne?

---

## Üç Çıktı — Her Zaman Birlikte

Her dosya üretimi üç çıktı üretir:

```
output/
├── positive/
│   ├── musteri_listesi_A02_B01.csv             ← (1) Karmaşık veri dosyası
│   └── musteri_listesi_A02_B01.csv.truth.json  ← (3) Temiz referans (ground truth)
└── manifests/
    └── manifest_20240115_143022.json            ← (2) Senaryo kayıtları
```

| # | Dosya | Açıklama |
|---|-------|----------|
| 1 | Karmaşık dosya | Sentetik hassas veri, karmaşıklık senaryoları uygulanmış halde |
| 2 | Manifesto | Hangi senaryoların uygulandığı, batch bilgisi |
| 3 | Ground truth | Karmaşıklık giderildiğinde bulunması gereken temiz değerler |

### Somut Örnek — A02 Gürültü Enjeksiyonu

**Karmaşık dosyadaki değer:**
```
TC: ba12de3mo4sa5te6ya78ya9ya0ya1
```

**Ground truth `clean_value`:**
```
12345678901
```

**`recovery_instruction`:**
```
Remove all non-digit noise characters between digits
```

Tarayıcı `12345678901` değerini raporlarsa → **True Positive**.
Tarayıcı hiçbir şey bulamazsa → **False Negative**.

---

## Kurulum

```bash
pip install -r requirements.txt
pip install -e .      # sdg-generate, sdg-validate, sdg-compare komutlarını yükler
```

**Gereksinimler:** Python 3.10+

---

## Hızlı Başlangıç

```bash
# Mevcut senaryoları listele
sdg-generate list-scenarios

# Tüm formatlarda küçük batch üret (tekrarlanabilir)
sdg-generate all --size small --seed 42 --verbose

# Tarayıcı çıktısını ground truth ile karşılaştır
sdg-compare my_scanner_output.json --truth-dir output --format text
```

---

## Karmaşıklık Senaryoları

Proje 25 karmaşıklık senaryosu içerir; 4 kategoride gruplanmıştır.

### Kategori A — Metin

| ID | Kod | Şiddet | Açıklama |
|----|-----|--------|----------|
| A01 | concatenated | low | Hassas veri ayraç olmadan bitişik yazılır |
| A02 | noise_injection | medium | Rakamlar arasına rastgele gürültü karakterleri eklenir |
| A03 | line_break_split | medium | Tek bir hassas değer birden fazla satıra bölünür |
| A04 | whitespace_flood | low | Verinin etrafına aşırı boşluk ve sekme karakteri eklenir |
| A05 | unicode_lookalike | high | ASCII rakamlar görsel benzer unicode karakterlerle değiştirilir |
| A06 | reversed_segments | high | Hassas verinin bölümleri ters sırada yazılır |
| A07 | comment_embedding | medium | Hassas veri yorum satırlarına gömülür |
| A08 | partial_masking | high | Değerin bir kısmı yıldız karakteriyle maskelenir |
| A09 | label_mismatch | medium | Alan etiketi içerikle eşleşmez |
| A10 | language_mix | low | Türkçe ve İngilizce etiketler aynı dosyada karışık kullanılır |

### Kategori B — Yapısal

| ID | Kod | Şiddet | Açıklama |
|----|-----|--------|----------|
| B01 | deep_nesting | medium | Hassas veri 8+ seviyeli iç içe yapıya gömülür |
| B02 | key_obfuscation | high | JSON/YAML anahtarları anlamsız veya yanıltıcı isimler kullanır |
| B03 | schema_violation | medium | Dosya beklenen şemayı ihlal eder: beklenmedik sütunlar veya eksik başlık |
| B04 | multiformat_embed | high | Bir format içinde başka bir format gömülüdür |
| B05 | repeated_headers | low | CSV/Excel'de veri satırları arasına birden fazla başlık tekrar eder |
| B06 | column_shuffle | medium | Sütunlar beklenmedik sırada veya sütun isimleri eksiktir |
| B07 | data_fragmentation | medium | Tek kayıt birden fazla satır veya bloğa bölünür |

### Kategori C — Encoding

| ID | Kod | Şiddet | Açıklama |
|----|-----|--------|----------|
| C01 | encoding_mismatch | medium | Dosya farklı bir encoding ile yazılıp farklı encoding'de açılır |
| C02 | base64_payload | high | Hassas değerler base64 kodlanarak yazılır |
| C03 | hex_encoding | high | Hassas değerler hex string olarak temsil edilir |
| C04 | mixed_newlines | low | Aynı dosyada karışık satır sonu karakterleri kullanılır |
| C05 | bom_injection | low | Dosyanın başına veya ortasına BOM karakteri eklenir |

### Kategori D — Boyut/Yoğunluk

| ID | Kod | Şiddet | Açıklama |
|----|-----|--------|----------|
| D01 | sparse_sensitive | medium | Büyük dosyada az sayıda hassas kayıt dağınık şekilde bulunur |
| D02 | dense_sensitive | low | Küçük dosyada her satırda yoğun PII verisi bulunur |
| D03 | giant_single_line | medium | Tüm veri tek çok uzun satırda bulunur |
| D04 | empty_dominant | low | Dosyanın %90'ı boş satırlardan oluşur; hassas veri seyrek dağılmıştır |

---

## Ground Truth Dosyası

Her karmaşık dosyanın yanında bir `.truth.json` dosyası bulunur. Bu dosya tarayıcının **bulması gereken temiz değerleri** içerir.

```json
{
  "ground_truth_version": "1.0",
  "source_file": "musteri_listesi_A02.csv",
  "generated_at": "2024-01-15T14:30:22",
  "metadata": {
    "file_format": "csv",
    "total_records": 25,
    "total_sensitive_values": 175,
    "applied_scenarios": ["A02", "B01"],
    "data_types_present": ["tc_kimlik", "kredi_karti", "iban", "email", "telefon"]
  },
  "how_to_use": "Compare your scanner output against clean_value for each entry.",
  "sensitive_values": [
    {
      "record_id": 1,
      "field_name": "tc_kimlik",
      "data_type": "tc_kimlik",
      "clean_value": "12345678901",
      "location_hint": "row 2, column TC_Kimlik",
      "applied_scenarios": ["A02"],
      "recovery_instruction": "Remove all non-digit noise characters between digits"
    }
  ],
  "summary_by_type": {
    "tc_kimlik": {"count": 25, "all_values": ["12345678901"]}
  }
}
```

### Alan Referansı

| Alan | Açıklama |
|------|----------|
| `clean_value` | Karmaşıklık giderildiğinde tarayıcının raporlaması gereken değer |
| `location_hint` | Kaynak dosyada değerin bulunduğu yer (satır/sütun) |
| `applied_scenarios` | Bu değere hangi senaryo(lar)ın uygulandığı |
| `recovery_instruction` | Karmaşıklığı nasıl geri alacağını açıklayan insan-okunabilir talimat |

### Negatif Dosya Yapısı

```json
{
  "file_category": "negative",
  "expected_findings": 0,
  "expected_false_positives": 6,
  "false_positive_traps": [
    {"type": "tc_kimlik", "value": "11111111111", "reason": "repeated digit pattern"}
  ],
  "scanner_expectation": "Zero findings expected. Any finding is a false positive."
}
```

---

## Scanner Karşılaştırması

### Giriş Formatı

Tarayıcı çıktınızı şu formata dönüştürün:

```json
{
  "scan_results": [
    {
      "file": "output/positive/musteri.csv",
      "findings": [
        {
          "type": "tc_kimlik",
          "value": "12345678901",
          "location": "row 3, column TC_Kimlik"
        }
      ]
    }
  ]
}
```

Desteklenen tipler: `tc_kimlik`, `kredi_karti`, `iban`, `email`, `telefon`, `api_key`, `password`

### Karşılaştırma Komutu

```bash
sdg-compare my_scanner_output.json --truth-dir output --format text
```

### Örnek Rapor Çıktısı

```
FILE                           TP   FN   FP   PREC   RECALL   F1
─────────────────────────────────────────────────────────────────
positive/20240115_csv.csv      23    2    0   1.00    0.92   0.96
positive/20240115_json.json    18    7    1   0.95    0.72   0.82
negative/clean_content.txt      0    0    2   ─       ─      ─

OVERALL
  True Positives  : 41
  False Negatives : 9
  False Positives : 3
  Precision       : 0.93
  Recall          : 0.82
  F1              : 0.87
```

### Metrikler

| Metrik | Formül | Anlam |
|--------|--------|-------|
| **TP** | — | Scanner, ground truth'taki değeri buldu |
| **FN** | — | Ground truth'ta var ama scanner bulamadı |
| **FP** | — | Scanner buldu ama ground truth'ta yok |
| **Precision** | TP / (TP + FP) | Bulunanların ne kadarı gerçekten hassas |
| **Recall** | TP / (TP + FN) | Hassas değerlerin ne kadarı bulundu |
| **F1** | 2·P·R / (P+R) | Dengeli skor |

---

## CLI Referansı

### `sdg-generate all`

```
sdg-generate all [OPTIONS]

  Generate synthetic files for all (or selected) formats.

Options:
  --size [tiny|small|medium|large|xlarge]
                                  Preset record count.  [default: small]
  --seed INTEGER                  Random seed for reproducibility.
  --formats TEXT                  Specific formats (repeatable). Default: all.
  --scenarios TEXT                Specific scenario IDs (repeatable). Default: auto.
  --output-dir PATH               Output directory. Default: output/positive.
  --verbose / --no-verbose        Show per-file scenario details.
```

### `sdg-generate file`

```
sdg-generate file OUTPUT_PATH [OPTIONS]

  Generate a single synthetic file.

Arguments:
  OUTPUT_PATH   Path for the generated file.

Options:
  -f, --format [txt|csv|log|json|xml|yaml|docx|xlsx|pdf|py|js|sql|env|ini]
                                  File format (required).
  -n, --records INTEGER           Number of records.  [default: 20]
  --scenarios TEXT                Scenario IDs to apply (repeatable).
  --seed INTEGER                  Random seed.
  --no-ground-truth               Skip writing the .truth.json file.
```

### `sdg-generate list-scenarios`

```
sdg-generate list-scenarios

  List all 25 complexity scenarios grouped by category.
```

### `sdg-validate`

```
sdg-validate DIRECTORY

  Scan DIRECTORY for sensitive patterns and compare to ground truth.
  Quick sanity check that files contain expected data.
```

### `sdg-compare`

```
sdg-compare SCANNER_OUTPUT_FILE [OPTIONS]

  Compare scanner output against ground truth files.

Arguments:
  SCANNER_OUTPUT_FILE   Path to scanner output JSON.

Options:
  --truth-dir PATH      Directory to search for .truth.json files.  [default: output]
  --output PATH         Write report to file instead of stdout.
  --format [text|json|csv]
                        Report format.  [default: text]
  --strict / --no-strict
                        Strict mode: location_hint must also match.
```

---

## Desteklenen Formatlar

| Format | Uzantı | Üretici |
|--------|--------|---------|
| Düz metin | `.txt` | TextGenerator |
| CSV | `.csv` | TextGenerator |
| Log | `.log` | TextGenerator |
| JSON | `.json` | StructuredGenerator |
| XML | `.xml` | StructuredGenerator |
| YAML | `.yaml` | StructuredGenerator |
| Word belgesi | `.docx` | OfficeGenerator |
| Excel | `.xlsx` | OfficeGenerator |
| PDF | `.pdf` | OfficeGenerator |
| Python | `.py` | CodeGenerator |
| JavaScript | `.js` | CodeGenerator |
| SQL | `.sql` | CodeGenerator |
| Env dosyası | `.env` | CodeGenerator |
| INI config | `.ini` | CodeGenerator |

---

## Proje Yapısı

```
synthetic-data-generator/
├── config/
│   ├── settings.py               OUTPUT_DIR, GROUND_TRUTH_SUFFIX, SENSITIVE_PATTERNS
│   └── complexity_catalog.py     25 senaryonun tanımları
├── src/
│   ├── core/
│   │   ├── ground_truth.py       GroundTruthRecorder
│   │   ├── scenario_engine.py    ScenarioEngine
│   │   ├── manifest_writer.py    ManifestWriter
│   │   └── data_primitives.py    TC, IBAN, kredi kartı, API key üreticileri
│   ├── generators/
│   │   ├── base_generator.py     _record_and_get(), _apply_text_scenarios()
│   │   ├── text_generator.py     TXT, CSV, LOG
│   │   ├── structured_generator.py  JSON, XML, YAML
│   │   ├── office_generator.py   DOCX, XLSX, PDF
│   │   ├── code_generator.py     PY, JS, SQL, ENV, INI
│   │   └── negative_generator.py Temiz ve false-positive dosyalar
│   └── validators/
│       ├── output_validator.py
│       └── truth_comparator.py   Scanner çıktısı vs ground truth
├── scripts/
│   ├── generate.py               sdg-generate CLI
│   ├── validate.py               sdg-validate CLI
│   └── compare.py                sdg-compare CLI
├── docs/
│   ├── ground_truth_guide.md     Ground truth sistemi detaylı rehber
│   ├── complexity_scenarios.md   25 senaryonun tam referansı
│   └── scanner_output_format.json  Örnek scanner çıktı formatı
└── tests/
    ├── test_data_primitives.py
    ├── test_scenario_engine.py
    ├── test_generators.py
    ├── test_ground_truth.py
    ├── test_manifest.py
    └── test_complexity.py
```

---

## Yasal Uyarı

Üretilen tüm veriler tamamen **sentetiktir**. Gerçek kişilere ait TC kimlik numarası, IBAN, kredi kartı veya başka hassas bilgi içermez.

`output/` dizini `.gitignore` ile dışlanmıştır — üretilen dosyaları commit'lemeyin.
