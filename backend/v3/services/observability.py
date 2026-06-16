"""V3 observability — diagnostic-only, fail-open instrumentation.

Strict rules enforced by this module:
- **Diagnostic only.** Metrics/logs are NEVER inputs to scoring, Identity,
  FLN, Readiness, Archetype, Financial Age, or any other canonical output.
  This module is imported only by the route layer; the deterministic
  compute layer (`services/scoring_pipeline.py`) MUST NOT import this.
- **Fail-open.** Every instrumentation primitive catches all exceptions
  internally. A failure in telemetry collection MUST NEVER alter
  assessment results, raise into the business path, or change response
  shape.
- **Read-only telemetry.** No mutation of canonical_outputs, no derived
  signals, no behavioural inference. Time + counters + structured logs only.

The expectation is that a future production deployment swaps the in-process
counters for Prometheus/OpenTelemetry exporters without touching call sites.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from typing import Any, Iterator

_log = logging.getLogger("ffq.v3.obs")

# In-process counters — atomic-enough for the instrumentation use case
# (Python's GIL serialises the dict increments). For production, swap for
# Prometheus client; the public API of this module does NOT change.
_LOCK = threading.Lock()
_COUNTERS: dict[str, int] = defaultdict(int)
_HISTOGRAMS: dict[str, list[float]] = defaultdict(list)

# Soft cap on histogram retention to keep memory bounded under sustained
# load. The cap is diagnostic, not behavioural — exceeding it drops the
# oldest samples (FIFO). Real prod swaps this for Prometheus histograms.
_HISTOGRAM_CAP: int = 2048


def increment(counter_name: str, by: int = 1) -> None:
    """Fail-open counter increment."""
    try:
        with _LOCK:
            _COUNTERS[counter_name] += by
    except Exception:
        _log.debug("observability.increment failed", exc_info=True)


def observe(histogram_name: str, value: float) -> None:
    """Fail-open histogram observation (records a sample)."""
    try:
        with _LOCK:
            samples = _HISTOGRAMS[histogram_name]
            samples.append(value)
            if len(samples) > _HISTOGRAM_CAP:
                # Drop oldest. Diagnostic only — sample loss is acceptable.
                del samples[: len(samples) - _HISTOGRAM_CAP]
    except Exception:
        _log.debug("observability.observe failed", exc_info=True)


def emit_event(event_name: str, **fields: Any) -> None:
    """Fail-open structured log emission. Fields are JSON-serialised so
    log aggregators can index them. Non-serialisable fields are coerced
    to str()."""
    try:
        payload = {"event": event_name}
        for k, v in fields.items():
            try:
                json.dumps(v)
                payload[k] = v
            except (TypeError, ValueError):
                payload[k] = str(v)
        _log.info(json.dumps(payload, sort_keys=True, separators=(",", ":")))
    except Exception:
        # Even the fallback failed — swallow. NEVER affect business path.
        pass


@contextmanager
def time_block(histogram_name: str, **event_fields: Any) -> Iterator[dict[str, Any]]:
    """Fail-open timing context manager.

    Records elapsed milliseconds into `histogram_name` and emits a
    structured event with `elapsed_ms` + any caller-provided fields.

    Yields a mutable dict so callers can attach additional fields
    discovered during the block (e.g. result counts, statuses) without
    making the API verbose. Mutations to the dict are folded into the
    final emit_event call.

    Even if the timing layer itself raises, the wrapped business code is
    unaffected — exceptions propagate from the business block transparently;
    only telemetry collection is best-effort.
    """
    extra: dict[str, Any] = {}
    start = None
    try:
        start = time.perf_counter()
    except Exception:
        # If even perf_counter fails (it won't, but defensive), skip
        # measurement entirely and just yield.
        yield extra
        return

    try:
        yield extra
    finally:
        try:
            if start is not None:
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                observe(histogram_name, elapsed_ms)
                emit_event(histogram_name, elapsed_ms=round(elapsed_ms, 3), **extra, **event_fields)
        except Exception:
            _log.debug("observability.time_block emit failed", exc_info=True)


# ---------------------------------------------------------------------------
# Read-only snapshot accessors (for /admin/observability)
# ---------------------------------------------------------------------------
def counters_snapshot() -> dict[str, int]:
    with _LOCK:
        return dict(_COUNTERS)


def histograms_snapshot() -> dict[str, dict[str, float]]:
    """Returns p50/p95/p99/count/sum for each histogram."""
    out: dict[str, dict[str, float]] = {}
    with _LOCK:
        for name, samples in _HISTOGRAMS.items():
            if not samples:
                continue
            sorted_samples = sorted(samples)
            n = len(sorted_samples)

            def pct(p: float) -> float:
                if n == 0:
                    return 0.0
                idx = min(n - 1, int(p * n))
                return sorted_samples[idx]

            out[name] = {
                "count": n,
                "sum_ms": round(sum(sorted_samples), 3),
                "p50_ms": round(pct(0.50), 3),
                "p95_ms": round(pct(0.95), 3),
                "p99_ms": round(pct(0.99), 3),
                "max_ms": round(sorted_samples[-1], 3),
            }
    return out


def reset_all() -> None:
    """TEST-ONLY: clears counters and histograms. NEVER called in production."""
    with _LOCK:
        _COUNTERS.clear()
        _HISTOGRAMS.clear()
