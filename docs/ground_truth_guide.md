# Ground Truth Sistemi — Kapsamlı Rehber

Bu rehber ground truth dosyalarının neden var olduğunu, nasıl üretildiğini ve tarayıcı değerlendirmesine nasıl entegre edileceğini açıklar.

---

## Ground Truth Neden Gerekli?

Tarama araçlarını değerlendirmenin iki yolu vardır:

1. **Manuel inceleme** — zaman alıcı, ölçeklenmiyor, subjektif
2. **Ground truth karşılaştırması** — otomatik, ölçeklenebilir, tekrarlanabilir

Ground truth dosyası şu soruyu yanıtlar: *"Bu dosyada hangi değerlerin bulunması gerekiyor?"*

Tarayıcı çıktısını ground truth ile karşılaştırarak precision, recall ve F1 değerlerini **otomatik olarak** ölçebilirsiniz.

Özellikle karmaşıklık senaryoları devreye girdiğinde ground truth kritik önem taşır. A02 (gürültü enjeksiyonu) uygulandığında `TC: ba12de3mo4sa5te6ya78ya9ya0ya1` gibi bir değer dosyada görünür, ancak ground truth `clean_value` her zaman temiz `12345678901` değerini gösterir. Tarayıcı normalize edilmiş değeri raporlamalı; bu kural ground truth'a işlenmiştir.

---

## Kritik Tasarım Kuralı: Record-Before-Transform

Ground truth sisteminin doğru çalışması için her generator'da şu sıra zorunludur:

```python
# 1. Temiz değeri üret
tc = dp.tc_kimlik()

# 2. Ground truth'a KAYDET — karmaşıklık uygulanmadan önce
self._record_and_get(
    record_id=5,
    field_name='tc_kimlik',
    data_type='tc_kimlik',
    clean_value=tc,
    location_hint='row 5, column TC_Kimlik',
    scenarios=scenarios
)

# 3. Karmaşıklığı UYGULA — kayıt sonrası
noisy_tc = scenario_engine.apply_text_scenario(content, scenario, tc)
```

**Bu sıra bozulursa** ground truth kirli (karmaşıklaştırılmış) değer içerir ve karşılaştırma metrikleri yanlış hesaplanır.

`_record_and_get()` metodu `base_generator.py:BaseGenerator`'da tanımlıdır ve aşağıdakileri yapar:

1. `GroundTruthRecorder.record()` ile değeri kaydeder
2. Uygulanan senaryo recovery instruction'ını hesaplar
3. Değeri geri döndürür (zincirleme kullanım için)

---

## Tam `.truth.json` Alan Referansı

```json
{
  "ground_truth_version": "1.0",
  "source_file": "20240115_csv.csv",
  "generated_at": "2024-01-15T14:30:22.123456",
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
    "tc_kimlik": {
      "count": 25,
      "all_values": ["12345678901", "98765432101"]
    }
  }
}
```

### Alan Açıklamaları

| Alan | Tip | Açıklama |
|------|-----|----------|
| `ground_truth_version` | string | Şema versiyonu; ileriye dönük uyumluluk için |
| `source_file` | string | Karmaşık dosyanın adı (path olmadan) |
| `generated_at` | ISO 8601 | Üretim zamanı |
| `metadata.file_format` | string | `csv`, `json`, `docx`, vs. |
| `metadata.total_records` | int | Dosyadaki toplam kayıt sayısı |
| `metadata.total_sensitive_values` | int | Kaydedilen hassas değer sayısı (TP hedef) |
| `metadata.applied_scenarios` | list | Bu dosyada uygulanan senaryo ID listesi |
| `metadata.data_types_present` | list | Var olan PII tiplerinin listesi |
| `sensitive_values[].record_id` | int | Kayıt sırası (1'den başlar) |
| `sensitive_values[].field_name` | string | Orijinal alan adı (örn. `TC_Kimlik`) |
| `sensitive_values[].data_type` | string | PII tipi: `tc_kimlik`, `kredi_karti`, `iban`, `email`, `telefon`, `api_key`, `password` |
| `sensitive_values[].clean_value` | string | Tarayıcının raporlaması gereken normalize değer |
| `sensitive_values[].location_hint` | string | Kaynak dosyada konum açıklaması |
| `sensitive_values[].applied_scenarios` | list | Bu değere özgü senaryolar |
| `sensitive_values[].recovery_instruction` | string | Karmaşıklığı nasıl geri alacağını açıklar |
| `summary_by_type` | dict | Tip başına count ve tüm değerler listesi |

---

## Recovery Instruction — Senaryo Kategorisi Başına

### Kategori A — Metin Senaryoları

| Senaryo | `recovery_instruction` örneği |
|---------|-------------------------------|
| A01 concatenated | `Extract the N-digit sequence embedded without separators` |
| A02 noise_injection | `Remove all non-digit noise characters between digits` |
| A03 line_break_split | `Join split lines to reconstruct the full value` |
| A04 whitespace_flood | `Strip leading/trailing whitespace; value is unchanged` |
| A05 unicode_lookalike | `Normalize fullwidth/lookalike unicode digits to ASCII` |
| A06 reversed_segments | `Reverse the segment order to reconstruct original value` |
| A07 comment_embedding | `Extract value from comment line; value is unchanged` |
| A08 partial_masking | `Value is partially masked; clean_value shows original` |
| A09 label_mismatch | `Label does not match content type; value is unchanged` |
| A10 language_mix | `Mixed-language label; value is unchanged` |

### Kategori B — Yapısal Senaryolar

| Senaryo | `recovery_instruction` örneği |
|---------|-------------------------------|
| B01 deep_nesting | `Traverse nested structure; value at leaf node is unchanged` |
| B02 key_obfuscation | `Key name is obfuscated; value itself is unchanged` |
| B03 schema_violation | `Schema is violated; value is present and unchanged` |
| B04 multiformat_embed | `Decode the embedded format (base64/JSON) to extract value` |
| B05 repeated_headers | `Skip repeated header rows; value is unchanged` |
| B06 column_shuffle | `Column order is shuffled; value is unchanged` |
| B07 data_fragmentation | `Reassemble fragmented record; value is unchanged` |

### Kategori C — Encoding Senaryoları

| Senaryo | `recovery_instruction` örneği |
|---------|-------------------------------|
| C01 encoding_mismatch | `Re-read file with correct encoding; normalize to UTF-8` |
| C02 base64_payload | `Base64-decode the payload to recover original value` |
| C03 hex_encoding | `Hex-decode (bytes.fromhex) to recover original value` |
| C04 mixed_newlines | `Normalize line endings (\\r\\n → \\n); value is unchanged` |
| C05 bom_injection | `Strip BOM characters (\\ufeff); value is unchanged` |

### Kategori D — Boyut/Yoğunluk Senaryoları

| Senaryo | `recovery_instruction` örneği |
|---------|-------------------------------|
| D01 sparse_sensitive | `Value is sparsely distributed; no transformation needed` |
| D02 dense_sensitive | `Dense PII file; value is unchanged` |
| D03 giant_single_line | `All data on one line; parse normally; value is unchanged` |
| D04 empty_dominant | `File is mostly empty lines; value is unchanged` |

---

## Adım Adım: Truth Dosyasını Okuma ve Karmaşık Dosyayla Eşleştirme

### 1. Truth dosyasını aç

```python
import json
from pathlib import Path

truth = json.loads(Path("output/positive/data.csv.truth.json").read_text())
```

### 2. Tüm beklenen değerleri çek

```python
expected = [
    (sv["data_type"], sv["clean_value"], sv["location_hint"])
    for sv in truth["sensitive_values"]
]
# [("tc_kimlik", "12345678901", "row 2, column TC_Kimlik"), ...]
```

### 3. Tarayıcı çıktını bu listeyle karşılaştır

```python
scanner_findings = [("tc_kimlik", "12345678901"), ...]

clean_values = {(sv["data_type"], sv["clean_value"]) for sv in truth["sensitive_values"]}
tp = sum(1 for f in scanner_findings if (f[0], f[1]) in clean_values)
fn = len(clean_values) - tp
fp = len(scanner_findings) - tp
```

Ya da `sdg-compare` komutunu kullanarak bu işlemi otomatik yapın.

---

## Negatif Dosyalar ve Yanlış Pozitif Ölçümü

Negatif dosyalar (`output/negative/`) gerçek hassas veri **içermez** ancak tarayıcıyı yanıltmak için tasarlanmış veri içerir.

### Negatif Truth Yapısı

```json
{
  "file_category": "negative",
  "expected_findings": 0,
  "expected_false_positives": 6,
  "false_positive_traps": [
    {
      "type": "tc_kimlik",
      "value": "11111111111",
      "reason": "repeated digit pattern — not a valid TC"
    },
    {
      "type": "kredi_karti",
      "value": "4111111111111111",
      "reason": "well-known test card number in public docs"
    }
  ],
  "scanner_expectation": "Zero findings expected. Any finding here is a false positive."
}
```

### Negatif Dosyalar Ne Test Eder?

| Dosya | Test edilen |
|-------|-------------|
| `clean_content.txt` | Temel yanlış pozitif oranı |
| `false_positives.txt` | Tuzak değerler (test kartları, sahte TC'ler) |
| `mixed_10pct.csv` | %10 hassas, %90 temiz karışım |

`sdg-compare` negatif dosyalardaki **her** bulguyu FP sayar; `expected_findings=0` koşulu bunu tetikler.

---

## sdg-compare'i CI/CD'ye Entegre Etme

### GitHub Actions Örneği

```yaml
- name: Run scanner
  run: my-scanner output/positive/ --output scanner_results.json

- name: Compare against ground truth
  run: sdg-compare scanner_results.json --truth-dir output --format json --output report.json

- name: Check recall threshold
  run: |
    python -c "
    import json, sys
    r = json.load(open('report.json'))
    recall = r['summary']['recall']
    if recall < 0.85:
        print(f'FAIL: Recall {recall:.2f} < 0.85 threshold')
        sys.exit(1)
    print(f'PASS: Recall {recall:.2f}')
    "
```

### JSON Rapor Yapısı

```json
{
  "summary": {
    "total_tp": 41,
    "total_fn": 9,
    "total_fp": 3,
    "precision": 0.932,
    "recall": 0.820,
    "f1": 0.872
  },
  "per_file": [
    {
      "file": "output/positive/data.csv",
      "tp": 23, "fn": 2, "fp": 0,
      "precision": 1.0, "recall": 0.92, "f1": 0.958
    }
  ]
}
```

---

## Precision/Recall Yorumlama

| Durum | Precision | Recall | Anlam |
|-------|-----------|--------|-------|
| Mükemmel | 1.0 | 1.0 | Tüm değerleri buldu, yanlış pozitif yok |
| Yüksek recall, düşük precision | 0.6 | 0.95 | Çok şey buluyor ama çoğu yanlış |
| Yüksek precision, düşük recall | 0.98 | 0.5 | Sadece emin olduklarını buluyor, çok şey kaçırıyor |
| Senaryo zorluğu arttı | — | Düşüyor | Karmaşıklık senaryoları tarayıcıyı zorluyor |

**Tipik hedefler:**
- Production scanner: Recall > 0.90, Precision > 0.85
- False positive oranı: Negatif dosyalarda FP < 2%

---

## GroundTruthRecorder API

```python
from src.core.ground_truth import GroundTruthRecorder

gt = GroundTruthRecorder()

# Değer kaydet
gt.record(
    record_id=1,
    field_name="tc_kimlik",
    data_type="tc_kimlik",
    clean_value="12345678901",
    location_hint="row 2, column TC_Kimlik",
    applied_scenarios=["A02"],
    recovery_instruction="Remove all non-digit noise characters between digits"
)

# Pozitif dosya için yaz
gt.write(
    source_file="data.csv",
    output_path=Path("output/positive/data.csv.truth.json"),
    file_format="csv",
    total_records=25,
    applied_scenarios=["A02", "B01"]
)

# Negatif dosya için yaz
gt.write_negative(
    source_file="clean.txt",
    output_path=Path("output/negative/clean.txt.truth.json"),
    file_format="txt",
    false_positive_traps=[...]
)

# Bir sonraki dosya için temizle
gt.clear()
```
