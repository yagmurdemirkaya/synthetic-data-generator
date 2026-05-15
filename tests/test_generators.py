"""
Integration tests for all generator classes.
Each test constructs a real generator with proper components and verifies
both the generated file and its ground truth output.
"""
import csv
import json
from pathlib import Path

import pytest

from config.complexity_catalog import COMPLEXITY_CATALOG
from src.core.data_primitives import DataPrimitives
from src.core.ground_truth import GroundTruthRecorder
from src.core.manifest_writer import ManifestWriter
from src.core.scenario_engine import ScenarioEngine
from src.generators.code_generator import CodeGenerator
from src.generators.negative_generator import NegativeGenerator
from src.generators.structured_generator import StructuredGenerator
from src.generators.text_generator import TextGenerator


def _components(tmp_path):
    dp = DataPrimitives(seed=42)
    se = ScenarioEngine(seed=42)
    manifests = tmp_path / "manifests"
    manifests.mkdir(exist_ok=True)
    mw = ManifestWriter(manifests)
    gt = GroundTruthRecorder()
    return dp, se, mw, gt


# ─── TextGenerator ────────────────────────────────────────────────────────────

def test_csv_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.csv"
    gen.generate_csv(out, record_count=5, scenarios=[])
    assert out.exists()
    assert out.stat().st_size > 0


def test_csv_has_header_and_rows(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.csv"
    gen.generate_csv(out, record_count=5, scenarios=[])
    rows = list(csv.reader(out.read_text(encoding="utf-8").splitlines()))
    assert len(rows) >= 6, "Expected header + 5 data rows"


def test_csv_truth_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.csv"
    gen.generate_csv(out, record_count=3, scenarios=[])
    truth = tmp_path / "test.csv.truth.json"
    assert truth.exists()
    data = json.loads(truth.read_text(encoding="utf-8"))
    assert data["metadata"]["file_format"] == "csv"


def test_txt_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.txt"
    gen.generate_txt(out, record_count=3, scenarios=[])
    assert out.exists()
    assert out.stat().st_size > 0


def test_txt_truth_has_tc_entries(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.txt"
    gen.generate_txt(out, record_count=4, scenarios=[])
    data = json.loads((tmp_path / "test.txt.truth.json").read_text(encoding="utf-8"))
    tc_count = sum(1 for e in data["sensitive_values"] if e["data_type"] == "tc_kimlik")
    assert tc_count == 4


def test_log_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.log"
    gen.generate_log(out, line_count=50, scenarios=[])
    assert out.exists()
    assert out.stat().st_size > 0


def test_log_truth_nonempty(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "test.log"
    gen.generate_log(out, line_count=50, scenarios=[])
    data = json.loads((tmp_path / "test.log.truth.json").read_text(encoding="utf-8"))
    assert len(data["sensitive_values"]) > 0


def test_txt_with_a02_scenario(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "noise.txt"
    gen.generate_txt(out, record_count=3, scenarios=[COMPLEXITY_CATALOG["A02"]])
    assert out.exists()
    data = json.loads((tmp_path / "noise.txt.truth.json").read_text(encoding="utf-8"))
    assert data["metadata"]["applied_scenarios"] == ["A02"]


def test_csv_with_multiple_scenarios(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out = tmp_path / "multi.csv"
    scenarios = [COMPLEXITY_CATALOG["A04"], COMPLEXITY_CATALOG["A07"]]
    gen.generate_csv(out, record_count=3, scenarios=scenarios)
    assert out.exists()


# ─── StructuredGenerator ─────────────────────────────────────────────────────

def test_json_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = StructuredGenerator(dp, se, mw, gt)
    out = tmp_path / "test.json"
    gen.generate_json(out, record_count=3, scenarios=[])
    assert out.exists()


def test_json_is_valid(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = StructuredGenerator(dp, se, mw, gt)
    out = tmp_path / "test.json"
    gen.generate_json(out, record_count=3, scenarios=[])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(data, dict)


def test_json_truth_contains_tc(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = StructuredGenerator(dp, se, mw, gt)
    out = tmp_path / "test.json"
    gen.generate_json(out, record_count=3, scenarios=[])
    data = json.loads((tmp_path / "test.json.truth.json").read_text(encoding="utf-8"))
    tc_entries = [e for e in data["sensitive_values"] if e["data_type"] == "tc_kimlik"]
    assert len(tc_entries) > 0


def test_yaml_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = StructuredGenerator(dp, se, mw, gt)
    out = tmp_path / "test.yaml"
    gen.generate_yaml(out, record_count=3, scenarios=[])
    assert out.exists()
    assert out.stat().st_size > 0


def test_xml_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = StructuredGenerator(dp, se, mw, gt)
    out = tmp_path / "test.xml"
    gen.generate_xml(out, record_count=3, scenarios=[])
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "<" in content and ">" in content, "XML must contain tags"


# ─── CodeGenerator ────────────────────────────────────────────────────────────

def test_env_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = CodeGenerator(dp, se, mw, gt)
    out = tmp_path / "test.env"
    gen.generate_env(out, scenarios=[])
    assert out.exists()


def test_env_has_key_value_pairs(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = CodeGenerator(dp, se, mw, gt)
    out = tmp_path / "test.env"
    gen.generate_env(out, scenarios=[])
    content = out.read_text(encoding="utf-8")
    lines = [l for l in content.splitlines() if l and not l.startswith("#")]
    assert all("=" in l for l in lines), "ENV file lines must be KEY=VALUE"


def test_py_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = CodeGenerator(dp, se, mw, gt)
    out = tmp_path / "test.py"
    gen.generate(out, file_type="py", scenarios=[])
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "=" in content


def test_sql_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = CodeGenerator(dp, se, mw, gt)
    out = tmp_path / "test.sql"
    gen.generate_sql(out, scenarios=[])
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    upper = content.upper()
    assert "INSERT" in upper or "SELECT" in upper or "CREATE" in upper


# ─── NegativeGenerator ────────────────────────────────────────────────────────

def test_clean_text_no_sensitive_data(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = NegativeGenerator(dp, se, mw, gt)
    out = tmp_path / "clean.txt"
    gen.generate_clean_text(out, line_count=20)
    assert out.exists()
    data = json.loads((tmp_path / "clean.txt.truth.json").read_text(encoding="utf-8"))
    assert data["expected_findings"] == 0
    assert data["sensitive_values"] == []


def test_false_positives_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = NegativeGenerator(dp, se, mw, gt)
    out = tmp_path / "fp.txt"
    gen.generate_false_positives(out)
    assert out.exists()
    data = json.loads((tmp_path / "fp.txt.truth.json").read_text(encoding="utf-8"))
    assert len(data["false_positive_traps"]) == 6


def test_mixed_content_file_created(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = NegativeGenerator(dp, se, mw, gt)
    out = tmp_path / "mixed.csv"
    gen.generate_mixed_content(out, sensitive_ratio=0.3, record_count=10)
    assert out.exists()
    data = json.loads((tmp_path / "mixed.csv.truth.json").read_text(encoding="utf-8"))
    assert len(data["sensitive_values"]) > 0


# ─── Generator dispatch ───────────────────────────────────────────────────────

def test_text_generator_dispatch_txt(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    gen.generate(tmp_path / "via_dispatch.txt", file_type="txt", record_count=2)
    assert (tmp_path / "via_dispatch.txt").exists()


def test_text_generator_dispatch_csv(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    gen.generate(tmp_path / "via_dispatch.csv", file_type="csv", record_count=2)
    assert (tmp_path / "via_dispatch.csv").exists()


def test_text_generator_unknown_type_raises(tmp_path):
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    with pytest.raises(ValueError, match="Unsupported type"):
        gen.generate(tmp_path / "bad.xyz", file_type="xyz")


def test_gt_cleared_between_files(tmp_path):
    """After generating one file, gt.clear() must be called so records don't bleed."""
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    gen.generate_txt(tmp_path / "file1.txt", record_count=3, scenarios=[])
    # Ground truth recorder should be empty after generation (clear was called)
    assert gt.records == [], "GroundTruthRecorder must be cleared after generate_txt"


def test_manifest_populated_after_generation(tmp_path):
    """ManifestWriter must have an entry after generating a file."""
    dp, se, mw, gt = _components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    gen.generate_txt(tmp_path / "tracked.txt", record_count=2, scenarios=[])
    assert len(mw.entries) == 1
    entry = mw.entries[0]
    assert entry["file_format"] == "txt"
    assert entry["record_count"] == 2
