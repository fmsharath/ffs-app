"""Product Validation dashboard aggregation — pure-function tests.

Deliberately narrow: only the pure helpers (bucketing, rate math). Full
Mongo-driven aggregation is smoke-tested against the live preview URL
in the finish log — kept out of the pytest baseline to preserve determinism.
"""
from __future__ import annotations

import pytest

from backend.v3.services.analytics import _bucket_display_order


class TestBucketing:
    @pytest.mark.parametrize("n,expected", [
        (-1, "Q0 (never answered)"),
        (0,  "Q0 (never answered)"),
        (1,  "Q1-6"),
        (6,  "Q1-6"),
        (7,  "Q7-12"),
        (12, "Q7-12"),
        (13, "Q13-18"),
        (18, "Q13-18"),
        (19, "Q19-23"),
        (23, "Q19-23"),
        (24, "Q24 (finished)"),
        (99, "Q24 (finished)"),  # >24 clamps to finished bucket
    ])
    def test_bucket(self, n, expected):
        assert _bucket_display_order(n) == expected
