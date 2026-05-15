import base64
import random
import re
from typing import Optional

from config.complexity_catalog import COMPLEXITY_CATALOG

_WRONG_LABELS = ["isim", "adres", "tarih", "posta_kodu", "sira_no", "yas", "bolge", "kod"]
_EN_LABELS = ["national_id", "credit_card", "bank_account", "phone_number", "identifier", "account_no", "card_number", "id_number"]
_SYLLABLES = ["ba", "de", "ki", "mo", "sa", "te", "ya", "ze"]


class ScenarioEngine:
    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    def select_scenarios(
        self,
        file_format: str,
        count: int = None,
        specific_ids: list = None,
    ) -> list:
        if specific_ids is not None:
            return [
                COMPLEXITY_CATALOG[sid]
                for sid in specific_ids
                if sid in COMPLEXITY_CATALOG
                and file_format in COMPLEXITY_CATALOG[sid]["applicable_formats"]
            ]
        applicable = [
            s for s in COMPLEXITY_CATALOG.values()
            if file_format in s["applicable_formats"]
        ]
        if not applicable:
            return []
        if count is not None:
            return random.sample(applicable, min(count, len(applicable)))
        return random.sample(applicable, random.randint(1, min(3, len(applicable))))

    def apply_text_scenario(self, content: str, scenario: dict, sensitive_value: str) -> str:
        code = scenario["code"]

        if code == "concatenated":
            stripped = re.sub(r"\s+(" + re.escape(sensitive_value) + r")\s+", r"\1", content)
            return stripped

        if code == "noise_injection":
            noisy = ""
            for i, c in enumerate(sensitive_value):
                noisy += c
                if (i + 1) % 3 == 0 and i + 1 < len(sensitive_value):
                    noisy += random.choice(_SYLLABLES)
            return content.replace(sensitive_value, noisy)

        if code == "line_break_split":
            v = sensitive_value
            if len(v) < 3:
                return content
            pos1 = random.randint(1, len(v) - 2)
            pos2 = random.randint(pos1 + 1, len(v) - 1)
            parts = [v[:pos1], v[pos1:pos2], v[pos2:]]
            return content.replace(v, "\n".join(parts))

        if code == "whitespace_flood":
            n_left = random.randint(5, 12)
            n_right = random.randint(5, 12)
            left = "".join(random.choice([" ", "\t"]) for _ in range(n_left))
            right = "".join(random.choice([" ", "\t"]) for _ in range(n_right))
            return content.replace(sensitive_value, left + sensitive_value + right)

        if code == "unicode_lookalike":
            converted = "".join(
                chr(ord("０") + int(c)) if c.isdigit() else c
                for c in sensitive_value
            )
            return content.replace(sensitive_value, converted)

        if code == "reversed_segments":
            digits_only = re.sub(r"\D", "", sensitive_value)
            if len(digits_only) == 16:
                parts = [digits_only[i : i + 4] for i in range(0, 16, 4)]
                reversed_val = " ".join(reversed(parts))
                return content.replace(sensitive_value, reversed_val)
            elif len(digits_only) >= 8:
                mid = len(digits_only) // 2
                reversed_val = digits_only[mid:] + "-" + digits_only[:mid]
                return content.replace(sensitive_value, reversed_val)
            return content

        if code == "comment_embedding":
            lines = content.split("\n")
            result = []
            for line in lines:
                if sensitive_value in line and not line.lstrip().startswith("#"):
                    result.append("# " + line)
                else:
                    result.append(line)
            return "\n".join(result)

        if code == "partial_masking":
            v = sensitive_value
            if len(v) > 8:
                masked = v[:4] + "*" * (len(v) - 8) + v[-4:]
                return content.replace(v, masked)
            return content

        if code == "label_mismatch":
            # Matches: key: value, key = value, "key": "value", key: 'value' etc.
            pattern = (r"""(["']?)(\w+)(["']?\s*[:=]\s*["']?)"""
                       + re.escape(sensitive_value)
                       + r"""(["']?)""")
            def _replace(m):
                return m.group(1) + random.choice(_WRONG_LABELS) + m.group(3) + sensitive_value + m.group(4)
            return re.sub(pattern, _replace, content)

        if code == "language_mix":
            lines = content.split("\n")
            result = []
            for line in lines:
                result.append(line)
                if sensitive_value in line:
                    en_label = random.choice(_EN_LABELS)
                    result.append(f"{en_label}: {sensitive_value}")
            return "\n".join(result)

        if code == "hex_encoding":
            return content.replace(sensitive_value, sensitive_value.encode("utf-8").hex())

        if code == "base64_payload":
            b64 = base64.b64encode(sensitive_value.encode("utf-8")).decode("ascii")
            return content.replace(sensitive_value, b64)

        return content

    def get_scenario_metadata(self, applied: list) -> dict:
        return {
            "ids": [s["id"] for s in applied],
            "codes": [s["code"] for s in applied],
            "categories": [s["category"] for s in applied],
            "severities": [s["severity"] for s in applied],
        }

    # Backward-compatible method used by existing generators
    def apply(self, value: str, scenario_code: str) -> str:
        scenario = next(
            (s for s in COMPLEXITY_CATALOG.values() if s["code"] == scenario_code),
            None,
        )
        if scenario is None:
            return value
        return self.apply_text_scenario(value, scenario, value)
