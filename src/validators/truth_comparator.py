import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path

from tabulate import tabulate

from config.complexity_catalog import COMPLEXITY_CATALOG

_SCENARIO_NOTES = {
    "A02": "noise_injection: requires noise removal before matching",
    "A03": "line_break_split: requires segment rejoining",
    "A05": "unicode_lookalike: requires unicode normalization",
    "A08": "partial_masking: ground truth has full value, scanner may return partial",
    "C02": "base64_payload: requires base64 decoding",
    "C03": "hex_encoding: requires hex decoding",
    "B01": "deep_nesting: scanner must traverse deeply nested structures",
    "B02": "key_obfuscation: scanner must recognize values regardless of key name",
}


class TruthComparator:
    def __init__(self, truth_dir: Path):
        self.truth_dir = Path(truth_dir)

    def load_truth_for_file(self, source_file_path: str) -> dict | None:
        filename = Path(source_file_path).name
        for f in self.truth_dir.rglob(filename + ".truth.json"):
            return json.loads(f.read_text(encoding="utf-8"))
        return None

    def normalize_value(self, value: str, data_type: str) -> str:
        v = value.strip()
        if data_type in ("kredi_karti", "iban"):
            v = re.sub(r"[\s\-\.]", "", v)
        if data_type == "tc_kimlik":
            # normalize fullwidth digits (U+FF10–U+FF19) then keep only digits
            v = "".join(
                str(ord(c) - ord("０")) if "０" <= c <= "９" else c for c in v
            )
            v = "".join(c for c in v if c.isdigit())
        if data_type == "email":
            v = v.lower()
        return v

    def compare(self, scanner_output: dict, strict: bool = False) -> dict:
        total_expected = 0
        total_found = 0
        total_tp = 0
        total_fn = 0
        total_fp = 0
        by_file = []
        by_type: dict[str, dict] = {}
        by_scenario: dict[str, dict] = {}

        for scan_item in scanner_output.get("scan_results", []):
            source_file = scan_item["file"]
            findings = scan_item.get("findings", [])
            truth = self.load_truth_for_file(source_file)

            if truth is None:
                by_file.append({
                    "file": source_file,
                    "truth_file": None,
                    "error": "truth file not found",
                })
                continue

            expected_values = truth.get("sensitive_values", [])
            expected_count = truth.get(
                "expected_findings",
                truth["metadata"].get("total_sensitive_values", 0),
            )

            matched_truth: set[int] = set()
            matched_findings: set[int] = set()
            missed = []
            wrong = []

            for ti, tv in enumerate(expected_values):
                norm_truth = self.normalize_value(tv["clean_value"], tv["data_type"])
                found = False
                for fi, finding in enumerate(findings):
                    if fi in matched_findings:
                        continue
                    if finding["type"] == tv["data_type"]:
                        norm_found = self.normalize_value(
                            finding["value"], finding["type"]
                        )
                        if norm_truth == norm_found:
                            if not strict or (
                                tv["location_hint"].lower()
                                in finding.get("location", "").lower()
                            ):
                                matched_truth.add(ti)
                                matched_findings.add(fi)
                                found = True
                                break
                if not found:
                    missed.append({
                        "field": tv["field_name"],
                        "clean_value": tv["clean_value"],
                        "location_hint": tv["location_hint"],
                    })

            for fi, finding in enumerate(findings):
                if fi not in matched_findings:
                    wrong.append({
                        "type": finding["type"],
                        "value": finding["value"],
                        "location": finding.get("location", ""),
                    })

            tp = len(matched_truth)
            fn = len(missed)
            fp = len(wrong)

            # For negative files all findings are FP by definition
            if truth.get("file_category") == "negative":
                fp = len(findings)
                tp = 0
                fn = 0

            total_expected += expected_count
            total_found += len(findings)
            total_tp += tp
            total_fn += fn
            total_fp += fp

            # By type aggregation
            for tv in expected_values:
                dt = tv["data_type"]
                if dt not in by_type:
                    by_type[dt] = {"expected": 0, "found": 0, "tp": 0}
                by_type[dt]["expected"] += 1

            for fi, finding in enumerate(findings):
                if fi in matched_findings:
                    dt = finding["type"]
                    if dt not in by_type:
                        by_type[dt] = {"expected": 0, "found": 0, "tp": 0}
                    by_type[dt]["found"] += 1
                    by_type[dt]["tp"] += 1

            # By scenario aggregation
            for tv in expected_values:
                for sid in tv.get("applied_scenarios", []):
                    if sid not in by_scenario:
                        by_scenario[sid] = {"expected": 0, "found": 0, "tp": 0}
                    by_scenario[sid]["expected"] += 1

            for ti in matched_truth:
                tv = expected_values[ti]
                for sid in tv.get("applied_scenarios", []):
                    by_scenario[sid]["tp"] += 1

            by_file.append({
                "file": source_file,
                "truth_file": str(
                    self.truth_dir / (Path(source_file).name + ".truth.json")
                ),
                "expected_count": expected_count,
                "found_count": len(findings),
                "true_positives": tp,
                "false_negatives": fn,
                "false_positives": fp,
                "missed_values": missed[:20],
                "wrong_findings": wrong[:20],
            })

        precision = (
            total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
        )
        recall = (
            total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )

        by_type_out = {
            dt: {
                "expected": v["expected"],
                "found": v["found"],
                "recall": v["tp"] / v["expected"] if v["expected"] > 0 else 0.0,
            }
            for dt, v in by_type.items()
        }

        by_scenario_out = {
            sid: {
                "expected": v["expected"],
                "found": v["tp"],
                "recall": v["tp"] / v["expected"] if v["expected"] > 0 else 0.0,
                "note": _SCENARIO_NOTES.get(
                    sid,
                    COMPLEXITY_CATALOG.get(sid, {}).get("description", ""),
                ),
            }
            for sid, v in by_scenario.items()
        }

        return {
            "comparison_time": datetime.now().isoformat(),
            "overall": {
                "total_expected": total_expected,
                "total_found": total_found,
                "true_positives": total_tp,
                "false_negatives": total_fn,
                "false_positives": total_fp,
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1_score": round(f1, 4),
            },
            "by_file": by_file,
            "by_data_type": by_type_out,
            "by_scenario": by_scenario_out,
        }

    def format_text_report(self, comparison: dict) -> str:
        from colorama import Fore, Style, init
        init()

        def _color_metric(v: float) -> str:
            if v >= 0.9:
                return Fore.GREEN + f"{v:.1%}" + Style.RESET_ALL
            if v >= 0.7:
                return Fore.YELLOW + f"{v:.1%}" + Style.RESET_ALL
            return Fore.RED + f"{v:.1%}" + Style.RESET_ALL

        o = comparison["overall"]
        lines = [
            "=" * 70,
            "SCANNER GROUND TRUTH KARŞILAŞTIRMA RAPORU",
            "=" * 70,
            (
                f"Precision : {_color_metric(o['precision'])}  "
                f"Recall : {_color_metric(o['recall'])}  "
                f"F1 : {_color_metric(o['f1_score'])}"
            ),
            (
                f"TP={o['true_positives']}  "
                f"FN={o['false_negatives']}  "
                f"FP={o['false_positives']}  "
                f"(expected={o['total_expected']}, found={o['total_found']})"
            ),
            "",
        ]

        # Per-file table
        file_rows = []
        for entry in comparison["by_file"]:
            if "error" in entry:
                file_rows.append([
                    Path(entry["file"]).name,
                    Fore.RED + entry["error"] + Style.RESET_ALL,
                    "-", "-", "-", "-",
                ])
                continue
            tp = entry["true_positives"]
            fn = entry["false_negatives"]
            fp = entry["false_positives"]
            exp = entry["expected_count"]
            fnd = entry["found_count"]
            rec = f"{tp / exp:.0%}" if exp > 0 else "N/A"
            file_rows.append([
                Path(entry["file"]).name,
                exp, fnd,
                Fore.GREEN + str(tp) + Style.RESET_ALL if tp > 0 else str(tp),
                Fore.RED + str(fn) + Style.RESET_ALL if fn > 0 else str(fn),
                Fore.YELLOW + str(fp) + Style.RESET_ALL if fp > 0 else str(fp),
                rec,
            ])

        lines.append("-- Per-file ----------------------------------------------------------")
        lines.append(
            tabulate(
                file_rows,
                headers=["File", "Expected", "Found", "TP", "FN", "FP", "Recall"],
                tablefmt="simple",
            )
        )
        lines.append("")

        # By data type table
        if comparison["by_data_type"]:
            dt_rows = []
            for dt, v in sorted(comparison["by_data_type"].items()):
                dt_rows.append([dt, v["expected"], v["found"],
                                 _color_metric(v["recall"])])
            lines.append("-- By Data Type ------------------------------------------------------")
            lines.append(
                tabulate(dt_rows,
                         headers=["Type", "Expected", "Found", "Recall"],
                         tablefmt="simple")
            )
            lines.append("")

        # By scenario table
        if comparison["by_scenario"]:
            sc_rows = []
            for sid, v in sorted(comparison["by_scenario"].items()):
                sc_rows.append([
                    sid,
                    COMPLEXITY_CATALOG.get(sid, {}).get("code", ""),
                    v["expected"],
                    v["found"],
                    _color_metric(v["recall"]),
                    v["note"][:55],
                ])
            lines.append("-- By Scenario -------------------------------------------------------")
            lines.append(
                tabulate(sc_rows,
                         headers=["ID", "Code", "Expected", "Found", "Recall", "Note"],
                         tablefmt="simple")
            )
            lines.append("")

        # Missed values detail
        missed_all = []
        for entry in comparison["by_file"]:
            if "error" in entry:
                continue
            for mv in entry.get("missed_values", []):
                missed_all.append([
                    Path(entry["file"]).name,
                    mv["field"],
                    mv["clean_value"][:40],
                    mv["location_hint"],
                ])
        if missed_all:
            lines.append("-- Missed Values (False Negatives) -----------------------------------")
            lines.append(
                tabulate(missed_all,
                         headers=["File", "Field", "Clean Value", "Location"],
                         tablefmt="simple")
            )
            lines.append("")

        # False positives detail
        fp_all = []
        for entry in comparison["by_file"]:
            if "error" in entry:
                continue
            for wp in entry.get("wrong_findings", []):
                fp_all.append([
                    Path(entry["file"]).name,
                    wp["type"],
                    wp["value"][:40],
                    wp["location"],
                ])
        if fp_all:
            lines.append("-- False Positives ---------------------------------------------------")
            lines.append(
                tabulate(fp_all,
                         headers=["File", "Type", "Value", "Location"],
                         tablefmt="simple")
            )
            lines.append("")

        lines.append("=" * 70)
        return "\n".join(lines)

    def format_csv_report(self, comparison: dict) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "file", "expected_count", "found_count",
            "true_positives", "false_negatives", "false_positives",
        ])
        for entry in comparison["by_file"]:
            if "error" in entry:
                writer.writerow([entry["file"], "", "", "", "", ""])
                continue
            writer.writerow([
                entry["file"],
                entry["expected_count"],
                entry["found_count"],
                entry["true_positives"],
                entry["false_negatives"],
                entry["false_positives"],
            ])
        return buf.getvalue()
