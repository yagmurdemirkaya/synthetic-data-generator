"""
Encoding and format complexity transforms (Category C).
"""
import base64
import random


_BOM = "﻿"


class EncodingTransforms:
    def base64_payload(self, value: str) -> str:
        encoded = base64.b64encode(value.encode("utf-8")).decode("ascii")
        return f"b64:{encoded}"

    def hex_encoding(self, value: str) -> str:
        return value.encode("utf-8").hex()

    def mixed_newlines(self, value: str) -> str:
        styles = ["\r\n", "\n", "\r"]
        return value.replace("\n", random.choice(styles))

    def bom_injection(self, value: str) -> str:
        pos = random.randint(0, len(value))
        return value[:pos] + _BOM + value[pos:]
