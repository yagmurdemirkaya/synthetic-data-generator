import random
import secrets
import string
import base64
from typing import Optional

from faker import Faker


class DataPrimitives:
    def __init__(self, locale: str = "tr_TR", seed: Optional[int] = None):
        self.fake = Faker(locale)
        if seed is not None:
            Faker.seed(seed)
            random.seed(seed)

    def tc_kimlik(self) -> str:
        first_nine = [random.randint(1, 9)] + [random.randint(0, 9) for _ in range(8)]
        odd = sum(first_nine[i] for i in range(0, 9, 2))
        even = sum(first_nine[i] for i in range(1, 8, 2))
        tenth = (odd * 7 - even) % 10
        eleventh = sum(first_nine + [tenth]) % 10
        return "".join(map(str, first_nine + [tenth, eleventh]))

    def credit_card(self, card_type: str = "visa") -> str:
        return self.fake.credit_card_number(card_type)

    def iban(self) -> str:
        return self.fake.iban()

    def phone_tr(self) -> str:
        return (
            f"05{random.randint(0, 9)}{random.randint(0, 9)} "
            f"{random.randint(100, 999)} "
            f"{random.randint(10, 99)} "
            f"{random.randint(10, 99)}"
        )

    def email(self) -> str:
        return self.fake.email()

    def full_name(self) -> str:
        return self.fake.name()

    def address_tr(self) -> str:
        return self.fake.address()

    def api_key(self, prefix: str = "sk", length: int = 32) -> str:
        chars = string.ascii_lowercase + string.digits
        return f"{prefix}_{''.join(secrets.choice(chars) for _ in range(length))}"

    def aws_access_key(self) -> str:
        return f"AKIA{self.fake.sha256()[:16].upper()}"

    def aws_secret_key(self) -> str:
        return self.fake.sha256()[:40]

    def stripe_key(self, live: bool = True) -> str:
        env = "live" if live else "test"
        return f"sk_{env}_{self.fake.sha256()[:24]}"

    def jwt_token(self) -> str:
        h = base64.b64encode(b'{"alg":"HS256","typ":"JWT"}').decode().rstrip("=")
        payload = f'{{"sub":"user_{random.randint(1, 9999)}","exp":9999999999}}'.encode()
        p = base64.b64encode(payload).decode().rstrip("=")
        s = base64.b64encode(self.fake.sha256()[:32].encode()).decode().rstrip("=")
        return f"{h}.{p}.{s}"

    def database_url(self, dialect: str = "postgresql") -> str:
        return f"{dialect}://admin:{self.fake.password()}@{self.fake.ipv4()}:5432/production"

    def password(self, length: int = 16) -> str:
        return self.fake.password(length=length, special_chars=True)

    def ipv4(self) -> str:
        return self.fake.ipv4()

    def cvv(self) -> str:
        return str(random.randint(100, 999))

    def card_expiry(self) -> str:
        return f"{random.randint(1, 12):02d}/{random.randint(25, 30)}"


# Backward-compatible module-level functions used by existing generators
def generate_tc_kimlik() -> str:
    dp = DataPrimitives()
    return dp.tc_kimlik()


def generate_iban(country: str = "TR") -> str:
    dp = DataPrimitives()
    return dp.iban()


def generate_credit_card() -> str:
    dp = DataPrimitives()
    return dp.credit_card()


def generate_phone_tr() -> str:
    dp = DataPrimitives()
    return dp.phone_tr()


def generate_email(fake: Optional[Faker] = None) -> str:
    if fake:
        return fake.email()
    return DataPrimitives().email()


def generate_full_name(fake: Optional[Faker] = None) -> str:
    if fake:
        return fake.name()
    return DataPrimitives().full_name()


def generate_address(fake: Optional[Faker] = None) -> str:
    if fake:
        return fake.address().replace("\n", ", ")
    return DataPrimitives().address_tr().replace("\n", ", ")


def generate_date_of_birth(fake: Optional[Faker] = None) -> str:
    f = fake or Faker("tr_TR")
    return f.date_of_birth(minimum_age=18, maximum_age=80).strftime("%d.%m.%Y")
