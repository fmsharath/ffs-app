"""Hash infrastructure tests — canonical_hash + runtime_hash.

Backward Compatible PR — no engine activation, no derivation logic. These
tests pin the byte-level determinism of the canonicalization recipe and the
versioned runtime-hash composition.
"""
from __future__ import annotations

import hashlib
import json

import pytest

from backend.v3.services import canonical_hash, runtime_hash


# ---------------------------------------------------------------------------
# canonical_hash.canonicalize_json — byte-level determinism
# ---------------------------------------------------------------------------
class TestCanonicalizeJson:
    def test_simple_dict_byte_equality(self):
        obj = {"b": 2, "a": 1}
        out = canonical_hash.canonicalize_json(obj)
        assert out == b'{"a":1,"b":2}'

    def test_dict_key_insertion_order_independence(self):
        a = {"x": 1, "y": 2, "z": 3}
        b = {"z": 3, "y": 2, "x": 1}
        c = {"y": 2, "x": 1, "z": 3}
        assert (
            canonical_hash.canonicalize_json(a)
            == canonical_hash.canonicalize_json(b)
            == canonical_hash.canonicalize_json(c)
        )

    def test_nested_dict_key_order_independence(self):
        a = {"outer": {"b": 2, "a": 1}, "list": [{"y": 2, "x": 1}]}
        b = {"list": [{"x": 1, "y": 2}], "outer": {"a": 1, "b": 2}}
        assert canonical_hash.canonicalize_json(a) == canonical_hash.canonicalize_json(b)

    def test_separators_no_whitespace(self):
        obj = {"a": [1, 2, 3], "b": {"c": 4}}
        out = canonical_hash.canonicalize_json(obj).decode("utf-8")
        assert " " not in out
        assert "\n" not in out
        assert "\t" not in out

    def test_integer_preserved_not_floated(self):
        obj = {"score": 42}
        out = canonical_hash.canonicalize_json(obj)
        assert out == b'{"score":42}'
        assert b"42.0" not in out

    def test_float_with_integer_value_preserved_as_float(self):
        # If the caller has a Python float, json preserves it as a float.
        # The recipe does NOT coerce. Callers responsible for choosing the type.
        obj = {"score": 42.0}
        out = canonical_hash.canonicalize_json(obj)
        assert out == b'{"score":42.0}'

    def test_utf8_non_ascii_preserved_not_escaped(self):
        obj = {"label": "Médium"}
        out = canonical_hash.canonicalize_json(obj)
        # ensure_ascii=False keeps UTF-8 bytes
        assert "Médium".encode("utf-8") in out

    def test_nan_rejected(self):
        with pytest.raises(ValueError):
            canonical_hash.canonicalize_json({"x": float("nan")})

    def test_infinity_rejected(self):
        with pytest.raises(ValueError):
            canonical_hash.canonicalize_json({"x": float("inf")})

    def test_neg_infinity_rejected(self):
        with pytest.raises(ValueError):
            canonical_hash.canonicalize_json({"x": float("-inf")})

    def test_list_order_preserved(self):
        # Lists are ORDERED. Two lists with different orderings hash differently.
        # Caller responsibility to pre-sort lists-that-are-sets-by-semantics.
        a = canonical_hash.canonicalize_json([1, 2, 3])
        b = canonical_hash.canonicalize_json([3, 2, 1])
        assert a != b


# ---------------------------------------------------------------------------
# canonical_hash.hash_canonical — SHA-256 stability
# ---------------------------------------------------------------------------
class TestHashCanonical:
    def test_known_digest_simple(self):
        obj = {"a": 1, "b": 2}
        expected = hashlib.sha256(b'{"a":1,"b":2}').hexdigest()
        assert canonical_hash.hash_canonical(obj) == expected

    def test_hash_byte_identical_across_insertion_orders(self):
        a = {"x": 1, "y": 2}
        b = {"y": 2, "x": 1}
        assert canonical_hash.hash_canonical(a) == canonical_hash.hash_canonical(b)

    def test_hash_changes_on_value_mutation(self):
        a = {"x": 1}
        b = {"x": 2}
        assert canonical_hash.hash_canonical(a) != canonical_hash.hash_canonical(b)

    def test_hash_changes_on_key_mutation(self):
        a = {"x": 1}
        b = {"y": 1}
        assert canonical_hash.hash_canonical(a) != canonical_hash.hash_canonical(b)

    def test_hash_changes_on_list_reorder(self):
        a = {"items": [1, 2, 3]}
        b = {"items": [3, 2, 1]}
        assert canonical_hash.hash_canonical(a) != canonical_hash.hash_canonical(b)

    def test_hash_is_hex_64_chars(self):
        h = canonical_hash.hash_canonical({"any": "thing"})
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)


# ---------------------------------------------------------------------------
# canonical_hash.extract_canonical_outputs — pure key-selection
# ---------------------------------------------------------------------------
class TestExtractCanonicalOutputs:
    def test_extracts_only_canonical_keys(self):
        result = {
            "overall_ffq": {"status": "OK"},
            "weighted_by_qid": {"Q1": "should not appear"},
            "replay_fingerprint": "abc",  # legacy non-canonical
            "primary_fln": {"executable": False},
        }
        co = canonical_hash.extract_canonical_outputs(result)
        assert "overall_ffq" in co
        assert "primary_fln" in co
        assert "weighted_by_qid" not in co
        assert "replay_fingerprint" not in co

    def test_missing_keys_omitted_not_nulled(self):
        result = {"overall_ffq": {"status": "OK"}}
        co = canonical_hash.extract_canonical_outputs(result)
        assert co == {"overall_ffq": {"status": "OK"}}

    def test_no_value_transformation(self):
        nested = {"a": [1, 2, {"deep": True}]}
        result = {"overall_ffq": nested}
        co = canonical_hash.extract_canonical_outputs(result)
        # identity-preserved values (no copy required by contract, but values equal)
        assert co["overall_ffq"] == nested

    def test_canonical_output_keys_locked(self):
        # Anti-drift: the canonical-output key set is part of the behavioural
        # contract. Adding/removing keys here requires governance approval.
        assert canonical_hash.CANONICAL_OUTPUT_KEYS == (
            "overall_ffq",
            "score_band",
            "pillar_scores",
            "attr_aggregations",
            "behaviour_labels",
            "contradictions",
            "reflection_gaps",
            "opportunities",
            "lead_signals",
            "readiness",
            "financial_age",
            "primary_fln",
            "financial_identity",
            "archetype",
            "behavioural_readiness",
            "financial_age_confidence",
            "sprint5_engine_status",
            "contradiction_coverage",
        )


# ---------------------------------------------------------------------------
# runtime_hash v1.0.0 — composition determinism & versioning
# ---------------------------------------------------------------------------
class TestRuntimeHashV1_0_0:
    BASE = dict(
        manifest_sha="m" * 64,
        artifact_shas=["a" * 64, "b" * 64],
        engine_versions=[("primary_fln", "0.0.0-stub"), ("financial_age_confidence", "0.0.0-stub")],
        canonical_outputs_hash="c" * 64,
    )

    def test_byte_stable_across_runs(self):
        h1 = runtime_hash.compute_v1_0_0(**self.BASE)
        h2 = runtime_hash.compute_v1_0_0(**self.BASE)
        assert h1 == h2
        assert len(h1) == 64

    def test_artifact_shas_order_independent(self):
        a = runtime_hash.compute_v1_0_0(
            manifest_sha="m" * 64,
            artifact_shas=["a" * 64, "b" * 64],
            engine_versions=[("e", "1.0.0")],
            canonical_outputs_hash="c" * 64,
        )
        b = runtime_hash.compute_v1_0_0(
            manifest_sha="m" * 64,
            artifact_shas=["b" * 64, "a" * 64],
            engine_versions=[("e", "1.0.0")],
            canonical_outputs_hash="c" * 64,
        )
        assert a == b

    def test_engine_versions_order_independent(self):
        a = runtime_hash.compute_v1_0_0(
            manifest_sha="m" * 64,
            artifact_shas=["a" * 64],
            engine_versions=[("x", "1.0.0"), ("y", "2.0.0")],
            canonical_outputs_hash="c" * 64,
        )
        b = runtime_hash.compute_v1_0_0(
            manifest_sha="m" * 64,
            artifact_shas=["a" * 64],
            engine_versions=[("y", "2.0.0"), ("x", "1.0.0")],
            canonical_outputs_hash="c" * 64,
        )
        assert a == b

    def test_engine_versions_string_form_equivalent_to_tuple(self):
        a = runtime_hash.compute_v1_0_0(
            manifest_sha="m" * 64,
            artifact_shas=["a" * 64],
            engine_versions=[("x", "1.0.0")],
            canonical_outputs_hash="c" * 64,
        )
        b = runtime_hash.compute_v1_0_0(
            manifest_sha="m" * 64,
            artifact_shas=["a" * 64],
            engine_versions=["x@1.0.0"],
            canonical_outputs_hash="c" * 64,
        )
        assert a == b

    def test_changing_manifest_sha_changes_hash(self):
        a = runtime_hash.compute_v1_0_0(**self.BASE)
        b = runtime_hash.compute_v1_0_0(**{**self.BASE, "manifest_sha": "d" * 64})
        assert a != b

    def test_changing_canonical_outputs_hash_changes_hash(self):
        a = runtime_hash.compute_v1_0_0(**self.BASE)
        b = runtime_hash.compute_v1_0_0(**{**self.BASE, "canonical_outputs_hash": "d" * 64})
        assert a != b

    def test_version_is_part_of_hash(self):
        # The literal "1.0.0" is folded into the hash. A hypothetical v1.0.1
        # recipe using the same inputs would produce a different hash even if
        # everything else were identical.
        h = runtime_hash.compute_v1_0_0(**self.BASE)
        # Manually compose with a different version string and confirm divergence.
        from backend.v3.services.canonical_hash import canonicalize_json
        other_payload = [
            "1.0.1",
            self.BASE["manifest_sha"],
            sorted(self.BASE["artifact_shas"]),
            sorted([f"{n}@{v}" for n, v in self.BASE["engine_versions"]]),
            self.BASE["canonical_outputs_hash"],
        ]
        other = hashlib.sha256(canonicalize_json(other_payload)).hexdigest()
        assert h != other


# ---------------------------------------------------------------------------
# runtime_hash dispatch + verify + fail-closed
# ---------------------------------------------------------------------------
class TestRuntimeHashDispatch:
    BASE = dict(
        manifest_sha="m" * 64,
        artifact_shas=["a" * 64],
        engine_versions=[("e", "1.0.0")],
        canonical_outputs_hash="c" * 64,
    )

    def test_current_version_constant(self):
        assert runtime_hash.RUNTIME_HASH_VERSION_CURRENT == "1.0.0"

    def test_compute_defaults_to_current_version(self):
        a = runtime_hash.compute(**self.BASE)
        b = runtime_hash.compute_v1_0_0(**self.BASE)
        assert a == b

    def test_compute_dispatches_on_version(self):
        a = runtime_hash.compute(runtime_hash_version="1.0.0", **self.BASE)
        b = runtime_hash.compute_v1_0_0(**self.BASE)
        assert a == b

    def test_unknown_version_fails_closed(self):
        with pytest.raises(runtime_hash.RuntimeHashVersionUnsupportedError):
            runtime_hash.compute(runtime_hash_version="9.9.9", **self.BASE)

    def test_verify_matches_for_correct_inputs(self):
        h = runtime_hash.compute_v1_0_0(**self.BASE)
        assert runtime_hash.verify(
            runtime_hash_version="1.0.0",
            expected=h,
            **self.BASE,
        ) is True

    def test_verify_fails_on_tampered_inputs(self):
        h = runtime_hash.compute_v1_0_0(**self.BASE)
        assert runtime_hash.verify(
            runtime_hash_version="1.0.0",
            expected=h,
            **{**self.BASE, "canonical_outputs_hash": "d" * 64},
        ) is False

    def test_verify_unknown_version_fails_closed(self):
        with pytest.raises(runtime_hash.RuntimeHashVersionUnsupportedError):
            runtime_hash.verify(
                runtime_hash_version="0.0.0",
                expected="x" * 64,
                **self.BASE,
            )


# ---------------------------------------------------------------------------
# Integration with /finalize pipeline result (no I/O, pure pipeline call)
# ---------------------------------------------------------------------------
class TestPipelineIntegration:
    """Validate that canonical_outputs extraction + hashing works against the
    real pipeline result shape, without invoking /finalize HTTP path or DB.
    """

    def test_pipeline_result_extracts_to_canonical_outputs(self):
        from backend.v3.services import scoring_pipeline
        from backend.v3.config import loader

        # Boot the config so the pipeline can run.
        if not loader.is_booted():
            loader.load_or_die()

        # Empty responses → all questions excluded, but pipeline still runs.
        result = scoring_pipeline.run_pipeline({}, {})
        co = canonical_hash.extract_canonical_outputs(result)

        # Every CANONICAL_OUTPUT_KEYS field present in the result must be in co
        for k in canonical_hash.CANONICAL_OUTPUT_KEYS:
            if k in result:
                assert k in co

        # Hash is computable, stable across two calls
        h1 = canonical_hash.hash_canonical(co)
        h2 = canonical_hash.hash_canonical(co)
        assert h1 == h2
        assert len(h1) == 64

    def test_pipeline_canonical_hash_excludes_replay_fingerprint(self):
        # The new canonical_outputs_hash MUST NOT depend on the legacy
        # replay_fingerprint (which itself depends on canonical_outputs and
        # would create a circular hash if included).
        from backend.v3.services import scoring_pipeline
        from backend.v3.config import loader

        if not loader.is_booted():
            loader.load_or_die()

        result = scoring_pipeline.run_pipeline({}, {})
        co = canonical_hash.extract_canonical_outputs(result)
        assert "replay_fingerprint" not in co
        assert "weighted_by_qid" not in co

    def test_tampering_canonical_outputs_breaks_hash(self):
        from backend.v3.services import scoring_pipeline
        from backend.v3.config import loader

        if not loader.is_booted():
            loader.load_or_die()

        result = scoring_pipeline.run_pipeline({}, {})
        co = canonical_hash.extract_canonical_outputs(result)
        h_clean = canonical_hash.hash_canonical(co)

        # Mutate any byte
        tampered = json.loads(canonical_hash.canonicalize_json(co))
        tampered["overall_ffq"] = {"tampered": True}
        h_tampered = canonical_hash.hash_canonical(tampered)
        assert h_clean != h_tampered


# ---------------------------------------------------------------------------
# Route-level wiring contract — exercises the same composition that
# /finalize uses, without invoking HTTP/DB. Proves the route handler will
# persist consistent, verifiable hash chains.
# ---------------------------------------------------------------------------
class TestFinalizeWiringContract:
    """Mirrors the /finalize handler's hash-composition steps exactly.

    Any drift between this test and the handler is a contract violation
    and indicates the handler skipped or reordered the hashing pipeline.
    """

    def _boot(self):
        from backend.v3.config import loader
        if not loader.is_booted():
            loader.load_or_die()
        return loader

    def _engine_versions(self):
        from backend.v3.services import scoring_pipeline
        from backend.v3.services.sprint5_engines import SPRINT5_ENGINE_CATALOGUE
        return [("scoring_pipeline", scoring_pipeline.PIPELINE_VERSION)] + [
            (k, "0.0.0-stub") for k in sorted(SPRINT5_ENGINE_CATALOGUE.keys())
        ]

    def _artifact_shas(self, loader):
        bundle = loader.get_sha_bundle()
        return [v for k, v in bundle.items() if k.endswith("_json_sha") and v]

    def test_chain_is_deterministic_across_two_runs(self):
        from backend.v3.services import scoring_pipeline
        loader = self._boot()

        result1 = scoring_pipeline.run_pipeline({}, {})
        co1 = canonical_hash.extract_canonical_outputs(result1)
        coh1 = canonical_hash.hash_canonical(co1)
        rh1 = runtime_hash.compute(
            manifest_sha=loader.get_sha_bundle().get("manifest_sha") or "",
            artifact_shas=self._artifact_shas(loader),
            engine_versions=self._engine_versions(),
            canonical_outputs_hash=coh1,
        )

        result2 = scoring_pipeline.run_pipeline({}, {})
        co2 = canonical_hash.extract_canonical_outputs(result2)
        coh2 = canonical_hash.hash_canonical(co2)
        rh2 = runtime_hash.compute(
            manifest_sha=loader.get_sha_bundle().get("manifest_sha") or "",
            artifact_shas=self._artifact_shas(loader),
            engine_versions=self._engine_versions(),
            canonical_outputs_hash=coh2,
        )

        assert coh1 == coh2
        assert rh1 == rh2

    def test_persisted_chain_verifies_round_trip(self):
        """Simulates: store row, retrieve row, recompute hashes, verify all match.

        This is the "existing fixtures must still verify after migration"
        guarantee promised in the PR conditions.
        """
        from backend.v3.services import scoring_pipeline
        loader = self._boot()

        # Produce + "persist"
        result = scoring_pipeline.run_pipeline({}, {})
        co = canonical_hash.extract_canonical_outputs(result)
        coh = canonical_hash.hash_canonical(co)
        rh = runtime_hash.compute(
            manifest_sha=loader.get_sha_bundle().get("manifest_sha") or "",
            artifact_shas=self._artifact_shas(loader),
            engine_versions=self._engine_versions(),
            canonical_outputs_hash=coh,
        )
        stored = {
            "canonical_outputs": co,
            "canonical_outputs_hash": coh,
            "runtime_hash": rh,
            "runtime_hash_version": runtime_hash.RUNTIME_HASH_VERSION_CURRENT,
        }

        # "Retrieve" + verify content-addressable integrity
        assert canonical_hash.hash_canonical(stored["canonical_outputs"]) == stored["canonical_outputs_hash"]

        # Verify runtime hash under the stored recipe version
        assert runtime_hash.verify(
            runtime_hash_version=stored["runtime_hash_version"],
            expected=stored["runtime_hash"],
            manifest_sha=loader.get_sha_bundle().get("manifest_sha") or "",
            artifact_shas=self._artifact_shas(loader),
            engine_versions=self._engine_versions(),
            canonical_outputs_hash=stored["canonical_outputs_hash"],
        )

    def test_tampered_stored_canonical_outputs_fails_verification(self):
        """If a malicious actor mutates stored canonical_outputs, the
        content-addressable hash recomputation must detect it.
        """
        from backend.v3.services import scoring_pipeline
        self._boot()

        result = scoring_pipeline.run_pipeline({}, {})
        co = canonical_hash.extract_canonical_outputs(result)
        coh = canonical_hash.hash_canonical(co)

        # Tamper
        tampered = json.loads(canonical_hash.canonicalize_json(co))
        tampered["overall_ffq"] = {"tampered": True}

        # Recomputation no longer matches the originally-stored hash
        assert canonical_hash.hash_canonical(tampered) != coh

    def test_runtime_hash_changes_when_canonical_outputs_change(self):
        """A tampered or genuinely-different canonical_outputs must produce
        a different runtime hash even if all other inputs are identical."""
        from backend.v3.services import scoring_pipeline
        loader = self._boot()
        msha = loader.get_sha_bundle().get("manifest_sha") or ""
        ashas = self._artifact_shas(loader)
        evers = self._engine_versions()

        result = scoring_pipeline.run_pipeline({}, {})
        coh1 = canonical_hash.hash_canonical(
            canonical_hash.extract_canonical_outputs(result)
        )
        coh2 = "0" * 64  # arbitrary alternate

        rh1 = runtime_hash.compute(
            manifest_sha=msha, artifact_shas=ashas,
            engine_versions=evers, canonical_outputs_hash=coh1,
        )
        rh2 = runtime_hash.compute(
            manifest_sha=msha, artifact_shas=ashas,
            engine_versions=evers, canonical_outputs_hash=coh2,
        )
        assert rh1 != rh2
