from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = BASE_DIR / "output"
COMPLEX_DIR = OUTPUT_DIR / "complex"
CLEAN_DIR = OUTPUT_DIR / "clean"
MANIFESTS_DIR = OUTPUT_DIR / "manifests"

COMPLEX_POSITIVE_DIR = COMPLEX_DIR / "positive"
COMPLEX_NEGATIVE_DIR = COMPLEX_DIR / "negative"
COMPLEX_EDGE_DIR = COMPLEX_DIR / "edge_cases"

CLEAN_POSITIVE_DIR = CLEAN_DIR / "positive"
CLEAN_NEGATIVE_DIR = CLEAN_DIR / "negative"
CLEAN_EDGE_DIR = CLEAN_DIR / "edge_cases"

POSITIVE_DIR = OUTPUT_DIR / "positive"
NEGATIVE_DIR = OUTPUT_DIR / "negative"
EDGE_CASES_DIR = OUTPUT_DIR / "edge_cases"

GROUND_TRUTH_SUFFIX = ".truth.json"

for _dir in (
    COMPLEX_POSITIVE_DIR,
    COMPLEX_NEGATIVE_DIR,
    COMPLEX_EDGE_DIR,
    CLEAN_POSITIVE_DIR,
    CLEAN_NEGATIVE_DIR,
    CLEAN_EDGE_DIR,
    MANIFESTS_DIR,
    POSITIVE_DIR,
    NEGATIVE_DIR,
    EDGE_CASES_DIR,
):
    _dir.mkdir(parents=True, exist_ok=True)

FILE_SIZE_PRESETS = {
    "tiny": 5,
    "small": 25,
    "medium": 100,
    "large": 500,
    "xlarge": 2000,
}

TARGET_SIZE_PRESETS = {
    "10mb":  10 * 1024 * 1024,
    "50mb":  50 * 1024 * 1024,
    "100mb": 100 * 1024 * 1024,
    "500mb": 500 * 1024 * 1024,
    "1gb":   1024 * 1024 * 1024,
}

SUPPORTED_FORMATS = [
    "txt", "csv", "json", "xml", "yaml", "log",
    "docx", "xlsx", "pdf", "py", "js", "sql", "env", "ini",
]

DEFAULT_LOCALE = "tr_TR"
FAKER_SEED = None

SENSITIVE_PATTERNS = {
    "tc_kimlik": r"\b[1-9][0-9]{10}\b",
    "kredi_karti": r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b",
    "iban": r"\bTR\d{2}[0-9]{22}\b",
    "email": r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
    "telefon": r"\b(?:\+90|0)[ \-]?5\d{2}[ \-]?\d{3}[ \-]?\d{2}[ \-]?\d{2}\b",
    "api_key": r"\b(?:sk|pk|api|key|token)[-_][A-Za-z0-9]{16,}\b",
    "password": r"(?i)(?:password|passwd|pwd|sifre)\s*[:=]\s*\S+",
    "ipv4": r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b",
}
