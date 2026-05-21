# CLAUDE.md — synthetic-data-generator

> Bu dosya her `/clear` sonrası Claude Code'un projeyi yeniden anlaması için okunur.
> Her prompt başına: "Read CLAUDE.md first, then proceed." yaz.

---

## Projenin Tek Cümlelik Amacı

Hassas veri tarama sistemlerini test etmek için karmaşık sentetik veri üretir;
her üretilen dosyanın yanına **ground truth** (temiz veri referansı) yazar.

---

## Üç Çıktı — Her Zaman Birlikte

```
output/positive/
├── musteri.csv                  ← (1) Karmaşık sentetik veri
└── musteri.csv.truth.json       ← (3) Temiz veri (ground truth)

output/manifests/
└── manifest_20240115.json       ← (2) Hangi senaryolar kullanıldı
```

| Çıktı | İçerik | Kullanım |
|-------|--------|----------|
| Karmaşık dosya | Senaryolar uygulanmış sahte PII | Scanner'a beslenir |
| `.truth.json` | Orijinal temiz değerler + nerede + nasıl kurtarılır | Scanner çıktısıyla karşılaştırılır |
| `manifest_*.json` | Senaryo listesi, dosya meta verileri, ground truth referansı | Raporlama |

---

## Dizin Yapısı

```
synthetic-data-generator/
├── CLAUDE.md                        ← BU DOSYA — her adımda oku
├── config/
│   ├── __init__.py
│   ├── settings.py                  # Yollar, sabitler, SENSITIVE_PATTERNS
│   └── complexity_catalog.py        # 25 senaryonun tanımları
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── data_primitives.py       # TC, IBAN, kredi kartı, API key üreticileri
│   │   ├── scenario_engine.py       # Senaryo seçimi + metin dönüşümleri
│   │   ├── ground_truth.py          # GroundTruthRecorder — TEMELDİR
│   │   └── manifest_writer.py       # ManifestWriter
│   ├── generators/
│   │   ├── __init__.py
│   │   ├── base_generator.py        # _record_and_get() — ALTIN KURAL
│   │   ├── text_generator.py        # .txt .csv .log
│   │   ├── structured_generator.py  # .json .xml .yaml
│   │   ├── office_generator.py      # .docx .xlsx .pdf
│   │   ├── code_generator.py        # .py .js .sql .env .ini
│   │   ├── image_generator.py       # .png .jpeg
│   │   ├── markup_generator.py      # .java .html .css .md
│   │   ├── data_generator.py        # .parquet .xls .odb
│   │   ├── presentation_generator.py # .pptx .ppt .msg .pub
│   │   ├── archive_generator.py     # .zip .rar .tar
│   │   ├── email_generator.py       # .eml
│   │   ├── cad_generator.py         # .dxf .dwg
│   │   └── ebook_generator.py       # .epub
│   └── validators/
│       ├── __init__.py
│       ├── output_validator.py
│       └── truth_comparator.py      # TruthComparator — scanner karşılaştırıcı
├── scripts/
│   ├── __init__.py
│   ├── generate.py                  # CLI: sdg-generate
│   ├── validate.py                  # CLI: sdg-validate
│   └── compare.py                   # CLI: sdg-compare
├── output/                          # .gitignore'da — commit'leme
│   ├── positive/
│   ├── negative/
│   ├── edge_cases/
│   └── manifests/
├── tests/
│   ├── __init__.py
│   ├── test_data_primitives.py
│   ├── test_scenario_engine.py
│   ├── test_generators.py
│   ├── test_ground_truth.py         # En kritik testler
│   └── test_manifest.py
├── docs/
│   ├── ground_truth_guide.md
│   ├── complexity_scenarios.md
│   └── scanner_output_format.json
├── requirements.txt
├── setup.py
└── .gitignore
```

---

## Kritik Kural: Record-Before-Transform

```
YANLIŞ ❌                          DOĞRU ✓
─────────────────────────────     ─────────────────────────────
tc = dp.tc_kimlik()               tc = dp.tc_kimlik()
noisy_tc = inject_noise(tc)       # Önce kaydet:
gt.record(..., noisy_tc)          gt.record(..., clean_value=tc, ...)
                                  # Sonra dönüştür:
                                  noisy_tc = inject_noise(tc)
```

`_record_and_get()` helper'ı bu kuralı zorlar.
**Bu kural bozulursa ground truth kirli veri içerir — tüm sistem anlamsız hale gelir.**

---

## 25 Karmaşıklık Senaryosu

### Kategori A — Metin

| ID  | Kod | ground_truth_impact |
|-----|-----|---------------------|
| A01 | concatenated | value_unchanged |
| A02 | noise_injection | value_reconstructed |
| A03 | line_break_split | value_reconstructed |
| A04 | whitespace_flood | value_unchanged |
| A05 | unicode_lookalike | value_normalized |
| A06 | reversed_segments | value_reordered |
| A07 | comment_embedding | value_unchanged |
| A08 | partial_masking | value_demasked |
| A09 | label_mismatch | value_unchanged |
| A10 | language_mix | value_unchanged |

### Kategori B — Yapısal

| ID  | Kod | ground_truth_impact |
|-----|-----|---------------------|
| B01 | deep_nesting | value_unchanged |
| B02 | key_obfuscation | value_unchanged |
| B03 | schema_violation | value_unchanged |
| B04 | multiformat_embed | value_decoded |
| B05 | repeated_headers | value_unchanged |
| B06 | column_shuffle | value_unchanged |
| B07 | data_fragmentation | value_unchanged |

### Kategori C — Encoding

| ID  | Kod | ground_truth_impact |
|-----|-----|---------------------|
| C01 | encoding_mismatch | value_normalized |
| C02 | base64_payload | value_decoded |
| C03 | hex_encoding | value_decoded |
| C04 | mixed_newlines | value_normalized |
| C05 | bom_injection | value_normalized |

### Kategori D — Boyut/Yoğunluk

| ID  | Kod | ground_truth_impact |
|-----|-----|---------------------|
| D01 | sparse_sensitive | value_unchanged |
| D02 | dense_sensitive | value_unchanged |
| D03 | giant_single_line | value_unchanged |
| D04 | empty_dominant | value_unchanged |

**ground_truth_impact değerleri:**
- `value_unchanged` — değer aynı, sadece bağlam değişti
- `value_reconstructed` — gürültü kaldırılarak kurtarılır (A02, A03)
- `value_normalized` — unicode/encoding normalize edilir (A05, C01-C05)
- `value_decoded` — base64/hex decode gerekir (C02, C03, B04)
- `value_demasked` — maskeli gösterim; ground truth tam değeri içerir (A08)
- `value_reordered` — segmentler ters; ground truth orijinal sırayı verir (A06)

---

## ground_truth.py Arayüzü

```python
class GroundTruthRecorder:
    def record(self, record_id, field_name, data_type, clean_value,
               location_hint, applied_scenarios=None,
               recovery_instruction="Direct match"):
        """Karmaşıklık uygulanmadan ÖNCE çağrılır."""

    def set_metadata(self, file_format, record_count, applied_scenarios): ...

    def write(self, output_path: Path) -> Path:
        """Pozitif dosyalar için. Döner: .truth.json yolu."""

    def write_negative(self, output_path, expected_findings,
                       expected_false_positives, file_category,
                       scanner_expectation, false_positive_traps=None) -> Path:
        """Negatif/edge-case dosyalar için. sensitive_values boş."""

    def clear(self):
        """Bir sonraki dosyadan önce çağrılır."""

def get_recovery_instruction(scenario_ids: list[str], data_type: str) -> str:
    """Senaryo listesinden kurtarma talimatı üretir."""
```

---

## .truth.json Yapısı (Pozitif Dosyalar)

```json
{
  "ground_truth_version": "1.0",
  "source_file": "musteri.csv",
  "generated_at": "2024-01-15T14:30:22",
  "metadata": {
    "file_format": "csv",
    "total_records": 25,
    "total_sensitive_values": 175,
    "applied_scenarios": ["A02", "B01"],
    "data_types_present": ["tc_kimlik", "kredi_karti", "iban", "email", "telefon"]
  },
  "how_to_use": "Compare scanner output against clean_value. location_hint shows where to look. recovery_instruction explains how to reverse complexity.",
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
    "tc_kimlik": { "count": 25, "all_values": ["12345678901", "..."] }
  }
}
```

---

## .truth.json Yapısı (Negatif Dosyalar)

```json
{
  "ground_truth_version": "1.0",
  "source_file": "clean_content.txt",
  "file_category": "negative",
  "expected_findings": 0,
  "expected_false_positives": 6,
  "metadata": { "total_sensitive_values": 0, "data_types_present": [] },
  "sensitive_values": [],
  "false_positive_traps": [
    {
      "trap_id": "TRAP-01",
      "trap_type": "tc_lookalike",
      "description": "11-digit numbers that FAIL TC checksum",
      "example_values": ["12345678900"],
      "why_it_might_fool_scanners": "Length and digit-only format matches TC",
      "correct_scanner_behavior": "reject — fails checksum validation"
    }
  ],
  "scanner_expectation": "Zero findings expected. Any finding is a false positive."
}
```

---

## manifest_*.json — Temel Yapı

```json
{
  "batch_id": "20240115_143022",
  "generated_at": "...",
  "total_files": 14,
  "ground_truth_summary": {
    "total_files_with_truth": 14,
    "total_sensitive_values_recorded": 1250
  },
  "files": [
    {
      "filename": "musteri.csv",
      "relative_path": "output/positive/musteri.csv",
      "ground_truth_path": "output/positive/musteri.csv.truth.json",
      "ground_truth_exists": true,
      "format": "csv",
      "size_bytes": 45231,
      "size_human": "44.2 KB",
      "record_count": 25,
      "category": "positive",
      "sensitive_data_types": ["tc_kimlik", "kredi_karti", "iban"],
      "complexity_scenarios": [
        { "id": "A02", "code": "noise_injection", "severity": "high" }
      ]
    }
  ]
}
```

---

## Scanner Karşılaştırma Arayüzü

```python
# Scanner çıktısı formatı (docs/scanner_output_format.json'a bakın):
{
  "scan_results": [
    {
      "file": "output/positive/musteri.csv",
      "findings": [
        { "type": "tc_kimlik", "value": "12345678901", "location": "row 3" }
      ]
    }
  ]
}

# Karşılaştırma:
comparator = TruthComparator(truth_dir=Path("output"))
result = comparator.compare(scanner_output)
# result["overall"]["precision"], ["recall"], ["f1_score"]
# result["by_scenario"]["A02"]["recall"]  ← A02 ne kadar zorlaştırdı?
```

---

## CLI Komutları

```bash
sdg-generate all --size small --seed 42 --verbose
sdg-generate file output/test.csv --format csv --records 20 --scenarios A02 B01
sdg-generate list-scenarios
sdg-validate output/
sdg-compare scanner_output.json --truth-dir output --format text
```

---

## Kurulum

```bash
pip install -r requirements.txt --break-system-packages
```

---

## Uygulama Adımları (Özet)

| Adım | Ne yapılır | Yeni bileşenler |
|------|-----------|-----------------|
| 1 | İskelet, requirements, settings | config/settings.py |
| 2 | Katalog, ground_truth.py, primitives | TEMEL KATMAN |
| 3 | TXT, CSV, LOG üreticileri | text_generator.py |
| 4 | JSON, XML, YAML üreticileri | structured_generator.py |
| 5 | DOCX, XLSX, PDF üreticileri | office_generator.py |
| 6 | PY, JS, SQL, ENV üreticileri | code_generator.py |
| 7 | Negatif + edge case dosyaları | negative_generator.py |
| 8 | CLI + karşılaştırma aracı | compare.py, truth_comparator.py |
| 9 | Testler (ground truth testleri kritik) | test_ground_truth.py |
| 10 | README, docs, son test | Dokümantasyon |

---

## Tamamlanan Adımları İzle

Her adım bittikten sonra bu tabloya işaret ekle:

| Adım | Durum | Test Sonucu |
|------|-------|-------------|
| 1 — İskelet | ☐ | — |
| 2 — Ground Truth Sistemi | ☐ | — |
| 3 — Metin Üreticileri | ☐ | — |
| 4 — Yapısal Üreticiler | ☐ | — |
| 5 — Office Üreticiler | ☐ | — |
| 6 — Kod Üreticileri | ☐ | — |
| 7 — Negatif Dosyalar | ☐ | — |
| 8 — CLI + Compare | ☐ | — |
| 9 — Testler | ☐ | — |
| 10 — Dokümantasyon | ☐ | — |
| 11 — 21 Yeni Format Ekleme | ☑ | png,jpeg,java,html,css,md,parquet,xls,odb,pptx,ppt,msg,pub,zip,rar,tar,eml,dxf,dwg,epub |
| 12 — Web Arayüzü (Flask + SocketIO) | ☑ | src/api/app.py, src/api/static/index.html, scripts/ui_server.py |

---

## Desteklenen Formatlar (Güncel — 35 format)

| Kategori | Formatlar |
|----------|-----------|
| text | txt, csv, log, md |
| code | py, js, java, html, css, sql, env, ini |
| data | json, xml, yaml, parquet, xls, xlsx, odb |
| office | docx, pdf, ppt, pptx, msg, pub |
| image | png, jpeg |
| archive | zip, rar, tar |
| email | eml |
| cad | dwg, dxf |
| ebook | epub |