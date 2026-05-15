import re

import pytest

from config.complexity_catalog import COMPLEXITY_CATALOG
from src.core.scenario_engine import ScenarioEngine


@pytest.fixture
def se():
    return ScenarioEngine(seed=42)


# ─── Selection ────────────────────────────────────────────────────────────────

def test_select_specific_ids(se):
    result = se.select_scenarios("txt", specific_ids=["A01", "A03"])
    assert len(result) == 2
    assert {s["id"] for s in result} == {"A01", "A03"}


def test_select_returns_catalog_dicts(se):
    result = se.select_scenarios("txt", specific_ids=["A02"])
    assert len(result) == 1
    assert result[0] is COMPLEXITY_CATALOG["A02"]


def test_select_skips_inapplicable_specific_ids(se):
    # B01 (deep_nesting) does not apply to txt
    result = se.select_scenarios("txt", specific_ids=["A01", "B01"])
    ids = {s["id"] for s in result}
    assert "A01" in ids
    assert "B01" not in ids


def test_select_applicable_only():
    se = ScenarioEngine()
    result = se.select_scenarios("xlsx")
    ids = {s["id"] for s in result}
    assert not ids.intersection({"A01", "A02"}), (
        "Text scenarios (A01, A02) must not apply to xlsx"
    )


def test_select_with_count(se):
    result = se.select_scenarios("txt", count=2)
    assert len(result) == 2


def test_select_count_capped_at_available(se):
    # xlsx only has structural + size scenarios; 4+4 = 11 scenarios
    result = se.select_scenarios("xlsx", count=999)
    assert len(result) <= len(COMPLEXITY_CATALOG)


def test_select_empty_format_returns_list(se):
    result = se.select_scenarios("xyz_unknown")
    assert isinstance(result, list)
    assert result == []


# ─── Noise injection (A02) ────────────────────────────────────────────────────

def test_noise_injection():
    se = ScenarioEngine(seed=1)
    sc = COMPLEXITY_CATALOG["A02"]
    content = "TC: 12345678901 end"
    result = se.apply_text_scenario(content, sc, "12345678901")
    assert "12345678901" not in result, "Clean value must not appear verbatim after A02"
    raw_digits = re.sub(r"[^0-9]", "", result)
    assert "12345678901" in raw_digits, "Digits of clean value must still be present"


def test_noise_injection_inserts_syllables():
    se = ScenarioEngine(seed=5)
    sc = COMPLEXITY_CATALOG["A02"]
    result = se.apply_text_scenario("12345678901", sc, "12345678901")
    assert len(result) > 11, "Noise injection must lengthen the value"
    assert re.sub(r"[^0-9]", "", result) == "12345678901"


# ─── Line break split (A03) ───────────────────────────────────────────────────

def test_line_break_split():
    se = ScenarioEngine(seed=42)
    sc = COMPLEXITY_CATALOG["A03"]
    result = se.apply_text_scenario("card: 5324781234565678", sc, "5324781234565678")
    assert "\n" in result, "A03 must introduce a newline"


def test_line_break_split_preserves_digits():
    se = ScenarioEngine(seed=42)
    sc = COMPLEXITY_CATALOG["A03"]
    val = "5324781234565678"
    result = se.apply_text_scenario(val, sc, val)
    digits = re.sub(r"[^0-9]", "", result)
    assert digits == val, "A03 must preserve all digits"


def test_line_break_split_short_value_unchanged():
    se = ScenarioEngine(seed=1)
    sc = COMPLEXITY_CATALOG["A03"]
    content = "AB"
    result = se.apply_text_scenario(content, sc, content)
    assert result == content, "A03 must leave values shorter than 3 chars unchanged"


# ─── Whitespace flood (A04) ───────────────────────────────────────────────────

def test_whitespace_flood():
    se = ScenarioEngine(seed=10)
    sc = COMPLEXITY_CATALOG["A04"]
    content = "TC: 12345678901"
    result = se.apply_text_scenario(content, sc, "12345678901")
    assert result.count(" ") + result.count("\t") > content.count(" ") + content.count("\t"), (
        "A04 must add whitespace"
    )


def test_whitespace_flood_preserves_value():
    se = ScenarioEngine(seed=3)
    sc = COMPLEXITY_CATALOG["A04"]
    val = "12345678901"
    result = se.apply_text_scenario(val, sc, val)
    assert val in result, "A04 must keep the original value, just padded"


# ─── Unicode lookalike (A05) ──────────────────────────────────────────────────

def test_unicode_lookalike():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A05"]
    result = se.apply_text_scenario("12345678901", sc, "12345678901")
    assert result != "12345678901", "A05 must change ASCII digits to fullwidth"
    assert any(ord("０") <= ord(c) <= ord("９") for c in result), (
        "A05 result must contain fullwidth digits"
    )


def test_unicode_lookalike_all_digits_converted():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A05"]
    val = "12345678901"
    result = se.apply_text_scenario(val, sc, val)
    for c in result:
        assert ord("０") <= ord(c) <= ord("９"), f"Unexpected char in A05 result: {c!r}"


# ─── Reversed segments (A06) ──────────────────────────────────────────────────

def test_reversed_segments_16digit():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A06"]
    val = "5324781234565678"
    result = se.apply_text_scenario(val, sc, val)
    assert result != val, "A06 must change a 16-digit value"
    # segments: 5324 7812 3456 5678 → reversed → 5678 3456 7812 5324
    expected = "5678 3456 7812 5324"
    assert result == expected, f"A06 reversed segments wrong: {result!r}"


def test_reversed_segments_non16_unchanged():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A06"]
    val = "12345678901"  # 11 digits, not 16
    result = se.apply_text_scenario(val, sc, val)
    assert result == val, "A06 must leave non-16-digit values unchanged"


# ─── Partial masking (A08) ────────────────────────────────────────────────────

def test_partial_masking():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A08"]
    result = se.apply_text_scenario("5324781234565678", sc, "5324781234565678")
    assert "*" in result, "A08 must introduce masking stars"
    assert result[:4] == "5324", "A08 must preserve first 4 chars"


def test_partial_masking_preserves_last4():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A08"]
    val = "5324781234565678"
    result = se.apply_text_scenario(val, sc, val)
    assert result[-4:] == "5678", "A08 must preserve last 4 chars"


def test_partial_masking_short_value_unchanged():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A08"]
    val = "12345678"  # 8 chars, not > 8
    result = se.apply_text_scenario(val, sc, val)
    assert result == val, "A08 must leave values of 8 or fewer chars unchanged"


# ─── Comment embedding (A07) ──────────────────────────────────────────────────

def test_comment_embedding():
    se = ScenarioEngine()
    sc = COMPLEXITY_CATALOG["A07"]
    content = "TC: 12345678901\nother line"
    result = se.apply_text_scenario(content, sc, "12345678901")
    lines_with_value = [l for l in result.split("\n") if "12345678901" in l]
    assert all(l.lstrip().startswith("#") for l in lines_with_value), (
        "A07 must embed value lines in comments"
    )


# ─── Scenario metadata ────────────────────────────────────────────────────────

def test_get_scenario_metadata():
    se = ScenarioEngine()
    scenarios = [COMPLEXITY_CATALOG["A02"], COMPLEXITY_CATALOG["B01"]]
    meta = se.get_scenario_metadata(scenarios)
    assert set(meta["ids"]) == {"A02", "B01"}
    assert set(meta["codes"]) == {"noise_injection", "deep_nesting"}
    assert "text" in meta["categories"]
    assert "structural" in meta["categories"]


def test_apply_unknown_code_returns_content():
    se = ScenarioEngine()
    fake_scenario = {"code": "nonexistent_code", "category": "text", "id": "Z99"}
    result = se.apply_text_scenario("hello world", fake_scenario, "hello")
    assert result == "hello world"
