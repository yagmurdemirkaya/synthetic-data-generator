import json
from pathlib import Path

import pytest

from config.complexity_catalog import COMPLEXITY_CATALOG
from src.core.data_primitives import DataPrimitives
from src.core.ground_truth import GroundTruthRecorder
from src.core.manifest_writer import ManifestWriter
from src.core.scenario_engine import ScenarioEngine
from src.generators.text_generator import TextGenerator


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _make_mw(tmp_path) -> ManifestWriter:
    manifest_dir = tmp_path / "manifests"
    manifest_dir.mkdir(exist_ok=True)
    return ManifestWriter(manifest_dir)


def _make_txt_entry(tmp_path, mw, record_count=5):
    """Generate a real TXT file and add its entry to the manifest."""
    dp = DataPrimitives(seed=42)
    se = ScenarioEngine(seed=42)
    gt = GroundTruthRecorder()
    gen = TextGenerator(dp, se, mw, gt)
    out_path = tmp_path / "data.txt"
    scenarios = [COMPLEXITY_CATALOG["A02"]]
    gen.generate_txt(out_path, record_count=record_count, scenarios=scenarios)
    return out_path


# ─── Manifest creation ────────────────────────────────────────────────────────

def test_manifest_created(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    assert manifest_path.exists(), "Manifest file must exist after write()"


def test_manifest_valid_json(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)


def test_manifest_required_fields(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for field in ["batch_id", "generated_at", "total_files", "files", "ground_truth_summary"]:
        assert field in data, f"Manifest missing required field: {field!r}"


def test_manifest_file_count(tmp_path):
    mw = _make_mw(tmp_path)
    # Generate two separate files into the same manifest
    dp = DataPrimitives(seed=42)
    se = ScenarioEngine(seed=42)
    gt1 = GroundTruthRecorder()
    gt2 = GroundTruthRecorder()
    gen1 = TextGenerator(dp, se, mw, gt1)
    gen2 = TextGenerator(dp, se, mw, gt2)
    gen1.generate_txt(tmp_path / "file1.txt", record_count=3, scenarios=[])
    gen2.generate_txt(tmp_path / "file2.txt", record_count=3, scenarios=[])
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert data["total_files"] == 2


def test_manifest_empty_write(tmp_path):
    mw = _make_mw(tmp_path)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert data["total_files"] == 0
    assert data["files"] == []


# ─── Ground truth paths in manifest ───────────────────────────────────────────

def test_manifest_has_ground_truth_paths(tmp_path):
    """Every positive file entry must have a non-empty ground_truth_path."""
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    positive_entries = [e for e in data["files"] if e.get("category") == "positive"]
    assert len(positive_entries) > 0, "Must have at least one positive entry"
    for entry in positive_entries:
        assert entry.get("ground_truth_path"), (
            f"Positive entry missing ground_truth_path: {entry['file_path']}"
        )


def test_manifest_ground_truth_exists_flag(tmp_path):
    """ground_truth_exists must be True for positive entries after generation."""
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    positive_entries = [e for e in data["files"] if e.get("category") == "positive"]
    for entry in positive_entries:
        assert entry.get("ground_truth_exists") is True, (
            f"ground_truth_exists must be True: {entry['file_path']}"
        )


def test_manifest_ground_truth_summary(tmp_path):
    """ground_truth_summary must exist with total_files_with_truth > 0."""
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = data["ground_truth_summary"]
    assert "total_files_with_truth" in summary
    assert summary["total_files_with_truth"] > 0
    assert "total_sensitive_values_recorded" in summary
    assert summary["total_sensitive_values_recorded"] > 0


# ─── File entry contents ──────────────────────────────────────────────────────

def test_manifest_entry_required_fields(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    entry_fields = [
        "file_path", "file_format", "file_size_bytes", "record_count",
        "category", "applied_scenarios", "sensitive_data_types",
        "ground_truth_path", "ground_truth_exists",
    ]
    for entry in data["files"]:
        for f in entry_fields:
            assert f in entry, f"Entry missing field {f!r}: {entry}"


def test_manifest_entry_file_size_positive(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in data["files"]:
        assert entry["file_size_bytes"] > 0, f"file_size_bytes must be > 0: {entry}"


def test_manifest_entry_scenarios_list(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in data["files"]:
        assert isinstance(entry["applied_scenarios"], list)


def test_manifest_sensitive_data_types_nonempty(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    manifest_path = mw.write()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in data["files"]:
        assert len(entry["sensitive_data_types"]) > 0, (
            f"sensitive_data_types must be non-empty: {entry}"
        )


# ─── Human-readable report ────────────────────────────────────────────────────

def test_human_report_created(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    report_path = mw.write_human_readable_report()
    assert report_path.exists(), "Human-readable report file must be created"
    content = report_path.read_text(encoding="utf-8")
    assert len(content) > 0, "Report must not be empty"


def test_human_report_has_header(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    report_path = mw.write_human_readable_report()
    content = report_path.read_text(encoding="utf-8")
    assert "Dosya" in content, "Report must have a header row with 'Dosya'"
    assert "Senaryolar" in content, "Report must have a header row with 'Senaryolar'"


def test_human_report_contains_filename(tmp_path):
    mw = _make_mw(tmp_path)
    _make_txt_entry(tmp_path, mw)
    report_path = mw.write_human_readable_report()
    content = report_path.read_text(encoding="utf-8")
    assert "data.txt" in content, "Report must contain the generated file's name"


# ─── ManifestWriter add_file_entry unit tests ─────────────────────────────────

def test_add_file_entry_stores_entry(tmp_path):
    mw = _make_mw(tmp_path)
    dummy = tmp_path / "dummy.csv"
    dummy.write_text("a,b,c")
    mw.add_file_entry(
        dummy, "csv", dummy.stat().st_size, 10, "positive",
        [COMPLEXITY_CATALOG["A01"]], ["tc_kimlik"],
    )
    assert len(mw.entries) == 1


def test_add_file_entry_without_truth(tmp_path):
    mw = _make_mw(tmp_path)
    dummy = tmp_path / "dummy.txt"
    dummy.write_text("hello")
    mw.add_file_entry(dummy, "txt", 5, 0, "negative", [], [])
    assert mw.entries[0]["ground_truth_path"] is None
    assert mw.entries[0]["ground_truth_exists"] is False


def test_add_file_entry_with_existing_truth(tmp_path):
    mw = _make_mw(tmp_path)
    dummy = tmp_path / "file.txt"
    dummy.write_text("content")
    truth = tmp_path / "file.txt.truth.json"
    truth.write_text('{"ground_truth_version":"1.0"}')
    mw.add_file_entry(dummy, "txt", 7, 1, "positive", [], ["tc_kimlik"],
                      ground_truth_path=truth)
    assert mw.entries[0]["ground_truth_exists"] is True
    assert mw.entries[0]["ground_truth_path"] is not None


def test_manifest_batch_id_format(tmp_path):
    mw = _make_mw(tmp_path)
    import re
    assert re.fullmatch(r"\d{8}_\d{6}", mw.batch_id), (
        f"batch_id must be YYYYMMDD_HHMMSS: {mw.batch_id}"
    )
