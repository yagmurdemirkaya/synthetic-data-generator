"""
Critical tests for the ground truth system.

The central invariant: Record-Before-Transform.
clean_value in .truth.json must always be the PRE-complexity original.
"""
import json
import re
from pathlib import Path

import pytest

from config.complexity_catalog import COMPLEXITY_CATALOG
from src.core.data_primitives import DataPrimitives
from src.core.ground_truth import GroundTruthRecorder, get_recovery_instruction
from src.core.manifest_writer import ManifestWriter
from src.core.scenario_engine import ScenarioEngine
from src.generators.negative_generator import NegativeGenerator
from src.generators.text_generator import TextGenerator
from src.validators.truth_comparator import TruthComparator


# ─── Shared factory ───────────────────────────────────────────────────────────

def _make_components(tmp_path):
    dp = DataPrimitives(seed=42)
    se = ScenarioEngine(seed=42)
    mw = ManifestWriter(tmp_path / "manifests")
    gt = GroundTruthRecorder()
    (tmp_path / "manifests").mkdir(exist_ok=True)
    return dp, se, mw, gt


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def txt_a02_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out_path = tmp_path / "test_A02.txt"
    scenarios = [COMPLEXITY_CATALOG["A02"]]
    gen.generate_txt(out_path, record_count=5, scenarios=scenarios)
    truth_path = tmp_path / "test_A02.txt.truth.json"
    return {
        "complex_path": out_path,
        "truth_path": truth_path,
        "record_count": 5,
    }


@pytest.fixture
def csv_a02_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out_path = tmp_path / "test_A02.csv"
    scenarios = [COMPLEXITY_CATALOG["A02"]]
    gen.generate_csv(out_path, record_count=5, scenarios=scenarios)
    truth_path = tmp_path / "test_A02.csv.truth.json"
    return {
        "complex_path": out_path,
        "truth_path": truth_path,
        "record_count": 5,
    }


@pytest.fixture
def txt_no_scenario_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out_path = tmp_path / "test_clean.txt"
    gen.generate_txt(out_path, record_count=5, scenarios=[])
    truth_path = tmp_path / "test_clean.txt.truth.json"
    return {
        "complex_path": out_path,
        "truth_path": truth_path,
        "record_count": 5,
    }


@pytest.fixture
def txt_a08_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = TextGenerator(dp, se, mw, gt)
    out_path = tmp_path / "test_A08.txt"
    scenarios = [COMPLEXITY_CATALOG["A08"]]
    gen.generate_txt(out_path, record_count=5, scenarios=scenarios)
    truth_path = tmp_path / "test_A08.txt.truth.json"
    return {
        "complex_path": out_path,
        "truth_path": truth_path,
    }


@pytest.fixture
def negative_clean_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = NegativeGenerator(dp, se, mw, gt)
    out_path = tmp_path / "clean_file.txt"
    gen.generate_clean_text(out_path, line_count=30)
    truth_path = tmp_path / "clean_file.txt.truth.json"
    return {"complex_path": out_path, "truth_path": truth_path}


@pytest.fixture
def negative_fp_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = NegativeGenerator(dp, se, mw, gt)
    out_path = tmp_path / "false_positives.txt"
    gen.generate_false_positives(out_path)
    truth_path = tmp_path / "false_positives.txt.truth.json"
    return {"complex_path": out_path, "truth_path": truth_path}


@pytest.fixture
def mixed_fixture(tmp_path):
    dp, se, mw, gt = _make_components(tmp_path)
    gen = NegativeGenerator(dp, se, mw, gt)
    out_path = tmp_path / "mixed.csv"
    gen.generate_mixed_content(out_path, sensitive_ratio=0.2, record_count=10)
    truth_path = tmp_path / "mixed.csv.truth.json"
    return {"complex_path": out_path, "truth_path": truth_path}


# ─── Basic truth file existence and structure ─────────────────────────────────

def test_truth_file_created(txt_a02_fixture):
    assert txt_a02_fixture["truth_path"].exists(), (
        "Ground truth file must be created alongside the complex file"
    )


def test_truth_valid_json(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    assert isinstance(data, dict)


def test_truth_required_fields(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    required = [
        "ground_truth_version", "source_file", "generated_at",
        "metadata", "sensitive_values", "summary_by_type", "how_to_use",
    ]
    for field in required:
        assert field in data, f"Missing required top-level field: {field!r}"


def test_truth_version_value(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    assert data["ground_truth_version"] == "1.0"


def test_truth_sensitive_values_is_list(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    assert isinstance(data["sensitive_values"], list)
    assert len(data["sensitive_values"]) > 0


def test_truth_entry_required_fields(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    entry_fields = [
        "record_id", "field_name", "data_type",
        "clean_value", "location_hint", "applied_scenarios", "recovery_instruction",
    ]
    for entry in data["sensitive_values"]:
        for f in entry_fields:
            assert f in entry, f"Entry missing field {f!r}: {entry}"


def test_truth_metadata_fields(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    meta = data["metadata"]
    assert "file_format" in meta
    assert "total_records" in meta
    assert "total_sensitive_values" in meta
    assert "applied_scenarios" in meta
    assert "data_types_present" in meta


def test_truth_summary_by_type_populated(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    sb = data["summary_by_type"]
    assert isinstance(sb, dict)
    assert len(sb) > 0
    for dt, info in sb.items():
        assert "count" in info
        assert "all_values" in info
        assert info["count"] == len(info["all_values"])


def test_truth_source_file_name(txt_a02_fixture):
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    assert data["source_file"] == "test_A02.txt"


# ─── Record-Before-Transform: the KEY correctness invariant ──────────────────

def test_truth_values_are_clean(txt_a02_fixture):
    """Ground truth must hold clean (pre-noise) values, never noisy ones."""
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    for entry in data["sensitive_values"]:
        if entry["data_type"] == "tc_kimlik":
            cv = entry["clean_value"]
            assert re.fullmatch(r"\d{11}", cv), (
                f"TC clean_value must be exactly 11 digits, got: {cv!r}"
            )
            digits = list(map(int, cv))
            assert digits[0] != 0, f"TC first digit must not be 0: {cv}"
            odd = sum(digits[i] for i in range(0, 9, 2))
            even = sum(digits[i] for i in range(1, 8, 2))
            assert (odd * 7 - even) % 10 == digits[9], (
                f"TC checksum d10 failed in ground truth: {cv}"
            )
            assert sum(digits[:10]) % 10 == digits[10], (
                f"TC checksum d11 failed in ground truth: {cv}"
            )


def test_clean_value_not_in_complex_file(txt_a02_fixture):
    """
    THE KEY PROOF of Record-Before-Transform.

    With A02 (noise_injection) applied, the clean TC must NOT appear verbatim
    in the complex file. If it does, the noise was injected BEFORE recording
    (i.e., the rule was violated and ground truth is dirty).
    """
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    raw = txt_a02_fixture["complex_path"].read_text(encoding="utf-8")
    tc_entries = [e for e in data["sensitive_values"] if e["data_type"] == "tc_kimlik"]
    assert len(tc_entries) > 0, "Fixture must have at least one tc_kimlik entry"
    for entry in tc_entries:
        clean = entry["clean_value"]
        assert clean not in raw, (
            f"Clean TC {clean!r} found verbatim in noisy file — "
            "Record-Before-Transform was violated!"
        )


def test_all_digits_present_in_complex_file(txt_a02_fixture):
    """Noise injection must preserve all original digits (just with syllables between groups)."""
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    raw_digits = re.sub(r"[^0-9]", "", txt_a02_fixture["complex_path"].read_text(encoding="utf-8"))
    for entry in [e for e in data["sensitive_values"] if e["data_type"] == "tc_kimlik"]:
        clean = entry["clean_value"]
        # Strip non-digits from file and check the clean digits appear contiguously
        assert clean in raw_digits, (
            f"Digits of clean TC {clean!r} not found contiguously in file after stripping noise"
        )


def test_count_matches_records(csv_a02_fixture):
    """Each record must produce exactly one tc_kimlik entry in ground truth."""
    data = json.loads(csv_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    tc_count = len([e for e in data["sensitive_values"] if e["data_type"] == "tc_kimlik"])
    assert tc_count == csv_a02_fixture["record_count"], (
        f"Expected {csv_a02_fixture['record_count']} TC entries, got {tc_count}"
    )


def test_all_data_types_recorded(txt_a02_fixture):
    """TXT generator must record all 5 sensitive data types per record."""
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    types_present = {e["data_type"] for e in data["sensitive_values"]}
    expected_types = {"tc_kimlik", "kredi_karti", "iban", "email", "telefon"}
    assert expected_types.issubset(types_present), (
        f"Missing data types in ground truth: {expected_types - types_present}"
    )


# ─── Location hints ───────────────────────────────────────────────────────────

def test_location_hints_nonempty(tmp_path):
    """Every sensitive value entry must have a non-empty location_hint."""
    dp, se, mw, gt = _make_components(tmp_path)
    from src.generators.structured_generator import StructuredGenerator
    gen = StructuredGenerator(dp, se, mw, gt)
    out_path = tmp_path / "test_b01.json"
    scenarios = [COMPLEXITY_CATALOG["B01"]]
    gen.generate_json(out_path, record_count=3, scenarios=scenarios)
    truth_path = tmp_path / "test_b01.json.truth.json"
    data = json.loads(truth_path.read_text(encoding="utf-8"))
    for entry in data["sensitive_values"]:
        assert entry["location_hint"], (
            f"Empty location_hint for field {entry['field_name']!r} "
            f"in record {entry['record_id']}"
        )


# ─── Recovery instructions ────────────────────────────────────────────────────

def test_a02_recovery_instruction(txt_a02_fixture):
    """A02 entries must have a recovery instruction mentioning noise removal."""
    data = json.loads(txt_a02_fixture["truth_path"].read_text(encoding="utf-8"))
    a02_entries = [
        e for e in data["sensitive_values"]
        if "A02" in e.get("applied_scenarios", [])
    ]
    assert len(a02_entries) > 0, "Must have at least one entry with A02 in applied_scenarios"
    for e in a02_entries:
        instr = e["recovery_instruction"].lower()
        assert "noise" in instr or "digit" in instr or "non-digit" in instr, (
            f"A02 recovery instruction does not mention noise removal: {e['recovery_instruction']!r}"
        )


def test_c02_recovery_instructions(tmp_path):
    """C02 entries must have recovery instructions mentioning base64 decoding."""
    dp, se, mw, gt = _make_components(tmp_path)
    from src.generators.structured_generator import StructuredGenerator
    gen = StructuredGenerator(dp, se, mw, gt)
    out_path = tmp_path / "test_c02.json"
    scenarios = [COMPLEXITY_CATALOG["C02"]]
    gen.generate_json(out_path, record_count=3, scenarios=scenarios)
    truth_path = tmp_path / "test_c02.json.truth.json"
    data = json.loads(truth_path.read_text(encoding="utf-8"))
    c02_entries = [
        e for e in data["sensitive_values"]
        if "C02" in e.get("applied_scenarios", [])
    ]
    assert len(c02_entries) > 0, "C02 generation must produce entries with C02 in applied_scenarios"
    for e in c02_entries:
        assert "base64" in e["recovery_instruction"].lower(), (
            f"C02 recovery must mention base64: {e['recovery_instruction']!r}"
        )


def test_no_scenario_gives_direct_match(txt_no_scenario_fixture):
    """Without any scenario, recovery_instruction should be 'Direct match'."""
    data = json.loads(txt_no_scenario_fixture["truth_path"].read_text(encoding="utf-8"))
    for entry in data["sensitive_values"]:
        assert entry["recovery_instruction"] == "Direct match", (
            f"No-scenario entry must have 'Direct match': {entry['recovery_instruction']!r}"
        )


def test_get_recovery_instruction_a02():
    instr = get_recovery_instruction(["A02"], "tc_kimlik")
    assert "noise" in instr.lower() or "digit" in instr.lower()


def test_get_recovery_instruction_empty():
    instr = get_recovery_instruction([], "tc_kimlik")
    assert instr == "Direct match"


def test_get_recovery_instruction_c02():
    instr = get_recovery_instruction(["C02"], "tc_kimlik")
    assert "base64" in instr.lower()


def test_get_recovery_instruction_chained():
    instr = get_recovery_instruction(["A02", "C02"], "tc_kimlik")
    assert "noise" in instr.lower() or "digit" in instr.lower()
    assert "base64" in instr.lower()


# ─── Partial masking: clean_value must be the unmasked original ───────────────

def test_a08_records_full_card(txt_a08_fixture):
    """
    With A08 (partial_masking), the complex file has masked cards (****),
    but ground truth must contain the FULL card number without any masking.
    """
    data = json.loads(txt_a08_fixture["truth_path"].read_text(encoding="utf-8"))
    cards = [e for e in data["sensitive_values"] if e["data_type"] == "kredi_karti"]
    assert len(cards) > 0, "Fixture must have kredi_karti entries"
    for c in cards:
        assert "*" not in c["clean_value"], (
            f"clean_value must be unmasked: {c['clean_value']!r}"
        )
        assert re.fullmatch(r"[\d\s\-]+", c["clean_value"]), (
            f"clean_value must be digits/spaces/dashes: {c['clean_value']!r}"
        )


def test_a08_complex_file_has_masks(txt_a08_fixture):
    """After A08 application, the complex file itself must contain masked values."""
    raw = txt_a08_fixture["complex_path"].read_text(encoding="utf-8")
    assert "*" in raw, "A08 complex file must contain masking stars"


# ─── Negative files ───────────────────────────────────────────────────────────

def test_negative_truth_zero_findings(negative_clean_fixture):
    data = json.loads(negative_clean_fixture["truth_path"].read_text(encoding="utf-8"))
    assert data["expected_findings"] == 0, "Clean file must have expected_findings=0"
    assert data["file_category"] == "negative"
    assert data["sensitive_values"] == [], "Clean file must have no sensitive_values"


def test_negative_truth_required_fields(negative_clean_fixture):
    data = json.loads(negative_clean_fixture["truth_path"].read_text(encoding="utf-8"))
    for field in ["file_category", "expected_findings", "expected_false_positives",
                  "scanner_expectation"]:
        assert field in data, f"Negative truth missing field: {field!r}"


def test_false_positive_traps_complete(negative_fp_fixture):
    data = json.loads(negative_fp_fixture["truth_path"].read_text(encoding="utf-8"))
    traps = data["false_positive_traps"]
    assert len(traps) == 6, f"Expected 6 traps, got {len(traps)}"
    required_trap_keys = [
        "trap_id", "trap_type", "description",
        "example_values", "correct_scanner_behavior",
    ]
    for trap in traps:
        for key in required_trap_keys:
            assert key in trap, f"Trap missing key {key!r}: {trap}"


def test_false_positive_traps_zero_expected(negative_fp_fixture):
    data = json.loads(negative_fp_fixture["truth_path"].read_text(encoding="utf-8"))
    assert data["expected_findings"] == 0
    assert data["expected_false_positives"] == 6


def test_false_positive_trap_ids_unique(negative_fp_fixture):
    data = json.loads(negative_fp_fixture["truth_path"].read_text(encoding="utf-8"))
    trap_ids = [t["trap_id"] for t in data["false_positive_traps"]]
    assert len(trap_ids) == len(set(trap_ids)), "All trap_ids must be unique"


# ─── Mixed content ────────────────────────────────────────────────────────────

def test_mixed_expected_count(mixed_fixture):
    """sensitive_ratio=0.2 × record_count=10 → 2 sensitive records with 4 fields each = 8."""
    data = json.loads(mixed_fixture["truth_path"].read_text(encoding="utf-8"))
    # mixed_content records 4 sensitive fields per customer row
    sensitive_records = 10 * 0.2  # = 2.0 → int = 2
    assert data["expected_findings"] == int(sensitive_records) * 4, (
        f"Expected {int(sensitive_records)*4} findings, got {data['expected_findings']}"
    )


def test_mixed_sensitive_values_nonempty(mixed_fixture):
    data = json.loads(mixed_fixture["truth_path"].read_text(encoding="utf-8"))
    assert len(data["sensitive_values"]) > 0, "Mixed file must have sensitive_values"


# ─── GroundTruthRecorder unit tests ───────────────────────────────────────────

def test_recorder_write_roundtrip(tmp_path):
    gt = GroundTruthRecorder()
    gt.record(1, "tc_kimlik", "tc_kimlik", "12345678901", "row 2")
    gt.set_metadata("txt", 1, [])
    truth_path = tmp_path / "roundtrip.txt.truth.json"
    gt.write(truth_path)
    data = json.loads(truth_path.read_text(encoding="utf-8"))
    assert data["sensitive_values"][0]["clean_value"] == "12345678901"
    assert data["metadata"]["total_sensitive_values"] == 1


def test_recorder_clear_resets_state(tmp_path):
    gt = GroundTruthRecorder()
    gt.record(1, "tc_kimlik", "tc_kimlik", "12345678901", "row 2")
    gt.clear()
    truth_path = tmp_path / "after_clear.txt.truth.json"
    gt.set_metadata("txt", 0, [])
    gt.write(truth_path)
    data = json.loads(truth_path.read_text(encoding="utf-8"))
    assert data["sensitive_values"] == []
    assert data["metadata"]["total_sensitive_values"] == 0


def test_recorder_write_negative_fields(tmp_path):
    gt = GroundTruthRecorder()
    gt.set_metadata("txt", 0, [])
    truth_path = tmp_path / "neg.txt.truth.json"
    gt.write_negative(
        truth_path,
        expected_findings=0,
        expected_false_positives=3,
        file_category="negative",
        scanner_expectation="Zero findings expected.",
        false_positive_traps=[{"trap_id": "T1"}],
    )
    data = json.loads(truth_path.read_text(encoding="utf-8"))
    assert data["file_category"] == "negative"
    assert data["expected_findings"] == 0
    assert data["expected_false_positives"] == 3
    assert len(data["false_positive_traps"]) == 1


def test_recorder_summary_by_type(tmp_path):
    gt = GroundTruthRecorder()
    for i in range(3):
        gt.record(i, "tc_kimlik", "tc_kimlik", f"1234567890{i}", f"row {i}")
    for i in range(2):
        gt.record(i, "email", "email", f"u{i}@test.com", f"row {i}")
    gt.set_metadata("csv", 5, [])
    truth_path = tmp_path / "summary.csv.truth.json"
    gt.write(truth_path)
    data = json.loads(truth_path.read_text(encoding="utf-8"))
    assert data["summary_by_type"]["tc_kimlik"]["count"] == 3
    assert data["summary_by_type"]["email"]["count"] == 2


# ─── TruthComparator tests ────────────────────────────────────────────────────

def _write_tc_truth(tmp_path, filename, tc_values):
    gt = GroundTruthRecorder()
    for i, tc in enumerate(tc_values):
        gt.record(i + 1, "tc_kimlik", "tc_kimlik", tc, f"row {i + 2}")
    gt.set_metadata("txt", len(tc_values), [])
    truth_path = tmp_path / (filename + ".truth.json")
    gt.write(truth_path)
    return truth_path


def test_comparator_perfect_scanner(tmp_path):
    """Scanner that finds every recorded TC → TP=N, FN=0, precision=1.0."""
    dp = DataPrimitives(seed=42)
    tc_values = [dp.tc_kimlik() for _ in range(5)]
    filename = "perfect.txt"
    out_path = tmp_path / filename
    out_path.write_text("placeholder")
    _write_tc_truth(tmp_path, filename, tc_values)

    scanner_output = {
        "scan_results": [{
            "file": str(out_path),
            "findings": [
                {"type": "tc_kimlik", "value": tc, "location": f"row {i + 2}"}
                for i, tc in enumerate(tc_values)
            ],
        }]
    }

    comp = TruthComparator(tmp_path)
    result = comp.compare(scanner_output)
    o = result["overall"]
    assert o["true_positives"] == len(tc_values)
    assert o["false_negatives"] == 0
    assert o["false_positives"] == 0
    assert o["precision"] == 1.0
    assert o["recall"] == 1.0


def test_comparator_partial_scanner(tmp_path):
    """Scanner that finds 3 of 5 TCs → FN=2, recall≈0.6."""
    dp = DataPrimitives(seed=99)
    tc_values = [dp.tc_kimlik() for _ in range(5)]
    filename = "partial.txt"
    out_path = tmp_path / filename
    out_path.write_text("placeholder")
    _write_tc_truth(tmp_path, filename, tc_values)

    scanner_output = {
        "scan_results": [{
            "file": str(out_path),
            "findings": [
                {"type": "tc_kimlik", "value": tc, "location": f"row {i + 2}"}
                for i, tc in enumerate(tc_values[:3])
            ],
        }]
    }

    comp = TruthComparator(tmp_path)
    result = comp.compare(scanner_output)
    o = result["overall"]
    assert o["false_negatives"] == 2
    assert abs(o["recall"] - 0.6) < 0.01


def test_comparator_false_positives(tmp_path):
    """Scanner reporting findings on a clean negative file → FP=N, TP=0."""
    gt = GroundTruthRecorder()
    gt.set_metadata("txt", 0, [])
    filename = "clean.txt"
    out_path = tmp_path / filename
    out_path.write_text("No sensitive data here.")
    truth_path = tmp_path / (filename + ".truth.json")
    gt.write_negative(
        truth_path,
        expected_findings=0,
        expected_false_positives=0,
        file_category="negative",
        scanner_expectation="Zero findings expected.",
    )

    scanner_output = {
        "scan_results": [{
            "file": str(out_path),
            "findings": [
                {"type": "tc_kimlik", "value": "12345678901", "location": "line 1"},
                {"type": "email", "value": "fake@example.com", "location": "line 2"},
            ],
        }]
    }

    comp = TruthComparator(tmp_path)
    result = comp.compare(scanner_output)
    o = result["overall"]
    assert o["false_positives"] == 2
    assert o["true_positives"] == 0
    assert o["false_negatives"] == 0


def test_comparator_missing_truth(tmp_path):
    """Scanner result for a file with no truth file → error entry in by_file."""
    out_path = tmp_path / "no_truth.txt"
    out_path.write_text("data")

    scanner_output = {
        "scan_results": [{
            "file": str(out_path),
            "findings": [{"type": "tc_kimlik", "value": "12345678901"}],
        }]
    }

    comp = TruthComparator(tmp_path)
    result = comp.compare(scanner_output)
    assert result["by_file"][0].get("error") == "truth file not found"


def test_comparator_empty_findings(tmp_path):
    """Scanner with no findings on a positive file → all FN, precision undefined (0.0)."""
    dp = DataPrimitives(seed=7)
    tc_values = [dp.tc_kimlik() for _ in range(3)]
    filename = "empty_find.txt"
    out_path = tmp_path / filename
    out_path.write_text("placeholder")
    _write_tc_truth(tmp_path, filename, tc_values)

    scanner_output = {
        "scan_results": [{
            "file": str(out_path),
            "findings": [],
        }]
    }

    comp = TruthComparator(tmp_path)
    result = comp.compare(scanner_output)
    o = result["overall"]
    assert o["true_positives"] == 0
    assert o["false_negatives"] == 3
    assert o["recall"] == 0.0


def test_comparator_by_data_type(tmp_path):
    """by_data_type must aggregate found/expected per type."""
    dp = DataPrimitives(seed=11)
    tc_values = [dp.tc_kimlik() for _ in range(4)]
    filename = "by_type.txt"
    out_path = tmp_path / filename
    out_path.write_text("placeholder")
    _write_tc_truth(tmp_path, filename, tc_values)

    scanner_output = {
        "scan_results": [{
            "file": str(out_path),
            "findings": [
                {"type": "tc_kimlik", "value": tc, "location": ""}
                for tc in tc_values[:2]
            ],
        }]
    }

    comp = TruthComparator(tmp_path)
    result = comp.compare(scanner_output)
    dt = result["by_data_type"]
    assert "tc_kimlik" in dt
    assert dt["tc_kimlik"]["expected"] == 4
    assert abs(dt["tc_kimlik"]["recall"] - 0.5) < 0.01


def test_comparator_normalize_value():
    """Normalize handles fullwidth digits, extra spaces, and IBAN dashes."""
    comp = TruthComparator(Path("."))
    # fullwidth TC
    fw_tc = "".join(chr(ord("０") + int(c)) for c in "12345678901")
    assert comp.normalize_value(fw_tc, "tc_kimlik") == "12345678901"
    # IBAN with spaces and dashes stripped
    assert comp.normalize_value("TR12-3456-7890", "iban") == "TR1234567890"
    # email case
    assert comp.normalize_value("User@Example.COM", "email") == "user@example.com"
