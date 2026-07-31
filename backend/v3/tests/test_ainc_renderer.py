"""AINC renderer certification tests.

Sprint 6 executable scaffold — purely deterministic prose renderer.

Verifies:
  1. Determinism (same input → byte-identical output).
  2. Currently-certified engines produce prose (Sprint 3 + readiness).
  3. Stub engines produce pending_reason (no invention).
  4. Backward-compatible plug-in: hiding readiness flips its block to
     pending_reason WITHOUT changing any other block's output.
  5. Certified categorical states each have a unique template.
  6. Block-order is stable.
  7. `any_block_executable` truthiness matches the certified subset.
  8. End-to-end pipeline → renderer smoke test on a GVD CVC.
"""
from __future__ import annotations

import json
import pytest

from backend.v3.config import loader as config_loader
from backend.v3.services import ainc_renderer, canonical_hash, scoring_pipeline


@pytest.fixture(scope="module", autouse=True)
def _boot():
    config_loader.load_or_die()


def _snap_from_gvd_case(case):
    return {qid: {"normalized_score": v, "excluded_from_scoring": False, "is_na": False}
            for qid, v in case["input_responses"].items()}


def _cvc_canonical_outputs():
    """Canonical outputs for GVD CVC_001 — a real, deterministic snapshot."""
    case = config_loader.get_gvd()["cases"][0]
    result = scoring_pipeline.run_pipeline(_snap_from_gvd_case(case))
    return canonical_hash.extract_canonical_outputs(result)


# 1. Determinism -----------------------------------------------------------
class TestRendererDeterminism:
    def test_same_input_identical_output(self):
        co = _cvc_canonical_outputs()
        a = ainc_renderer.render_narrative(co)
        b = ainc_renderer.render_narrative(co)
        assert a == b

    def test_json_serialisation_stable(self):
        co = _cvc_canonical_outputs()
        rendered = ainc_renderer.render_narrative(co)
        s1 = json.dumps(rendered, sort_keys=True)
        s2 = json.dumps(rendered, sort_keys=True)
        assert s1 == s2


# 2. Certified-engine blocks render prose ----------------------------------
class TestActiveBlocksRender:
    def test_overall_score_renders(self):
        co = _cvc_canonical_outputs()
        prose, pending = ainc_renderer.render_block("overall_score", co)
        assert pending is None
        assert prose is not None
        assert "Overall FFQ score" in prose

    def test_pillar_strengths_renders(self):
        co = _cvc_canonical_outputs()
        prose, pending = ainc_renderer.render_block("pillar_strengths", co)
        assert pending is None
        assert "Highest-scoring pillars" in prose or "No pillar scores" in prose

    def test_financial_age_renders(self):
        co = _cvc_canonical_outputs()
        prose, pending = ainc_renderer.render_block("financial_age", co)
        assert pending is None
        assert "Financial-age band" in prose

    def test_behavioural_readiness_renders(self):
        co = _cvc_canonical_outputs()
        prose, pending = ainc_renderer.render_block("behavioural_readiness", co)
        assert pending is None
        assert "Behavioural readiness" in prose


# 3. Stub-engine blocks return pending ------------------------------------
class TestStubBlocksPending:
    @pytest.mark.parametrize("block_key,expected_artifact", [
        ("opening_identity", "fln_identity_mapping_v1.json"),  # gated on financial_identity
        ("primary_fln",       "reflection_gap_fln_mapping_v1.json"),
        ("growth_edges",      "reflection_gap_fln_mapping_v1.json"),
        ("age_confidence",    "financial_age_confidence_rule_v1.json"),
    ])
    def test_block_pending_with_expected_artifact(self, block_key, expected_artifact):
        co = _cvc_canonical_outputs()
        prose, pending = ainc_renderer.render_block(block_key, co)
        assert prose is None
        assert pending is not None
        assert pending == f"pending_artifact:{expected_artifact}"


# 4. Plug-in architecture: hiding readiness ONLY affects its block --------
class TestPlugInArchitecture:
    def test_deactivating_readiness_flips_only_its_block(self):
        co = _cvc_canonical_outputs()
        active_render = ainc_renderer.render_narrative(co)
        # Deactivate readiness by overwriting its canonical output.
        co_hidden = dict(co)
        co_hidden["behavioural_readiness"] = {
            "executable": False,
            "reason": "pending_artifact:readiness_composite_rule_v1.json",
        }
        hidden_render = ainc_renderer.render_narrative(co_hidden)

        # readiness block: prose → None, pending set.
        active_ready = next(b for b in active_render if b["block_key"] == "behavioural_readiness")
        hidden_ready = next(b for b in hidden_render if b["block_key"] == "behavioural_readiness")
        assert active_ready["prose"] is not None
        assert hidden_ready["prose"] is None
        assert hidden_ready["pending_reason"] == "pending_artifact:readiness_composite_rule_v1.json"

        # Every OTHER block: byte-identical between the two renders.
        for a, h in zip(active_render, hidden_render):
            if a["block_key"] == "behavioural_readiness":
                continue
            assert a == h, f"block '{a['block_key']}' changed when readiness was deactivated"

    def test_activating_a_stub_engine_flips_only_its_block(self):
        """Simulate FLN activation: overwrite primary_fln stub with executable output.
        Verify that primary_fln block flips to prose and no other block changes,
        EXCEPT growth_edges which is gated on the same engine.
        """
        co = _cvc_canonical_outputs()
        base = ainc_renderer.render_narrative(co)

        # Simulated executable FLN output (shape is deterministic; content is
        # illustrative — templates for FLN are not authored yet, so this test
        # only verifies the gate opens; template is currently `_tpl_unreachable`).
        co_with_fln = dict(co)
        co_with_fln["primary_fln"] = {
            "executable": True,
            "fln_id": "FLN_001",
        }
        # Gate opens → template runs → currently raises (unreachable).
        # This is the intended behaviour: the block is *scaffolded* not
        # *implemented*, per the "plug-in when engine activates" contract.
        # We assert the assertion is raised → confirming the scaffold reaches
        # the template site.
        with pytest.raises(AssertionError, match="blocked block reached template"):
            ainc_renderer.render_narrative(co_with_fln)


# 5. Every certified readiness state has a template ------------------------
class TestReadinessStateTemplateCoverage:
    @pytest.mark.parametrize("state_id,expected_substr", [
        ("READY_004", "Exceptional"),
        ("READY_003", "High"),
        ("READY_002", "Medium"),
        ("READY_001", "Low"),
        ("insufficient_information", "cannot be assessed"),
    ])
    def test_state_has_template(self, state_id, expected_substr):
        co = {
            "behavioural_readiness": {
                "executable": True,
                "state_id": state_id,
                "state_label": "x",
                "readiness_dim_mean": 50.0,
                "readiness_dim_scores": [50, 50, 50, 50, 50],
            }
        }
        prose, pending = ainc_renderer.render_block("behavioural_readiness", co)
        assert pending is None
        assert expected_substr in prose

    def test_unknown_state_id_fails_loud(self):
        co = {
            "behavioural_readiness": {
                "executable": True,
                "state_id": "READY_UNKNOWN",
                "state_label": "?",
                "readiness_dim_mean": 0.0,
                "readiness_dim_scores": [0, 0, 0, 0, 0],
            }
        }
        with pytest.raises(AssertionError, match="unknown readiness state_id"):
            ainc_renderer.render_block("behavioural_readiness", co)


# 6. Block order is stable ------------------------------------------------
class TestBlockOrder:
    def test_render_order_matches_declared_order(self):
        co = _cvc_canonical_outputs()
        rendered = ainc_renderer.render_narrative(co)
        assert [b["block_key"] for b in rendered] == list(ainc_renderer.BLOCK_ORDER)


# 7. any_block_executable truthiness --------------------------------------
class TestAnyBlockExecutable:
    def test_true_when_sprint3_outputs_present(self):
        co = _cvc_canonical_outputs()
        assert ainc_renderer.any_block_executable(co) is True

    def test_false_when_all_blocks_missing(self):
        assert ainc_renderer.any_block_executable({}) is False


# 8. Pipeline → renderer smoke test on all 50 GVD CVCs --------------------
class TestPipelineToRendererSmoke:
    def test_all_50_gvd_cvcs_render_active_blocks(self):
        for case in config_loader.get_gvd()["cases"]:
            snap = _snap_from_gvd_case(case)
            result = scoring_pipeline.run_pipeline(snap)
            co = canonical_hash.extract_canonical_outputs(result)
            rendered = ainc_renderer.render_narrative(co)
            by_key = {b["block_key"]: b for b in rendered}
            # 4 blocks must render on every CVC (Sprint 3 + active readiness).
            for k in ("overall_score", "pillar_strengths",
                      "financial_age", "behavioural_readiness"):
                assert by_key[k]["prose"] is not None, \
                    f"{case['cvc_id']} block '{k}' failed to render"
                assert by_key[k]["pending_reason"] is None

            # 4 blocks must remain pending on every CVC (stub engines).
            for k in ("opening_identity", "primary_fln",
                      "growth_edges", "age_confidence"):
                assert by_key[k]["prose"] is None
                assert by_key[k]["pending_reason"] is not None
                assert by_key[k]["pending_reason"].startswith("pending_artifact:")
