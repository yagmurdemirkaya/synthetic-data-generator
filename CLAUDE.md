# CLAUDE.md — Synthetic Data Generator Project

> Bu dosyayı her oturumun başında oku. /clear sonrası context sıfırlanır, bu dosya projeyi yeniden anlamana yardımcı olur.

---

## Proje Amacı

Hassas veri tarama araçlarını test etmek için karmaşık sentetik veri üreten Python projesi.
Her üretim işlemi **3 çıktı** üretir:

1. **Karmaşık dosya** — Sentetik hassas veri, karmaşıklık senaryoları uygulanmış halde
2. **Manifesto** — Hangi senaryoların uygulandığı, batch bilgisi (`output/manifests/`)
3. **Ground truth** — Karmaşıklık ayıklandığında bulunması gereken temiz veri (`.truth.json`)

```
output/
├── positive/
│   ├── musteri_listesi_A02_B01.csv             ← (1) Karmaşık veri
│   └── musteri_listesi_A02_B01.csv.truth.json  ← (3) Temiz referans
└── manifests/
    └── manifest_20240115_143022.json            ← (2) Senaryo kayıtları
```

---

## Kritik Tasarım Kuralı: Record-Before-Transform

**Her generator'da şu sıra ZORUNLU:**

```python
# 1. Temiz değeri üret
tc = dp.tc_kimlik()

# 2. Ground truth'a KAYDET (karmaşıklık öncesi)
self._record_and_get(record_id, 'tc_kimlik', 'tc_kimlik', tc,
                     'row 5, column TC_Kimlik', scenarios)

# 3. Karmaşıklığı UYGULA (kayıt sonrası)
noisy_tc = scenario_engine.apply_text_scenario(content, scenario, tc)
```

Bu kural bozulursa ground truth kirli veri içerir.

---

## Proje Yapısı

```
synthetic-data-generator/
├── CLAUDE.md                        ← BU DOSYA — her oturumda oku
├── config/
│   ├── settings.py                  ← OUTPUT_DIR, GROUND_TRUTH_SUFFIX, SENSITIVE_PATTERNS
│   └── complexity_catalog.py        ← 25 senaryonun tanımları
├── src/
│   ├── core/
│   │   ├── ground_truth.py          ← GroundTruthRecorder, get_recovery_instruction()
│   │   ├── scenario_engine.py       ← ScenarioEngine: senaryo seçimi ve uygulama
│   │   ├── manifest_writer.py       ← ManifestWriter: ground_truth_path dahil
│   │   └── data_primitives.py       ← TC, IBAN, kredi kartı, API key üreticileri
│   ├── generators/
│   │   ├── base_generator.py        ← _record_and_get(), _apply_text_scenarios()
│   │   ├── text_generator.py        ← TXT, CSV, LOG
│   │   ├── structured_generator.py  ← JSON, XML, YAML
│   │   ├── office_generator.py      ← DOCX, XLSX, PDF
│   │   └── code_generator.py        ← PY, JS, SQL, ENV, INI
│   └── validators/
│       ├── output_validator.py
│       └── truth_comparator.py      ← Scanner çıktısı vs ground truth karşılaştırma
├── scripts/
│   ├── generate.py                  ← CLI: sdg-generate
│   ├── validate.py                  ← CLI: sdg-validate
│   └── compare.py                   ← CLI: sdg-compare (YENİ)
├── output/                          ← .gitignore'da
│   ├── positive/                    ← .csv + .csv.truth.json çiftleri
│   ├── negative/                    ← temiz dosyalar + truth (expected_findings=0)
│   ├── edge_cases/
│   └── manifests/
└── tests/
    ├── test_data_primitives.py
    ├── test_scenario_engine.py
    ├── test_generators.py
    ├── test_ground_truth.py         ← EN KRİTİK TESTLER
    └── test_manifest.py
```

---

## 25 Karmaşıklık Senaryosu

### Kategori A — Metin

| ID  | Kod                | ground_truth_impact   | Açıklama |
|-----|--------------------|-----------------------|----------|
| A01 | concatenated       | value_unchanged       | Ayraçsız bitişik yazım |
| A02 | noise_injection    | value_reconstructed   | Değerler arasına gürültü eklenir |
| A03 | line_break_split   | value_reconstructed   | Veri satırlara bölünür |
| A04 | whitespace_flood   | value_unchanged       | Aşırı boşluk |
| A05 | unicode_lookalike  | value_normalized      | Görsel benzer unicode |
| A06 | reversed_segments  | value_reordered       | Bölümler ters sırada |
| A07 | comment_embedding  | value_unchanged       | Yorum satırlarına gömülü |
| A08 | partial_masking    | value_demasked        | Kısmi maskeleme (* ile) |
| A09 | label_mismatch     | value_unchanged       | Etiket-içerik uyuşmazlığı |
| A10 | language_mix       | value_unchanged       | TR/EN etiket karışımı |

### Kategori B — Yapısal

| ID  | Kod                | ground_truth_impact   | Açıklama |
|-----|--------------------|-----------------------|----------|
| B01 | deep_nesting       | value_unchanged       | 8+ iç içe yapı |
| B02 | key_obfuscation    | value_unchanged       | Anlamsız anahtar isimleri |
| B03 | schema_violation   | value_unchanged       | Şema ihlali |
| B04 | multiformat_embed  | value_decoded         | Format içinde format |
| B05 | repeated_headers   | value_unchanged       | Tekrar eden header |
| B06 | column_shuffle     | value_unchanged       | Sütun karıştırma |
| B07 | data_fragmentation | value_unchanged       | Kayıt parçalama |

### Kategori C — Encoding

| ID  | Kod                | ground_truth_impact   | Açıklama |
|-----|--------------------|-----------------------|----------|
| C01 | encoding_mismatch  | value_normalized      | Encoding uyuşmazlığı |
| C02 | base64_payload     | value_decoded         | Base64 kodlama |
| C03 | hex_encoding       | value_decoded         | Hex kodlama |
| C04 | mixed_newlines     | value_normalized      | Karışık satır sonu |
| C05 | bom_injection      | value_normalized      | BOM karakteri |

### Kategori D — Boyut/Yoğunluk

| ID  | Kod                | ground_truth_impact   | Açıklama |
|-----|--------------------|-----------------------|----------|
| D01 | sparse_sensitive   | value_unchanged       | Seyrek dağıtım |
| D02 | dense_sensitive    | value_unchanged       | Yoğun dağıtım |
| D03 | giant_single_line  | value_unchanged       | Tek devasa satır |
| D04 | empty_dominant     | value_unchanged       | %90 boş satır |

---

## Ground Truth Dosyası Yapısı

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
  "how_to_use": "Compare your scanner output against clean_value for each entry. location_hint shows where in the source file each value originates. recovery_instruction explains how to reverse the complexity.",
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
    "tc_kimlik": {"count": 25, "all_values": ["12345678901", "..."]}
  }
}
```

**Negatif dosyalar** için ek alanlar:
```json
{
  "file_category": "negative",
  "expected_findings": 0,
  "expected_false_positives": 6,
  "false_positive_traps": [...],
  "scanner_expectation": "Zero findings expected."
}
```

---

## Scanner Karşılaştırma (sdg-compare)

Scanner çıktı formatı (`docs/scanner_output_format.json`):
```json
{
  "scan_results": [
    {
      "file": "output/positive/data.csv",
      "findings": [
        {"type": "tc_kimlik", "value": "12345678901", "location": "row 3"}
      ]
    }
  ]
}
```

Karşılaştırma metrikleri:
- **TP**: Scanner bulgusu ground truth ile eşleşiyor
- **FN**: Ground truth'ta var ama scanner bulamadı
- **FP**: Scanner buldu ama ground truth'ta yok
- **Precision** = TP / (TP + FP)
- **Recall** = TP / (TP + FN)
- **F1** = 2 * P * R / (P + R)

---

## CLI Komutları

```bash
sdg-generate all --size small --seed 42 --verbose
sdg-generate all --target-size 10mb --verbose
sdg-generate file output/test.csv --format csv --records 25 --scenarios A02 B01
sdg-generate file output/test.csv --format csv --target-size 100mb
sdg-generate list-scenarios
sdg-validate output/
sdg-compare scanner_output.json --truth-dir output --format text
```

---

## Tamamlanan Adımlar

Aşağıdaki kutuları doldur:

- [x] ADIM 1 — Proje iskeleti ve konfigürasyon
- [x] ADIM 2 — Ground truth sistemi ve altyapı katmanı
- [x] ADIM 3 — Metin tabanlı üreticiler (TXT, CSV, LOG)
- [x] ADIM 4 — Yapılandırılmış veri üreticileri (JSON, XML, YAML)
- [x] ADIM 5 — Office üreticileri (DOCX, XLSX, PDF)
- [x] ADIM 6 — Kod/config üreticileri (PY, JS, SQL, ENV)
- [x] ADIM 7 — Negatif ve sınır dosyaları
- [x] ADIM 8 — CLI ve karşılaştırma aracı
- [x] ADIM 9 — Testler
- [x] ADIM 10 — Dokümantasyon ve son test
- [x] EK — `--target-size` seçeneği (10mb/100mb/1gb); `SizeEstimator` + içerik tekrarlama ile boyut hedefi

---

## Bağımlılıklar

```
faker==24.0.0
pandas==2.2.0
openpyxl==3.1.2
python-docx==1.1.0
reportlab==4.1.0
pyyaml==6.0.1
click==8.1.7
colorama==0.4.6
tqdm==4.66.2
lxml==5.1.0
chardet==5.2.0
python-dotenv==1.0.1
tabulate==0.9.0
```

---

## Önemli Notlar

- `output/` dizini `.gitignore`'da — commit'leme
- `gt.clear()` her dosya üretimi arasında çağrılmalı
- Ground truth suffix: `.truth.json` (settings.GROUND_TRUTH_SUFFIX)
- Negatif dosyalar için `write_negative()`, pozitif için `write()` kullanılır
- Manifesto her `add_file_entry()` çağrısında `ground_truth_path` alır