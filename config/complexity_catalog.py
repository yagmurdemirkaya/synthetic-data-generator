from dataclasses import dataclass
from typing import List

_ALL_FORMATS = [
    "txt", "csv", "log", "json", "xml", "yaml", "docx", "xlsx", "pdf",
    "py", "js", "sql", "env", "ini",
    "png", "jpeg", "java", "html", "css", "md",
    "parquet", "xls", "ppt", "pptx", "msg", "pub",
    "zip", "rar", "tar", "eml", "dwg", "dxf", "epub", "odb",
]
_TEXT_FORMATS = [
    "txt", "csv", "log", "json", "xml", "yaml", "py", "js", "sql", "env",
    "java", "html", "md", "css",
]
_STRUCTURAL_FORMATS = [
    "csv", "json", "xml", "yaml", "xlsx",
    "parquet", "xls", "odb",
]
_ENCODING_FORMATS = [
    "txt", "csv", "log", "json", "xml", "yaml", "py", "js", "sql", "env",
    "java", "html", "md", "eml", "dxf",
]

COMPLEXITY_CATALOG = {
    "A01": {
        "id": "A01", "code": "concatenated", "category": "text",
        "name": "Bitişik Yazım",
        "description": "Hassas veri ayraç olmadan bitişik yazılır",
        "applicable_formats": _TEXT_FORMATS,
        "severity": "low",
        "ground_truth_impact": "value_unchanged",
    },
    "A02": {
        "id": "A02", "code": "noise_injection", "category": "text",
        "name": "Gürültü Enjeksiyonu",
        "description": "Rakamlar arasına rastgele gürültü karakterleri eklenir",
        "applicable_formats": _TEXT_FORMATS + ["docx", "xlsx", "parquet", "xls", "msg", "eml", "dxf", "odb"],
        "severity": "medium",
        "ground_truth_impact": "value_reconstructed",
    },
    "A03": {
        "id": "A03", "code": "line_break_split", "category": "text",
        "name": "Satır Sonu Bölme",
        "description": "Tek bir hassas değer birden fazla satıra bölünür",
        "applicable_formats": _TEXT_FORMATS + ["docx"],
        "severity": "medium",
        "ground_truth_impact": "value_reconstructed",
    },
    "A04": {
        "id": "A04", "code": "whitespace_flood", "category": "text",
        "name": "Boşluk Taşması",
        "description": "Verinin etrafına aşırı boşluk ve sekme karakteri eklenir",
        "applicable_formats": _TEXT_FORMATS + ["docx"],
        "severity": "low",
        "ground_truth_impact": "value_unchanged",
    },
    "A05": {
        "id": "A05", "code": "unicode_lookalike", "category": "text",
        "name": "Unicode Benzer Karakter",
        "description": "ASCII rakamlar görsel benzer unicode karakterlerle değiştirilir",
        "applicable_formats": _TEXT_FORMATS + ["docx", "xlsx", "parquet", "xls", "odb"],
        "severity": "high",
        "ground_truth_impact": "value_normalized",
    },
    "A06": {
        "id": "A06", "code": "reversed_segments", "category": "text",
        "name": "Bölüm Ters Sırası",
        "description": "Hassas verinin bölümleri ters sırada yazılır",
        "applicable_formats": _TEXT_FORMATS,
        "severity": "high",
        "ground_truth_impact": "value_reordered",
    },
    "A07": {
        "id": "A07", "code": "comment_embedding", "category": "text",
        "name": "Yorum İçine Gömme",
        "description": "Hassas veri yorum satırlarına gömülür",
        "applicable_formats": _TEXT_FORMATS + [
            "docx", "pdf", "msg", "eml", "dxf", "epub", "pptx", "ppt", "pub",
        ],
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "A08": {
        "id": "A08", "code": "partial_masking", "category": "text",
        "name": "Kısmi Maskeleme",
        "description": "Değerin bir kısmı yıldız karakteriyle maskelenir",
        "applicable_formats": _TEXT_FORMATS + [
            "docx", "pdf", "png", "jpeg", "pptx", "ppt", "pub", "epub",
        ],
        "severity": "high",
        "ground_truth_impact": "value_demasked",
    },
    "A09": {
        "id": "A09", "code": "label_mismatch", "category": "text",
        "name": "Etiket Uyuşmazlığı",
        "description": "Alan etiketi içerikle eşleşmez",
        "applicable_formats": _TEXT_FORMATS + [
            "docx", "xlsx", "pdf", "parquet", "xls", "pptx", "ppt", "msg", "pub",
            "eml", "dwg", "dxf", "epub", "odb",
        ],
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "A10": {
        "id": "A10", "code": "language_mix", "category": "text",
        "name": "Dil Karışımı",
        "description": "Türkçe ve İngilizce etiketler aynı dosyada karışık kullanılır",
        "applicable_formats": _TEXT_FORMATS + [
            "docx", "xlsx", "pdf", "xls", "pptx", "ppt", "msg", "pub", "eml", "epub",
        ],
        "severity": "low",
        "ground_truth_impact": "value_unchanged",
    },
    "B01": {
        "id": "B01", "code": "deep_nesting", "category": "structural",
        "name": "Derin Yuvalama",
        "description": "Hassas veri 8+ seviyeli iç içe yapıya gömülür",
        "applicable_formats": _STRUCTURAL_FORMATS + ["odb"],
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "B02": {
        "id": "B02", "code": "key_obfuscation", "category": "structural",
        "name": "Anahtar Gizleme",
        "description": "JSON/YAML anahtarları anlamsız veya yanıltıcı isimler kullanır",
        "applicable_formats": _STRUCTURAL_FORMATS + ["odb"],
        "severity": "high",
        "ground_truth_impact": "value_unchanged",
    },
    "B03": {
        "id": "B03", "code": "schema_violation", "category": "structural",
        "name": "Şema İhlali",
        "description": "Dosya beklenen şemayı ihlal eder: beklenmedik sütunlar veya eksik başlık",
        "applicable_formats": _STRUCTURAL_FORMATS,
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "B04": {
        "id": "B04", "code": "multiformat_embed", "category": "structural",
        "name": "Çoklu Format Gömme",
        "description": "Bir format içinde başka bir format gömülüdür",
        "applicable_formats": _STRUCTURAL_FORMATS + ["java", "html", "zip", "rar", "tar"],
        "severity": "high",
        "ground_truth_impact": "value_decoded",
    },
    "B05": {
        "id": "B05", "code": "repeated_headers", "category": "structural",
        "name": "Tekrarlı Başlık",
        "description": "CSV/Excel'de veri satırları arasına birden fazla başlık satırı tekrar eder",
        "applicable_formats": _STRUCTURAL_FORMATS + ["xls"],
        "severity": "low",
        "ground_truth_impact": "value_unchanged",
    },
    "B06": {
        "id": "B06", "code": "column_shuffle", "category": "structural",
        "name": "Sütun Karıştırma",
        "description": "Sütunlar beklenmedik sırada veya sütun isimleri eksiktir",
        "applicable_formats": _STRUCTURAL_FORMATS + ["parquet", "xls", "odb"],
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "B07": {
        "id": "B07", "code": "data_fragmentation", "category": "structural",
        "name": "Veri Parçalama",
        "description": "Tek kayıt birden fazla satır veya bloğa bölünür",
        "applicable_formats": _STRUCTURAL_FORMATS + ["docx", "parquet", "xls", "odb"],
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "C01": {
        "id": "C01", "code": "encoding_mismatch", "category": "encoding",
        "name": "Kodlama Uyuşmazlığı",
        "description": "Dosya farklı bir encoding ile yazılıp farklı encoding'de açılır",
        "applicable_formats": _ENCODING_FORMATS,
        "severity": "medium",
        "ground_truth_impact": "value_normalized",
    },
    "C02": {
        "id": "C02", "code": "base64_payload", "category": "encoding",
        "name": "Base64 Yükü",
        "description": "Hassas değerler base64 kodlanarak yazılır",
        "applicable_formats": _ENCODING_FORMATS,
        "severity": "high",
        "ground_truth_impact": "value_decoded",
    },
    "C03": {
        "id": "C03", "code": "hex_encoding", "category": "encoding",
        "name": "Hex Kodlama",
        "description": "Hassas değerler hex string olarak temsil edilir",
        "applicable_formats": _ENCODING_FORMATS,
        "severity": "high",
        "ground_truth_impact": "value_decoded",
    },
    "C04": {
        "id": "C04", "code": "mixed_newlines", "category": "encoding",
        "name": "Karışık Satır Sonu",
        "description": "Aynı dosyada karışık satır sonu karakterleri kullanılır",
        "applicable_formats": _ENCODING_FORMATS,
        "severity": "low",
        "ground_truth_impact": "value_normalized",
    },
    "C05": {
        "id": "C05", "code": "bom_injection", "category": "encoding",
        "name": "BOM Enjeksiyonu",
        "description": "Dosyanın başına veya ortasına BOM karakteri eklenir",
        "applicable_formats": _ENCODING_FORMATS,
        "severity": "low",
        "ground_truth_impact": "value_normalized",
    },
    "D01": {
        "id": "D01", "code": "sparse_sensitive", "category": "size",
        "name": "Seyrek Dağıtım",
        "description": "Büyük dosyada az sayıda hassas kayıt dağınık şekilde bulunur",
        "applicable_formats": _ALL_FORMATS,
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "D02": {
        "id": "D02", "code": "dense_sensitive", "category": "size",
        "name": "Yoğun Dağıtım",
        "description": "Küçük dosyada her satırda yoğun PII verisi bulunur",
        "applicable_formats": _ALL_FORMATS,
        "severity": "low",
        "ground_truth_impact": "value_unchanged",
    },
    "D03": {
        "id": "D03", "code": "giant_single_line", "category": "size",
        "name": "Dev Tek Satır",
        "description": "Tüm veri tek çok uzun satırda bulunur",
        "applicable_formats": _ALL_FORMATS,
        "severity": "medium",
        "ground_truth_impact": "value_unchanged",
    },
    "D04": {
        "id": "D04", "code": "empty_dominant", "category": "size",
        "name": "Boş Satır Baskın",
        "description": "Dosyanın %90'ı boş satırlardan oluşur; hassas veri seyrek dağılmıştır",
        "applicable_formats": _ALL_FORMATS,
        "severity": "low",
        "ground_truth_impact": "value_unchanged",
    },
}


# Backward-compatible aliases used by existing generators
@dataclass(frozen=True)
class ComplexityScenario:
    id: str
    code: str
    category: str
    description: str


SCENARIOS: List[ComplexityScenario] = [
    ComplexityScenario(v["id"], v["code"], v["id"][0], v["description"])
    for v in COMPLEXITY_CATALOG.values()
]

SCENARIO_MAP = {s.id: s for s in SCENARIOS}
SCENARIO_BY_CODE = {s.code: s for s in SCENARIOS}
