import random
import re
from abc import ABC, abstractmethod
from pathlib import Path

from src.core.ground_truth import get_recovery_instruction


class BaseGenerator(ABC):
    def __init__(self, primitives, scenario_engine, manifest_writer, ground_truth_recorder):
        self.dp = primitives
        self.se = scenario_engine
        self.mw = manifest_writer
        self.gt = ground_truth_recorder

    def _record_and_get(self, record_id, field_name, data_type, value,
                        location_hint, scenarios) -> str:
        """
        GOLDEN RULE: record clean value FIRST, return it unchanged.
        Complexity is applied AFTER this returns.
        """
        text_scenario_ids = [s['id'] for s in scenarios if s['category'] == 'text']
        recovery = get_recovery_instruction(text_scenario_ids, data_type)
        self.gt.record(record_id, field_name, data_type, value,
                       location_hint, text_scenario_ids, recovery)
        return value  # returns CLEAN value — complexity applied outside

    def _apply_text_scenarios(self, content: str, scenarios: list,
                               sensitive_value: str) -> str:
        # C02/C03 are 'encoding' category but applied inline for text-format files.
        # Value-unchanged scenarios (A01, A04, A07, A09, A10) must run before
        # value-transforming ones (A02, A03, A05, A06, A08, C02, C03) so the
        # original value is still findable when label/context changes are applied.
        _INLINE_ENCODING = {'C02', 'C03'}
        _VALUE_UNCHANGED = {'A01', 'A04', 'A07', 'A09', 'A10'}
        eligible = [s for s in scenarios
                    if s['category'] == 'text' or s['id'] in _INLINE_ENCODING]
        eligible.sort(key=lambda s: (0 if s['id'] == 'A01'
                                     else 1 if s['id'] in _VALUE_UNCHANGED
                                     else 2))
        for scenario in eligible:
            content = self.se.apply_text_scenario(content, scenario, sensitive_value)
        return content

    def _transform_value(self, value: str, scenarios: list, data_type: str) -> str:
        """Apply text-level complexity to a single cell/field value at content-build time."""
        _SYLLABLES = ['ba', 'de', 'ki', 'mo', 'sa', 'te', 'ya', 'ze']
        scenario_ids = [s['id'] for s in scenarios]
        result = value

        if 'A02' in scenario_ids and random.random() < 0.35:
            new = ''
            count = 0
            for c in result:
                new += c
                if c.isdigit():
                    count += 1
                    if count % 3 == 0:
                        new += random.choice(_SYLLABLES)
            result = new

        if 'A03' in scenario_ids and random.random() < 0.3:
            mid = len(result) // 2
            result = result[:mid] + '\n' + result[mid:]

        if 'A04' in scenario_ids and random.random() < 0.3:
            result = '  ' + '  '.join(result) + '  '

        if 'A05' in scenario_ids and random.random() < 0.2:
            result = ''.join(chr(ord('０') + int(c)) if c.isdigit() else c for c in result)

        if 'A08' in scenario_ids and data_type == 'kredi_karti':
            digits = re.sub(r'[^0-9]', '', result)
            if len(digits) >= 8:
                result = 'XXXX-XXXX-XXXX-' + digits[-4:]

        return result

    def _apply_text_only(self, content: str, scenarios: list,
                          sensitive_value: str) -> str:
        """Text-category only, same ordering. Used by structured generators (no inline C02/C03)."""
        _VALUE_UNCHANGED = {'A01', 'A04', 'A07', 'A09', 'A10'}
        text_scenarios = [s for s in scenarios if s['category'] == 'text']
        text_scenarios.sort(key=lambda s: (0 if s['id'] == 'A01'
                                           else 1 if s['id'] in _VALUE_UNCHANGED
                                           else 2))
        for scenario in text_scenarios:
            content = self.se.apply_text_scenario(content, scenario, sensitive_value)
        return content

    def _write_with_encoding(self, path: Path, content: str, scenarios: list):
        scenario_ids = [s['id'] for s in scenarios]
        if 'C01' in scenario_ids:
            content = '# -*- coding: latin-1 -*-\n' + content
        if 'C04' in scenario_ids:
            import locale
            enc = locale.getpreferredencoding(False)
            lines = content.split('\n')
            mixed = []
            for i, line in enumerate(lines):
                mixed.append(line + ('\r\n' if i % 3 == 0 else '\n'))
            path.write_bytes(''.join(mixed).encode(enc, errors='replace'))
            return
        if 'C05' in scenario_ids:
            path.write_bytes(b'\xef\xbb\xbf' + content.encode('utf-8'))
            return
        path.write_text(content, encoding='utf-8')

    @abstractmethod
    def generate(self, output_path: Path, **kwargs) -> None:
        pass
