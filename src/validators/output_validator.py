"""
Basic validator that checks generated output files are non-empty and parseable.
"""
import json
import zipfile
from pathlib import Path
from typing import Dict, List


def validate_file(path: Path) -> Dict:
    result = {"file": str(path), "ok": False, "error": None, "size_bytes": 0}
    if not path.exists():
        result["error"] = "file not found"
        return result
    result["size_bytes"] = path.stat().st_size
    if result["size_bytes"] == 0:
        result["error"] = "empty file"
        return result
    suffix = path.suffix.lstrip(".")
    try:
        if suffix == "json":
            json.loads(path.read_text(encoding="utf-8"))
        elif suffix == "zip":
            with zipfile.ZipFile(path) as zf:
                zf.namelist()
        result["ok"] = True
    except Exception as exc:
        result["error"] = str(exc)
    return result


def validate_batch(paths: List[Path]) -> List[Dict]:
    return [validate_file(p) for p in paths]
