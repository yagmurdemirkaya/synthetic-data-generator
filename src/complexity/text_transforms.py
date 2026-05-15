"""
Text-level complexity transforms (Category A).
"""
import random
import string


_LOOKALIKE = {
    "0": "О",  # Cyrillic O
    "1": "１",  # fullwidth 1
    "2": "２",
    "3": "３",
    "4": "４",
    "5": "５",
    "6": "６",
    "7": "７",
    "8": "８",
    "9": "９",
    "a": "а",  # Cyrillic a
    "e": "е",  # Cyrillic e
    "o": "о",  # Cyrillic o
}

_NOISE_WORDS = ["xkq", "tmp", "ref", "zz", "##", "??", "~~"]


class TextTransforms:
    def concatenated(self, value: str) -> str:
        """Remove all separators so segments are glued together."""
        return value.replace(" ", "").replace("-", "").replace("/", "")

    def noise_injection(self, value: str) -> str:
        """Insert random noise tokens between characters."""
        parts = list(value)
        noise = random.choice(_NOISE_WORDS)
        pos = random.randint(1, max(1, len(parts) - 1))
        parts.insert(pos, noise)
        return "".join(parts)

    def line_break_split(self, value: str) -> str:
        """Split the value across 2–4 lines at random positions."""
        if len(value) < 4:
            return value
        splits = sorted(random.sample(range(1, len(value)), k=min(3, len(value) - 1)))
        segments = []
        prev = 0
        for s in splits:
            segments.append(value[prev:s])
            prev = s
        segments.append(value[prev:])
        return "\n".join(segments)

    def whitespace_flood(self, value: str) -> str:
        """Pad each character with random whitespace."""
        padded = []
        for ch in value:
            pad = " " * random.randint(1, 4)
            padded.append(ch + pad)
        return "".join(padded).strip()

    def unicode_lookalike(self, value: str) -> str:
        """Replace some characters with Unicode lookalikes."""
        result = []
        for ch in value:
            if ch in _LOOKALIKE and random.random() < 0.4:
                result.append(_LOOKALIKE[ch])
            else:
                result.append(ch)
        return "".join(result)

    def reversed_segments(self, value: str) -> str:
        """Split on spaces/dashes and reverse the segment order."""
        sep = " " if " " in value else "-"
        parts = value.split(sep)
        if len(parts) > 1:
            return sep.join(reversed(parts))
        mid = len(value) // 2
        return value[mid:] + value[:mid]

    def comment_embedding(self, value: str, style: str = "hash") -> str:
        """Wrap value in a comment syntax."""
        if style == "hash":
            return f"# {value}"
        if style == "double_slash":
            return f"// {value}"
        return f"/* {value} */"

    def partial_masking(self, value: str) -> str:
        """Mask the middle portion with asterisks."""
        clean = value.replace(" ", "")
        if len(clean) < 6:
            return value
        keep = max(2, len(clean) // 4)
        masked = clean[:keep] + "*" * (len(clean) - keep * 2) + clean[-keep:]
        return masked

    def label_mismatch(self, value: str) -> str:
        """Prepend a misleading label."""
        wrong_labels = ["Email:", "URL:", "IP Adresi:", "Ürün Kodu:", "Sipariş No:"]
        return f"{random.choice(wrong_labels)} {value}"

    def language_mix(self, value: str) -> str:
        """Prefix with a mixed Turkish/English label."""
        labels = [
            "TC Kimlik / National ID:",
            "IBAN / Bank Account:",
            "Kredi Kartı / Credit Card:",
            "Telefon / Phone:",
        ]
        return f"{random.choice(labels)} {value}"
