import pytest

from src.complexity.text_transforms import TextTransforms
from src.complexity.encoding_transforms import EncodingTransforms
from src.core.data_primitives import generate_tc_kimlik, generate_iban, generate_credit_card


def test_tc_kimlik_length():
    tc = generate_tc_kimlik()
    assert len(tc) == 11
    assert tc.isdigit()
    assert tc[0] != "0"


def test_iban_format():
    iban = generate_iban()
    assert iban.startswith("TR")
    assert len(iban) == 26


def test_credit_card_format():
    cc = generate_credit_card()
    assert len(cc.replace(" ", "")) == 16


def test_text_transforms():
    t = TextTransforms()
    val = "12345678901"
    assert t.concatenated(val) == val.replace(" ", "")
    assert "\n" in t.line_break_split(val)
    assert "*" in t.partial_masking(val)


def test_encoding_transforms():
    e = EncodingTransforms()
    val = "12345678901"
    assert e.base64_payload(val).startswith("b64:")
    assert e.hex_encoding(val) == val.encode("utf-8").hex()


def test_bom_injection_length():
    e = EncodingTransforms()
    val = "hello"
    result = e.bom_injection(val)
    assert len(result) > len(val)
