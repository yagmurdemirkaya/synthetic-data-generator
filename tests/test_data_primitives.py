import re

import pytest

from src.core.data_primitives import DataPrimitives


@pytest.fixture(scope="module")
def dp():
    return DataPrimitives(seed=42)


def test_tc_kimlik_checksum():
    dp = DataPrimitives(seed=42)
    for _ in range(100):
        tc = dp.tc_kimlik()
        digits = list(map(int, tc))
        assert len(tc) == 11, f"TC length must be 11: {tc}"
        assert digits[0] != 0, f"TC first digit must not be 0: {tc}"
        odd = sum(digits[i] for i in range(0, 9, 2))
        even = sum(digits[i] for i in range(1, 8, 2))
        assert (odd * 7 - even) % 10 == digits[9], f"TC checksum d10 failed: {tc}"
        assert sum(digits[:10]) % 10 == digits[10], f"TC checksum d11 failed: {tc}"


def test_tc_kimlik_is_digits_only():
    dp = DataPrimitives(seed=1)
    for _ in range(20):
        tc = dp.tc_kimlik()
        assert tc.isdigit(), f"TC must be all digits: {tc}"


def test_tc_kimlik_uniqueness():
    dp = DataPrimitives(seed=7)
    values = {dp.tc_kimlik() for _ in range(50)}
    assert len(values) > 40, "Expected mostly unique TC values"


def test_credit_card_length():
    dp = DataPrimitives()
    for _ in range(20):
        card = re.sub(r"[\s\-]", "", dp.credit_card())
        assert 13 <= len(card) <= 19, f"Card length {len(card)} out of range: {card}"


def test_credit_card_is_digits():
    dp = DataPrimitives()
    for _ in range(10):
        card = re.sub(r"[\s\-]", "", dp.credit_card())
        assert card.isdigit(), f"Card number must be digits: {card}"


def test_iban_format():
    dp = DataPrimitives()
    for _ in range(20):
        iban = re.sub(r"\s", "", dp.iban())
        assert iban.startswith("TR"), f"IBAN must start with TR: {iban}"
        assert len(iban) == 26, f"Turkish IBAN must be 26 chars: {iban}"


def test_iban_digits_after_country():
    dp = DataPrimitives()
    for _ in range(10):
        iban = re.sub(r"\s", "", dp.iban())
        assert iban[2:].isdigit(), f"IBAN chars after TR must be digits: {iban}"


def test_api_key_prefix():
    dp = DataPrimitives()
    assert dp.api_key("sk").startswith("sk_"), "api_key('sk') must start with sk_"
    assert dp.api_key("pk").startswith("pk_"), "api_key('pk') must start with pk_"
    assert dp.api_key("api").startswith("api_"), "api_key('api') must start with api_"


def test_api_key_length():
    dp = DataPrimitives()
    key = dp.api_key("sk", length=32)
    suffix = key[len("sk_"):]
    assert len(suffix) == 32, f"api_key suffix length must be 32: {key}"


def test_aws_key_format():
    dp = DataPrimitives()
    k = dp.aws_access_key()
    assert k.startswith("AKIA"), f"AWS access key must start with AKIA: {k}"
    assert len(k) == 20, f"AWS access key must be 20 chars: {k}"


def test_aws_key_uppercase():
    dp = DataPrimitives()
    for _ in range(10):
        k = dp.aws_access_key()
        assert k == k.upper(), f"AWS access key must be uppercase: {k}"


def test_stripe_key_live():
    dp = DataPrimitives()
    key = dp.stripe_key(live=True)
    assert key.startswith("sk_live_"), f"Live stripe key must start with sk_live_: {key}"


def test_stripe_key_test():
    dp = DataPrimitives()
    key = dp.stripe_key(live=False)
    assert key.startswith("sk_test_"), f"Test stripe key must start with sk_test_: {key}"


def test_phone_tr_format():
    dp = DataPrimitives()
    for _ in range(20):
        phone = dp.phone_tr()
        digits = re.sub(r"\D", "", phone)
        assert digits.startswith("05"), f"TR phone must start with 05: {phone}"
        assert len(digits) == 11, f"TR phone must be 11 digits: {phone}"


def test_email_has_at_sign():
    dp = DataPrimitives()
    for _ in range(20):
        email = dp.email()
        assert "@" in email, f"Email must contain @: {email}"
        assert "." in email.split("@")[1], f"Email domain must contain dot: {email}"


def test_seeded_produces_valid_tc():
    """Seeded DataPrimitives must still produce valid TCs for any seed."""
    for s in [1, 42, 100, 999]:
        dp = DataPrimitives(seed=s)
        tc = dp.tc_kimlik()
        assert len(tc) == 11 and tc.isdigit(), f"Seeded TC invalid with seed={s}: {tc}"


def test_cvv_range():
    dp = DataPrimitives()
    for _ in range(20):
        cvv = dp.cvv()
        assert cvv.isdigit(), f"CVV must be digits: {cvv}"
        assert 100 <= int(cvv) <= 999, f"CVV must be 3 digits: {cvv}"


def test_jwt_token_structure():
    dp = DataPrimitives()
    token = dp.jwt_token()
    parts = token.split(".")
    assert len(parts) == 3, f"JWT must have 3 dot-separated parts: {token}"
