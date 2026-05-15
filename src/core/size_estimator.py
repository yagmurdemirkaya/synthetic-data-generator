"""
Estimates how many records are needed to hit a target file size,
and pads generated files to that size via content replication.

Why replication: text generators apply scenarios to the entire content string
(O(n*m) for n=file bytes, m=sensitive values). At 580K records for 100 MB CSV
that's ~2.9M str.replace() calls on a 100 MB string — hours of work.
Instead we generate a fast seed batch and replicate it to fill the target.
"""
from pathlib import Path

_BYTES_PER_RECORD = {
    "txt":  280,
    "csv":  180,
    "json": 450,
    "xml":  520,
    "yaml": 320,
    "log":  200,
    "docx": 600,
    "xlsx": 150,
    "pdf":  800,
    "py":   120,
    "js":   110,
    "sql":  160,
    "env":   80,
    "ini":   70,
}

_SCENARIO_MULTIPLIERS = {
    "D01": 8.0,
    "D03": 1.0,
    "D04": 5.0,
    "A02": 1.3,
    "B04": 2.0,
}

# Max records to generate as seed before padding to target size.
# Text scenario application is O(n^2) in record count (re.sub on growing content),
# so these caps keep generation under ~10s even with text scenarios selected.
_SEED_MAX = {
    "txt":   500,
    "csv":   500,
    "json":  500,
    "xml":   500,
    "yaml":  500,
    "log":   500,
    "docx":  100,
    "xlsx": 2_000,
    "pdf":    50,
    "py":    500,
    "js":    500,
    "sql":   500,
    "env":   500,
    "ini":   500,
}

_MIN_RECORDS = 5


class SizeEstimator:
    def estimate_record_count(self, target_bytes: int, file_format: str,
                              scenarios: list) -> int:
        """
        Estimates records needed to reach target_bytes.
        Returns the theoretical count (may exceed seed max).
        Use for display; actual generation uses effective_seed_count().
        """
        baseline = _BYTES_PER_RECORD.get(file_format, 200)

        multiplier = 1.0
        for sc in scenarios:
            sc_id = sc["id"] if isinstance(sc, dict) else str(sc)
            if sc_id in _SCENARIO_MULTIPLIERS:
                multiplier = max(multiplier, _SCENARIO_MULTIPLIERS[sc_id])

        adjusted = baseline * multiplier
        count = int(target_bytes / adjusted)
        return max(_MIN_RECORDS, count)

    def effective_seed_count(self, target_bytes: int, file_format: str,
                             scenarios: list) -> int:
        """
        Returns the actual record count to generate before padding.
        Capped per format to keep generation fast.
        """
        estimated = self.estimate_record_count(target_bytes, file_format, scenarios)
        seed_max = _SEED_MAX.get(file_format, 5_000)
        return max(_MIN_RECORDS, min(estimated, seed_max))

    def pad_file_to_target(self, file_path: Path, target_bytes: int) -> None:
        """
        Appends seed content repeatedly until file reaches target_bytes.
        Binary-safe; works for all formats.
        """
        current = file_path.stat().st_size
        if current >= target_bytes:
            return
        seed = file_path.read_bytes()
        if not seed:
            return
        with open(file_path, "ab") as fh:
            written = current
            while written < target_bytes:
                remaining = target_bytes - written
                chunk = seed[: min(len(seed), remaining)]
                fh.write(chunk)
                written += len(chunk)

    def format_size(self, num_bytes: int) -> str:
        if num_bytes >= 1024 ** 3:
            return f"{num_bytes / 1024 ** 3:.1f} GB"
        if num_bytes >= 1024 ** 2:
            return f"{num_bytes / 1024 ** 2:.1f} MB"
        if num_bytes >= 1024:
            return f"{num_bytes / 1024:.1f} KB"
        return f"{num_bytes} B"
