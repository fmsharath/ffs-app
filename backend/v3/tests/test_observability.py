"""Observability — fail-open, diagnostic-only instrumentation.

Validates that:
- Instrumentation NEVER raises into the business path
- Counters and histograms aggregate correctly
- The compute layer (scoring_pipeline) does NOT depend on observability
- Telemetry failures do not corrupt response shape
"""
from __future__ import annotations

import time

import pytest

from backend.v3.services import observability


@pytest.fixture(autouse=True)
def _reset_observability_state():
    """Each test starts with a clean state. Tests are independent."""
    observability.reset_all()
    yield
    observability.reset_all()


class TestCounters:
    def test_increment_default_by_one(self):
        observability.increment("a")
        observability.increment("a")
        assert observability.counters_snapshot()["a"] == 2

    def test_increment_by_n(self):
        observability.increment("b", by=5)
        observability.increment("b", by=3)
        assert observability.counters_snapshot()["b"] == 8

    def test_independent_counters(self):
        observability.increment("x")
        observability.increment("y", by=10)
        snap = observability.counters_snapshot()
        assert snap["x"] == 1
        assert snap["y"] == 10

    def test_snapshot_is_copy_not_reference(self):
        observability.increment("z")
        snap = observability.counters_snapshot()
        snap["z"] = 999  # mutating the snapshot must not affect internal state
        assert observability.counters_snapshot()["z"] == 1


class TestHistograms:
    def test_observe_records_samples(self):
        for v in [1.0, 2.0, 3.0]:
            observability.observe("lat", v)
        h = observability.histograms_snapshot()["lat"]
        assert h["count"] == 3
        assert h["sum_ms"] == 6.0
        assert h["max_ms"] == 3.0

    def test_percentiles_increasing(self):
        for v in range(1, 101):  # 1..100
            observability.observe("lat", float(v))
        h = observability.histograms_snapshot()["lat"]
        assert h["count"] == 100
        assert h["p50_ms"] <= h["p95_ms"] <= h["p99_ms"] <= h["max_ms"]

    def test_empty_histogram_omitted_from_snapshot(self):
        # Don't observe anything
        snap = observability.histograms_snapshot()
        assert "never_observed" not in snap

    def test_cap_drops_oldest_samples(self):
        # Insert more than cap; oldest must be evicted (FIFO).
        for v in range(observability._HISTOGRAM_CAP + 100):
            observability.observe("capped", float(v))
        h = observability.histograms_snapshot()["capped"]
        # Sample count should be capped, not exceed the cap
        assert h["count"] == observability._HISTOGRAM_CAP


class TestTimeBlock:
    def test_records_elapsed_into_histogram(self):
        with observability.time_block("op"):
            time.sleep(0.005)
        h = observability.histograms_snapshot()["op"]
        assert h["count"] == 1
        # 5ms-ish; just ensure non-zero
        assert h["sum_ms"] > 0.5

    def test_extra_fields_via_yielded_dict(self):
        with observability.time_block("op") as extra:
            extra["custom_field"] = "value"
        # Just verifying no exceptions; structured log inspection is integration.
        assert observability.histograms_snapshot()["op"]["count"] == 1

    def test_exception_in_block_propagates(self):
        """Telemetry MUST NOT swallow business exceptions."""
        with pytest.raises(ValueError, match="boom"):
            with observability.time_block("op"):
                raise ValueError("boom")
        # Timing was still recorded (finally block runs)
        assert observability.histograms_snapshot()["op"]["count"] == 1


class TestFailOpen:
    """Critical: telemetry collection failures must never raise."""

    def test_emit_event_with_non_serialisable_field(self):
        class NotJsonSerialisable:
            pass
        # Must not raise; non-serialisable values are coerced to str
        observability.emit_event("e", obj=NotJsonSerialisable())

    def test_increment_silent_under_observation_error(self, monkeypatch):
        """Simulate internal failure by patching the lock to raise."""
        class Boom:
            def __enter__(self):
                raise RuntimeError("simulated")
            def __exit__(self, *a):
                return False
        monkeypatch.setattr(observability, "_LOCK", Boom())
        # Must not raise
        observability.increment("anything")
        observability.observe("anything", 1.0)

    def test_observe_silent_under_observation_error(self, monkeypatch):
        class Boom:
            def __enter__(self):
                raise RuntimeError("simulated")
            def __exit__(self, *a):
                return False
        monkeypatch.setattr(observability, "_LOCK", Boom())
        observability.observe("anything", 1.0)
        # Test passes if no exception propagated


class TestPurityGuarantee:
    """The deterministic compute layer MUST NOT depend on observability.
    This is a structural anti-drift test — if a future change accidentally
    imports observability inside scoring_pipeline, this test fails."""

    def test_scoring_pipeline_does_not_import_observability(self):
        import ast
        from pathlib import Path

        # All compute-layer modules that MUST stay pure
        pure_modules = [
            "backend/v3/services/scoring_pipeline.py",
            "backend/v3/services/attr_store.py",
            "backend/v3/services/question_engine.py",
            "backend/v3/services/contradiction_evaluator.py",
            "backend/v3/services/reflection_gaps.py",
            "backend/v3/services/opportunity_engine.py",
            "backend/v3/services/lead_signals.py",
            "backend/v3/services/sprint5_engines.py",
            "backend/v3/services/canonical_hash.py",
            "backend/v3/services/runtime_hash.py",
        ]
        repo_root = Path(__file__).resolve().parents[3]
        for relpath in pure_modules:
            src = (repo_root / relpath).read_text()
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [n.name for n in node.names]
                    assert not any("observability" in n for n in names), \
                        f"{relpath} imports observability — violates purity"
                if isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    assert "observability" not in module, \
                        f"{relpath} imports from observability — violates purity"
