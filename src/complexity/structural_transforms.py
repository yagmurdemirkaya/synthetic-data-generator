"""
Structural complexity transforms (Category B).
"""
import random
from typing import Any, Dict


class StructuralTransforms:
    def deep_nesting(self, value: Any, depth: int = 12) -> Dict:
        """Wrap a value in deeply nested dict keys."""
        keys = [f"level_{i}" for i in range(depth)]
        result: Dict = {"data": value}
        for key in reversed(keys):
            result = {key: result}
        return result

    def key_obfuscation(self, data: Dict) -> Dict:
        """Replace dict keys with meaningless names."""
        replacements = ["x1", "tmp_val", "ref_code", "uid_x", "zz_field",
                        "blob", "raw_dt", "srv_ref", "obj_id", "meta_v"]
        return {replacements[i % len(replacements)]: v for i, (k, v) in enumerate(data.items())}

    def column_shuffle(self, headers: list) -> list:
        """Return a shuffled copy of the column header list."""
        shuffled = headers[:]
        random.shuffle(shuffled)
        return shuffled
