import json
from datetime import datetime
from pathlib import Path
from typing import Optional


class ManifestWriter:
    def __init__(self, manifest_dir: Path):
        self.manifest_dir = Path(manifest_dir)
        self.entries: list[dict] = []
        self.batch_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    def add_file_entry(
        self,
        file_path: Path,
        file_format: str,
        file_size_bytes: int,
        record_count: int,
        category: str,
        applied_scenarios: list,
        sensitive_data_types: list,
        ground_truth_path: Optional[Path] = None,
        notes: str = "",
    ) -> None:
        gt_abs = str(ground_truth_path) if ground_truth_path is not None else None
        gt_rel = None
        if ground_truth_path is not None:
            try:
                gt_rel = str(Path(ground_truth_path).relative_to(self.manifest_dir.parent))
            except ValueError:
                gt_rel = str(ground_truth_path)

        gt_exists = ground_truth_path is not None and Path(str(ground_truth_path)).exists()

        self.entries.append({
            "file_path": str(file_path),
            "file_format": file_format,
            "file_size_bytes": file_size_bytes,
            "record_count": record_count,
            "category": category,
            "applied_scenarios": applied_scenarios,
            "sensitive_data_types": sensitive_data_types,
            "ground_truth_path": gt_rel,
            "_ground_truth_path_abs": gt_abs,
            "ground_truth_exists": gt_exists,
            "notes": notes,
        })

    def write(self) -> Path:
        total_files_with_truth = sum(1 for e in self.entries if e["ground_truth_exists"])
        total_sensitive_values_recorded = 0
        for entry in self.entries:
            if entry["ground_truth_exists"] and entry["_ground_truth_path_abs"]:
                try:
                    data = json.loads(
                        Path(entry["_ground_truth_path_abs"]).read_text(encoding="utf-8")
                    )
                    total_sensitive_values_recorded += data["metadata"]["total_sensitive_values"]
                except Exception:
                    pass

        # Build clean output entries (strip internal abs path)
        clean_entries = [
            {k: v for k, v in e.items() if k != "_ground_truth_path_abs"}
            for e in self.entries
        ]

        manifest = {
            "batch_id": self.batch_id,
            "generated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "total_files": len(self.entries),
            "ground_truth_summary": {
                "total_files_with_truth": total_files_with_truth,
                "total_sensitive_values_recorded": total_sensitive_values_recorded,
            },
            "files": clean_entries,
        }
        out_path = self.manifest_dir / f"manifest_{self.batch_id}.json"
        out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_path

    def write_human_readable_report(self) -> Path:
        lines = [
            f"{'Dosya':<45} {'Senaryolar':<50} {'Ground Truth':<45} {'Veri Tipleri'}",
            "-" * 170,
        ]
        for e in self.entries:
            filename = Path(e["file_path"]).name
            scenarios = ", ".join(
                f"{s['id']}: {s['name']}" if isinstance(s, dict) else str(s)
                for s in e["applied_scenarios"]
            ) or "-"
            gt_file = Path(e["ground_truth_path"]).name if e["ground_truth_path"] else "-"
            data_types = ", ".join(e["sensitive_data_types"]) or "-"
            lines.append(f"{filename:<45} {scenarios:<50} {gt_file:<45} {data_types}")

        report_path = self.manifest_dir / f"manifest_{self.batch_id}_report.txt"
        report_path.write_text("\n".join(lines), encoding="utf-8")
        return report_path
