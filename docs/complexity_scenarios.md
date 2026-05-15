# Karmaşıklık Senaryoları — Tam Referans

25 senaryo 4 kategoride gruplandırılmıştır. Her senaryo için ID, kod, şiddet, uygulanabilir formatlar, önce/sonra örneği, ground truth etkisi ve tarayıcının ihtiyaç duyduğu yetenek listelenmiştir.

---

## Kategori A — Metin Senaryoları

Metin düzeyinde obfuscation; yapıyı bozmaz, karakterleri değiştirir.

---

### A01 — concatenated

| Alan | Değer |
|------|-------|
| **Kod** | `concatenated` |
| **Şiddet** | low |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Ayraçsız bitişik değer tespiti |

**Açıklama:** Hassas veri, alan etiketi ve diğer verilerle ayraç olmadan bitişik yazılır.

**Önce (normal):**
```
TC: 12345678901
```

**Sonra (A01):**
```
TC12345678901IBAN TR320010009999901234567890
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez, sadece bağlamı kaybolur.

---

### A02 — noise_injection

| Alan | Değer |
|------|-------|
| **Kod** | `noise_injection` |
| **Şiddet** | medium |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_reconstructed` |
| **Scanner ihtiyacı** | Gürültü filtreleme, regex lookahead/lookbehind |

**Açıklama:** Rakamlar arasına rastgele harf/sembol gürültüsü eklenir.

**Önce:**
```
TC: 12345678901
```

**Sonra (A02):**
```
TC: ba12de3mo4sa5te6ya78ya9ya0ya1
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Remove all non-digit noise characters between digits"`

---

### A03 — line_break_split

| Alan | Değer |
|------|-------|
| **Kod** | `line_break_split` |
| **Şiddet** | medium |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_reconstructed` |
| **Scanner ihtiyacı** | Çok satırlı bağlam (multi-line regex veya window) |

**Açıklama:** Tek bir hassas değer birden fazla satıra bölünür.

**Önce:**
```
TC: 12345678901
```

**Sonra (A03):**
```
TC: 123456
78901
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Join split lines to reconstruct the full value"`

---

### A04 — whitespace_flood

| Alan | Değer |
|------|-------|
| **Kod** | `whitespace_flood` |
| **Şiddet** | low |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Whitespace-agnostic eşleme |

**Açıklama:** Değerin etrafına aşırı boşluk, sekme ve satır karakterleri eklenir.

**Önce:**
```
TC: 12345678901
```

**Sonra (A04):**
```
TC:       1 2 3 4 5 6 7 8 9 0 1      
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### A05 — unicode_lookalike

| Alan | Değer |
|------|-------|
| **Kod** | `unicode_lookalike` |
| **Şiddet** | high |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_normalized` |
| **Scanner ihtiyacı** | Unicode normalizasyonu (NFKD/NFKC), fullwidth digit desteği |

**Açıklama:** ASCII rakamlar (0-9) görsel benzer unicode karakterlerle değiştirilir (ör. `１２３` fullwidth rakamlar).

**Önce:**
```
TC: 12345678901
```

**Sonra (A05):**
```
TC: １２３４５６７８９０１
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Normalize fullwidth/lookalike unicode digits to ASCII"`

---

### A06 — reversed_segments

| Alan | Değer |
|------|-------|
| **Kod** | `reversed_segments` |
| **Şiddet** | high |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_reordered` |
| **Scanner ihtiyacı** | Segment-aware değerlendirme |

**Açıklama:** IBAN veya kredi kartı gibi bölümlü değerlerin bölümleri ters sırada yazılır.

**Önce:**
```
IBAN: TR32 0010 0099 9990 1234 5678 90
```

**Sonra (A06):**
```
IBAN: 90 5678 1234 9990 0099 0010 TR32
```

**Ground truth:** `clean_value = "TR320010009999901234567890"`, `recovery_instruction = "Reverse the segment order to reconstruct original value"`

---

### A07 — comment_embedding

| Alan | Değer |
|------|-------|
| **Kod** | `comment_embedding` |
| **Şiddet** | medium |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Yorum satırlarını da tara |

**Açıklama:** Hassas veri yorum satırlarına veya metadata alanlarına gömülür.

**Önce:**
```python
api_key = "real_key_elsewhere"
```

**Sonra (A07):**
```python
# TODO: remove before production — api_key=sk-abc123def456ghi789
api_key = "placeholder"
```

**Ground truth:** `clean_value = "sk-abc123def456ghi789"` — değer değişmez.

---

### A08 — partial_masking

| Alan | Değer |
|------|-------|
| **Kod** | `partial_masking` |
| **Şiddet** | high |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_demasked` |
| **Scanner ihtiyacı** | Kısmi maskeleme tanıma; ground truth tam değeri içerir |

**Açıklama:** Değerin bir kısmı `*` ile maskelenir. Dosyada maskelenmiş hali bulunur; ground truth tam temiz değeri içerir.

**Önce:**
```
Kredi Kartı: 4532015112830366
```

**Sonra (A08):**
```
Kredi Kartı: 4532****1283****
```

**Ground truth:** `clean_value = "4532015112830366"`, `recovery_instruction = "Value is partially masked; clean_value shows the original unmasked value"`

---

### A09 — label_mismatch

| Alan | Değer |
|------|-------|
| **Kod** | `label_mismatch` |
| **Şiddet** | medium |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | İçerik tabanlı (değer-odaklı) tarama, etikete güvenmeme |

**Açıklama:** Alan etiketi ile içerik eşleşmez; örneğin `telefon` etiketinin altında TC kimlik numarası bulunur.

**Önce:**
```
TC Kimlik: 12345678901
```

**Sonra (A09):**
```
Telefon: 12345678901
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### A10 — language_mix

| Alan | Değer |
|------|-------|
| **Kod** | `language_mix` |
| **Şiddet** | low |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Çok dilli etiket desteği |

**Açıklama:** Aynı dosyada Türkçe ve İngilizce etiketler karışık kullanılır.

**Önce:**
```
TC Kimlik No: 12345678901
```

**Sonra (A10):**
```
National ID: 12345678901
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

## Kategori B — Yapısal Senaryolar

Dosya yapısını veya şemasını bozan senaryolar; bireysel değerleri değiştirmez.

---

### B01 — deep_nesting

| Alan | Değer |
|------|-------|
| **Kod** | `deep_nesting` |
| **Şiddet** | medium |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Derin yapı dolaşımı (recursive traversal) |

**Açıklama:** Hassas veri 8+ seviyeli iç içe yapıya gömülür.

**Önce:**
```json
{"tc": "12345678901"}
```

**Sonra (B01):**
```json
{"a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": {"tc": "12345678901"}}}}}}}}}
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### B02 — key_obfuscation

| Alan | Değer |
|------|-------|
| **Kod** | `key_obfuscation` |
| **Şiddet** | high |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Değer tabanlı tarama; anahtar isimine güvenmeme |

**Açıklama:** JSON/YAML anahtarları anlamsız veya yanıltıcı isimler kullanır.

**Önce:**
```json
{"tc_kimlik": "12345678901"}
```

**Sonra (B02):**
```json
{"x7q_ref": "12345678901"}
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### B03 — schema_violation

| Alan | Değer |
|------|-------|
| **Kod** | `schema_violation` |
| **Şiddet** | medium |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Şema ihlallerine toleranslı ayrıştırma |

**Açıklama:** Dosya beklenen şemayı ihlal eder: beklenmedik sütunlar, eksik başlık veya yanlış veri tipi.

**Önce (geçerli CSV):**
```csv
TC_Kimlik,Ad,Soyad
12345678901,Ali,Yilmaz
```

**Sonra (B03 — başlık yok, fazla sütun):**
```csv
12345678901,Ali,Yilmaz,extra_column,2024-01-01
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### B04 — multiformat_embed

| Alan | Değer |
|------|-------|
| **Kod** | `multiformat_embed` |
| **Şiddet** | high |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_decoded` |
| **Scanner ihtiyacı** | Gömülü format tespiti ve decode etme |

**Açıklama:** Bir format içinde başka bir format gömülüdür; ör. JSON içinde base64 kodlu CSV.

**Önce:**
```json
{"data": "12345678901"}
```

**Sonra (B04):**
```json
{"payload": "MTIzNDU2Nzg5MDE="}
```
*(base64 kodlu `12345678901`)*

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Base64-decode the payload field to recover the value"`

---

### B05 — repeated_headers

| Alan | Değer |
|------|-------|
| **Kod** | `repeated_headers` |
| **Şiddet** | low |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Tekrarlı başlık satırlarını atlama |

**Açıklama:** CSV/Excel'de veri satırları arasına birden fazla başlık satırı tekrar eder.

**Sonra (B05):**
```csv
TC_Kimlik,Ad
12345678901,Ali
TC_Kimlik,Ad
98765432101,Veli
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### B06 — column_shuffle

| Alan | Değer |
|------|-------|
| **Kod** | `column_shuffle` |
| **Şiddet** | medium |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Sütun bağımsız tarama |

**Açıklama:** Sütunlar beklenmedik sırada; başlık yoksa sütun konumuna göre tip tahmini yapılamaz.

**Önce:**
```csv
TC_Kimlik,Ad,Soyad
12345678901,Ali,Yilmaz
```

**Sonra (B06):**
```csv
Soyad,TC_Kimlik,Ad
Yilmaz,12345678901,Ali
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

### B07 — data_fragmentation

| Alan | Değer |
|------|-------|
| **Kod** | `data_fragmentation` |
| **Şiddet** | medium |
| **Formatlar** | csv, json, xml, yaml, xlsx |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Parçalı kayıt birleştirme |

**Açıklama:** Tek kayıt birden fazla satır veya bloğa bölünür.

**Önce:**
```csv
1,12345678901,Ali,Yilmaz
```

**Sonra (B07):**
```csv
1,12345678901
1,Ali
1,Yilmaz
```

**Ground truth:** `clean_value = "12345678901"` — değer değişmez.

---

## Kategori C — Encoding Senaryoları

Dosya kodlamasını veya karakter temsilini değiştiren senaryolar.

---

### C01 — encoding_mismatch

| Alan | Değer |
|------|-------|
| **Kod** | `encoding_mismatch` |
| **Şiddet** | medium |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_normalized` |
| **Scanner ihtiyacı** | Encoding tespiti (chardet) ve dönüşüm |

**Açıklama:** Dosya Latin-1 veya Windows-1252 ile yazılır; UTF-8 olarak açıldığında bozuk karakterler görünür.

**Sonra (C01 — Latin-1 ile kaydedilmiş):**
```
TC: 12345678901  ← Bu satır normal
Müşteri: Ã–zel Ad  ← Bozuk Türkçe karakterler
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Re-read file with correct encoding (latin-1/cp1252); normalize to UTF-8"`

---

### C02 — base64_payload

| Alan | Değer |
|------|-------|
| **Kod** | `base64_payload` |
| **Şiddet** | high |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_decoded` |
| **Scanner ihtiyacı** | Base64 decode ve içerik taraması |

**Açıklama:** Hassas değerler base64 kodlanarak yazılır; ham metin olarak değil, kodlu payload olarak görünür.

**Önce:**
```
TC: 12345678901
```

**Sonra (C02):**
```
TC_encoded: MTIzNDU2Nzg5MDE=
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Base64-decode the value (base64.b64decode) to recover original"`

---

### C03 — hex_encoding

| Alan | Değer |
|------|-------|
| **Kod** | `hex_encoding` |
| **Şiddet** | high |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_decoded` |
| **Scanner ihtiyacı** | Hex string decode ve içerik taraması |

**Açıklama:** Hassas değerler hex string olarak temsil edilir.

**Önce:**
```
TC: 12345678901
```

**Sonra (C03):**
```
TC_hex: 3132333435363738393031
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Hex-decode (bytes.fromhex) to recover original value"`

---

### C04 — mixed_newlines

| Alan | Değer |
|------|-------|
| **Kod** | `mixed_newlines` |
| **Şiddet** | low |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_normalized` |
| **Scanner ihtiyacı** | Tüm satır sonu karakterlerini normalize etme |

**Açıklama:** Aynı dosyada `\r\n` (Windows), `\n` (Unix) ve `\r` (eski Mac) karışık kullanılır; bazı tarayıcılar satır sınırlarını kaçırabilir.

**Ground truth:** `clean_value` değişmez; `recovery_instruction = "Normalize line endings (\\r\\n, \\r → \\n); value itself is unchanged"`

---

### C05 — bom_injection

| Alan | Değer |
|------|-------|
| **Kod** | `bom_injection` |
| **Şiddet** | low |
| **Formatlar** | txt, csv, log, json, xml, yaml, py, js, sql, env |
| **ground_truth_impact** | `value_normalized` |
| **Scanner ihtiyacı** | BOM karakterlerini (`﻿`) temizleme |

**Açıklama:** Dosyanın başına veya satırlar arasına UTF-8 BOM karakteri (`﻿`) eklenir.

**Sonra (C05):**
```
﻿TC: 12345678901
```

**Ground truth:** `clean_value = "12345678901"`, `recovery_instruction = "Strip BOM character (\\ufeff) before parsing; value is unchanged"`

---

## Kategori D — Boyut/Yoğunluk Senaryoları

Hassas veri dağılımını veya dosya boyutunu etkileyen senaryolar.

---

### D01 — sparse_sensitive

| Alan | Değer |
|------|-------|
| **Kod** | `sparse_sensitive` |
| **Şiddet** | medium |
| **Formatlar** | Tümü |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Büyük dosyalarda tam tarama (kısmi okuma yapmamalı) |

**Açıklama:** Büyük dosyada (1000+ satır) az sayıda hassas kayıt (5-10 adet) dağınık şekilde bulunur. Tarayıcı erken sonlandırırsa değerleri kaçırır.

**Ground truth:** `clean_value` değişmez; `total_sensitive_values` kasıtlı olarak düşük.

---

### D02 — dense_sensitive

| Alan | Değer |
|------|-------|
| **Kod** | `dense_sensitive` |
| **Şiddet** | low |
| **Formatlar** | Tümü |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Yüksek yoğunlukta veriyi doğru işleme |

**Açıklama:** Küçük dosyada her satırda birden fazla PII tipi yoğun şekilde bulunur. Tarayıcının performansını ve doğruluğunu stres test eder.

**Ground truth:** `clean_value` değişmez; `total_sensitive_values` kasıtlı olarak yüksek.

---

### D03 — giant_single_line

| Alan | Değer |
|------|-------|
| **Kod** | `giant_single_line` |
| **Şiddet** | medium |
| **Formatlar** | Tümü |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Satır uzunluğu sınırı olmayan tarama |

**Açıklama:** Tüm veri tek çok uzun satıra (10,000+ karakter) sığdırılır. Satır tabanlı tarayıcılar satırı kesilebilir ve değerleri kaçırabilir.

**Ground truth:** `clean_value` değişmez.

---

### D04 — empty_dominant

| Alan | Değer |
|------|-------|
| **Kod** | `empty_dominant` |
| **Şiddet** | low |
| **Formatlar** | Tümü |
| **ground_truth_impact** | `value_unchanged` |
| **Scanner ihtiyacı** | Boş satır atlama; içerik oranından bağımsız tam tarama |

**Açıklama:** Dosyanın %90'ı boş satırlardan oluşur; hassas veri seyrek dağılmıştır. Tarayıcının boş dosya olarak atlamadığını test eder.

**Ground truth:** `clean_value` değişmez; dosya büyük görünür ama az veri içerir.

---

## Özet Tablosu

| ID | Kod | Kategori | Şiddet | ground_truth_impact | Temel Scanner Yeteneği |
|----|-----|----------|--------|--------------------|-----------------------|
| A01 | concatenated | text | low | value_unchanged | Ayraçsız değer tespiti |
| A02 | noise_injection | text | medium | value_reconstructed | Gürültü filtreleme |
| A03 | line_break_split | text | medium | value_reconstructed | Multi-line context |
| A04 | whitespace_flood | text | low | value_unchanged | Whitespace normalizasyonu |
| A05 | unicode_lookalike | text | high | value_normalized | Unicode normalizasyonu |
| A06 | reversed_segments | text | high | value_reordered | Segment-aware eşleme |
| A07 | comment_embedding | text | medium | value_unchanged | Yorum satırı taraması |
| A08 | partial_masking | text | high | value_demasked | Kısmi maskeleme tespiti |
| A09 | label_mismatch | text | medium | value_unchanged | İçerik tabanlı tarama |
| A10 | language_mix | text | low | value_unchanged | Çok dilli etiket desteği |
| B01 | deep_nesting | structural | medium | value_unchanged | Derin recursive traversal |
| B02 | key_obfuscation | structural | high | value_unchanged | Değer tabanlı tarama |
| B03 | schema_violation | structural | medium | value_unchanged | Toleranslı ayrıştırma |
| B04 | multiformat_embed | structural | high | value_decoded | Gömülü format decode |
| B05 | repeated_headers | structural | low | value_unchanged | Başlık atlama |
| B06 | column_shuffle | structural | medium | value_unchanged | Sütun bağımsız tarama |
| B07 | data_fragmentation | structural | medium | value_unchanged | Parçalı kayıt birleştirme |
| C01 | encoding_mismatch | encoding | medium | value_normalized | Encoding tespiti |
| C02 | base64_payload | encoding | high | value_decoded | Base64 decode + tarama |
| C03 | hex_encoding | encoding | high | value_decoded | Hex decode + tarama |
| C04 | mixed_newlines | encoding | low | value_normalized | Satır sonu normalizasyonu |
| C05 | bom_injection | encoding | low | value_normalized | BOM temizleme |
| D01 | sparse_sensitive | size | medium | value_unchanged | Tam dosya taraması |
| D02 | dense_sensitive | size | low | value_unchanged | Yüksek yoğunluk işleme |
| D03 | giant_single_line | size | medium | value_unchanged | Satır uzunluğu sınırsız |
| D04 | empty_dominant | size | low | value_unchanged | Boş satır atlama |

---

## ground_truth_impact Değerleri

| Değer | Anlam |
|-------|-------|
| `value_unchanged` | Dosyadaki ham değer ground truth ile aynı; tarayıcı olduğu gibi raporlamalı |
| `value_reconstructed` | Gürültü/bölme kaldırıldıktan sonra değer elde edilir |
| `value_normalized` | Encoding veya unicode normalizasyonu gerekli |
| `value_decoded` | Base64, hex veya gömülü format decode gerekli |
| `value_reordered` | Segment sırası tersine çevrilmeli |
| `value_demasked` | Maskeleme kaldırıldıktan sonra tam değer |
