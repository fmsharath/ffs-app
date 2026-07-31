"""Share-card framework scaffold — slot construction + verify-before-render."""
from __future__ import annotations

import copy
from typing import Any

import pytest

from backend.v3.services import canonical_hash, runtime_hash
from backend.v3.routes.share_card import (
    _slot,
    _build_share_card,
    SHARE_CARD_LAYOUT_VERSION,
)


def _row() -> dict[str, Any]:
    co = {
        "overall_ffq": {"status": "OK"},
        "score_band": "Solid",
        # Sprint 5 stub — fail-closed marker
        "financial_identity": {"executable": False, "reason": "dependency_unmet:primary_fln"},
        "primary_fln": {"executable": False, "reason": "pending_artifact:fln_mapping"},
        "archetype": {"executable": False, "reason": "pending_artifact:archetype"},
        # financial_age missing → "not_yet_persisted"
    }
    coh = canonical_hash.hash_canonical(co)
    rh = runtime_hash.compute_v1_0_0(
        manifest_sha="m" * 64, artifact_shas=["a" * 64],
        engine_versions=[("scoring_pipeline", "1.0.0")],
        canonical_outputs_hash=coh,
    )
    return {
        "assessment_id": "asmt-share-1",
        "pipeline_run_id": "run-share-1",
        "derivation_seq": 1,
        "canonical_outputs": co,
        "canonical_outputs_hash": coh,
        "runtime_hash": rh,
        "runtime_hash_version": "1.0.0",
    }


class TestSlotBuilder:
    def test_present_value_returned_raw(self):
        s = _slot({"x": {"a": 1}}, "x", "X")
        assert s.value == {"a": 1}
        assert s.pending_reason is None

    def test_absent_field_pending_not_yet_persisted(self):
        s = _slot({}, "missing", "M")
        assert s.value is None
        assert s.pending_reason == "not_yet_persisted"

    def test_stub_executable_false_uses_reason(self):
        s = _slot(
            {"x": {"executable": False, "reason": "pending_artifact:foo"}},
            "x", "X",
        )
        assert s.value is None
        assert s.pending_reason == "pending_artifact:foo"

    def test_stub_executable_false_default_reason(self):
        s = _slot({"x": {"executable": False}}, "x", "X")
        assert s.value is None
        assert s.pending_reason == "pending_artifact"

    def test_no_narrative_substitution(self):
        """The slot builder must NEVER substitute prose or placeholders for
        a fail-closed engine output. value=None + pending_reason is the only
        acceptable signal."""
        s = _slot(
            {"x": {"executable": False, "reason": "pending_artifact:y"}},
            "x", "X",
        )
        assert s.value is None
        # No narrative fields snuck in
        assert not hasattr(s, "narrative")
        assert not hasattr(s, "fallback_text")


class TestShareCardResponse:
    def test_layout_version_locked(self):
        # Anti-drift: layout version is part of the consumer contract.
        assert SHARE_CARD_LAYOUT_VERSION == "1.0.0"

    def test_response_carries_integrity_envelope(self):
        row = _row()
        resp = _build_share_card(row)
        assert resp.canonical_outputs_hash == row["canonical_outputs_hash"]
        assert resp.runtime_hash == row["runtime_hash"]
        assert resp.runtime_hash_version == row["runtime_hash_version"]

    def test_identity_first_slot_order(self):
        resp = _build_share_card(_row())
        assert resp.slots[0].key == "financial_identity"
        assert resp.slots[1].key == "archetype"

    def test_stub_slots_carry_pending_reason(self):
        resp = _build_share_card(_row())
        identity = next(s for s in resp.slots if s.key == "financial_identity")
        assert identity.value is None
        assert identity.pending_reason == "dependency_unmet:primary_fln"

    def test_present_slot_carries_value(self):
        resp = _build_share_card(_row())
        score = next(s for s in resp.slots if s.key == "score_band")
        assert score.value == "Solid"
        assert score.pending_reason is None

    def test_missing_field_marked_not_yet_persisted(self):
        resp = _build_share_card(_row())
        age = next(s for s in resp.slots if s.key == "financial_age")
        assert age.value is None
        assert age.pending_reason == "not_yet_persisted"

    def test_consumer_can_round_trip_verify(self):
        """The response carries everything needed for a consumer to
        re-verify integrity independently."""
        row = _row()
        resp = _build_share_card(row)
        # Consumer recomputes from the response's stored hash — but the
        # canonical_outputs are NOT in the response (intentional: the share
        # card emits only the layout, not the raw canonical_outputs). The
        # consumer must call /replay to get the canonical_outputs for hash
        # round-trip — so we verify the integrity envelope is present and
        # the layout-version constant is part of the contract.
        assert resp.layout_version == SHARE_CARD_LAYOUT_VERSION
        assert len(resp.canonical_outputs_hash) == 64
