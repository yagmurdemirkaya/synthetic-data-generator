"""
Generator for binary/archive formats: .zip with mixed content.
"""
import io
import json
import random
import zipfile
from pathlib import Path
from typing import List, Optional

from src.generators.base_generator import BaseGenerator
from src.core.scenario_engine import ScenarioEngine


class BinaryGenerator(BaseGenerator):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._engine = ScenarioEngine()

    def generate(
        self,
        output_path: Path,
        record_count: int,
        scenarios: Optional[List[str]] = None,
    ) -> Path:
        scenarios = scenarios or []
        return self._generate_zip(output_path, record_count, scenarios)

    def _generate_zip(self, path: Path, count: int, scenarios: List[str]) -> Path:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            records = []
            for i in range(count):
                rec = self._make_pii_record()
                for sc in scenarios:
                    rec["tc_kimlik"] = self._engine.apply(rec["tc_kimlik"], sc)
                    rec["iban"] = self._engine.apply(rec["iban"], sc)
                records.append(rec)
            zf.writestr("data.json", json.dumps(records, ensure_ascii=False, indent=2))
            csv_lines = ["name,tc_kimlik,iban,email"]
            for r in records:
                csv_lines.append(f"{r['name']},{r['tc_kimlik']},{r['iban']},{r['email']}")
            zf.writestr("data.csv", "\n".join(csv_lines))
        path.write_bytes(buf.getvalue())
        return path
