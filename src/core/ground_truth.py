import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class SensitiveRecord:
    record_id: Any  # int | str
    field_name: str
    data_type: str
    clean_value: str
    location_hint: str
    applied_scenarios: list = field(default_factory=list)
    recovery_instruction: str = "Direct match"


_INSTRUCTION_MAP = {
    "A02": "Remove all non-digit noise characters between digits",
    "A03": "Rejoin line-broken segments to reconstruct original value",
    "A04": "Strip surrounding whitespace",
    "A05": "Normalize unicode: replace fullwidth digits (U+FF10-U+FF19) with ASCII 0-9",
    "A06": "Reverse the segment order to recover original value",
    "A08": "Value was partially masked in file; ground truth contains full original",
    "B04": "Decode the embedded format (base64/INI/CSV) to extract value",
    "C02": "Base64-decode the value to recover original",
    "C03": "Hex-decode: bytes.fromhex(value).decode('utf-8')",
    "C01": "Normalize encoding/whitespace artifacts",
    "C04": "Normalize encoding/whitespace artifacts",
    "C05": "Normalize encoding/whitespace artifacts",
}


def get_recovery_instruction(scenario_ids: list, data_type: str) -> str:
    if not scenario_ids:
        return "Direct match"
    instructions = []
    seen = set()
    for sid in scenario_ids:
        instr = _INSTRUCTION_MAP.get(sid)
        if instr and instr not in seen:
            instructions.append(instr)
            seen.add(instr)
    return "; then ".join(instructions) if instructions else "Direct match"


_HOW_TO_USE = (
    "Compare your scanner output against clean_value for each entry. "
    "location_hint shows where in the source file each value originates. "
    "recovery_instruction explains how to reverse the complexity."
)


class GroundTruthRecorder:
    def __init__(self):
        self.records: list[SensitiveRecord] = []
        self.metadata: dict = {}

    def record(
        self,
        record_id,
        field_name: str,
        data_type: str,
        clean_value: str,
        location_hint: str,
        applied_scenarios: list = None,
        recovery_instruction: str = "Direct match",
    ) -> None:
        self.records.append(SensitiveRecord(
            record_id=record_id,
            field_name=field_name,
            data_type=data_type,
            clean_value=clean_value,
            location_hint=location_hint,
            applied_scenarios=applied_scenarios or [],
            recovery_instruction=recovery_instruction,
        ))

    def set_metadata(self, file_format: str, record_count: int, applied_scenarios: list) -> None:
        self.metadata = {
            "file_format": file_format,
            "record_count": record_count,
            "applied_scenarios": applied_scenarios,
        }

    def write(self, output_path: Path) -> Path:
        output_path = Path(output_path)
        total_sensitive_values = len(self.records)
        data_types_present = sorted({r.data_type for r in self.records})

        summary_by_type = {}
        for r in self.records:
            if r.data_type not in summary_by_type:
                summary_by_type[r.data_type] = {"count": 0, "all_values": []}
            summary_by_type[r.data_type]["count"] += 1
            summary_by_type[r.data_type]["all_values"].append(r.clean_value)

        source_name = output_path.name
        if source_name.endswith(".truth.json"):
            source_name = source_name[: -len(".truth.json")]

        doc = {
            "ground_truth_version": "1.0",
            "source_file": source_name,
            "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "metadata": {
                "file_format": self.metadata.get("file_format", ""),
                "total_records": self.metadata.get("record_count", 0),
                "total_sensitive_values": total_sensitive_values,
                "applied_scenarios": self.metadata.get("applied_scenarios", []),
                "data_types_present": data_types_present,
            },
            "how_to_use": _HOW_TO_USE,
            "sensitive_values": [
                {
                    "record_id": r.record_id,
                    "field_name": r.field_name,
                    "data_type": r.data_type,
                    "clean_value": r.clean_value,
                    "location_hint": r.location_hint,
                    "applied_scenarios": r.applied_scenarios,
                    "recovery_instruction": r.recovery_instruction,
                }
                for r in self.records
            ],
            "summary_by_type": summary_by_type,
        }
        output_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return output_path

    def write_negative(
        self,
        output_path: Path,
        expected_findings: int,
        expected_false_positives: int,
        file_category: str,
        scanner_expectation: str,
        false_positive_traps: list = None,
    ) -> Path:
        output_path = Path(output_path)
        source_name = output_path.name
        if source_name.endswith(".truth.json"):
            source_name = source_name[: -len(".truth.json")]

        doc = {
            "ground_truth_version": "1.0",
            "source_file": source_name,
            "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "file_category": file_category,
            "expected_findings": expected_findings,
            "expected_false_positives": expected_false_positives,
            "false_positive_traps": false_positive_traps or [],
            "scanner_expectation": scanner_expectation,
            "metadata": {
                "file_format": self.metadata.get("file_format", ""),
                "total_records": self.metadata.get("record_count", 0),
                "total_sensitive_values": 0,
                "applied_scenarios": self.metadata.get("applied_scenarios", []),
                "data_types_present": [],
            },
            "how_to_use": _HOW_TO_USE,
            "sensitive_values": [],
            "summary_by_type": {},
        }
        output_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return output_path

    def clear(self) -> None:
        self.records = []
        self.metadata = {}
