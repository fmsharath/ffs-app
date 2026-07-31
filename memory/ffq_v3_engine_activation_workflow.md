# Sprint 5+ Engine Activation Workflow (governed, immutable)

**Status:** ✅ APPROVED by user 2026-06-15.
**Scope:** Every Sprint 5 engine artifact AND `contradiction_conditions_v1.json` (Sprint 4 backlog).
**Last reviewed:** 2026-06-15

---

## Standing instruction — Governance precedes implementation (user directive 2026-06-15, immutable)

**Implementation may not lead governance.** No future change to any of the following may be introduced by code alone:

- The activation order (Age Confidence → Readiness → FLN → Identity → Archetype → Contradiction Conditions, or any successor sequence).
- The 7-step atomic loop (Generator → Spot Audit → Freeze → Manifest → Boot Invariants → Engine Activation → GVD Paydown).
- Hash composition recipes (`canonical_outputs_hash`, `assessment_runtime_hash`, the canonicalization recipe in `canonical_hash.py`, or any successor) — including bumping `RUNTIME_HASH_VERSION_CURRENT`.
- Canonical output schema (fields inside `canonical_outputs`, their types, their persistence semantics).
- Persistence semantics (write-once `canonical_outputs`, append-only `derivation_seq`, immutable assessment snapshot, ATTR append-only history).
- Integrity guarantees (content-addressable hashing, fail-closed verification at every consumer, no client-supplied payloads, no lazy recompute).
- Dependency cascade rules (e.g. Identity → Primary FLN).
- Engine fail-closed contracts (`pending_artifact:*`, `dependency_unmet:*`).

**Process for any future modification:**
1. Architectural Council reviews and approves the proposed change in writing (memory doc or PR description quoting AC approval).
2. The change is **versioned as a governed change** — e.g. a new `runtime_hash_version`, a new artifact SHA, a new `RUNTIME_GOVERNANCE_VERSION` entry, or an explicitly dated amendment to this workflow document.
3. **Only after** (1) and (2) are recorded may code be written that implements the change.
4. Implementation lands as an atomic PR carrying the governance citation and the corresponding test invariants.

**The main agent MUST refuse to implement any modification to the items above without prior AC approval and governance versioning.** If a user request implies such a modification, the agent's first response is to surface the governance gate and request AC approval — never to write code first and seek approval after.

This rule itself may only be amended via the same AC-approval-then-versioning process.

---

## Governance Compatibility Principle (user directive 2026-06-15, immutable)

**Every governed change MUST declare an explicit compatibility class BEFORE implementation begins.** The class is stated in the AC approval record, in the workflow PR description, and (where relevant) persisted as metadata on the governed artifact itself. The three permitted classes:

### 1. Backward Compatible
- Existing historical assessments remain valid **without migration**.
- All previously-persisted `canonical_outputs`, `canonical_outputs_hash`, `assessment_runtime_hash`, and `runtime_hash_version` rows continue to verify under their original recipe.
- New runtimes can read and serve old rows verbatim.
- Examples: adding a new optional field to a future `canonical_outputs` schema that is absent on old rows; activating a new engine that produces a new canonical output not previously emitted.
- **Required evidence in PR:** regression test loading a historical fixture row and asserting it still verifies and serves end-to-end.

### 2. Forward Compatible
- Older runtimes may not understand the new artifact / output, but **historical data remains intact** and verifiable under the new runtime.
- A new runtime serving old rows must dispatch on the row's stored version (`runtime_hash_version`, artifact SHA, engine version) and apply the matching legacy recipe / interpretation.
- Older runtime binaries CANNOT be expected to read new rows produced after the change. New rows are gated to new runtimes only.
- Examples: bumping `runtime_hash_version` to v1.1.0 by adding a new field to the hash composition; introducing a new `canonical_outputs` field that older display layers will not render.
- **Required evidence in PR:** (a) regression test proving historical fixture rows still verify under the new runtime using the legacy recipe; (b) explicit declaration of the minimum runtime version required to consume rows produced after the change.

### 3. Breaking Change
- Requires a **new MAJOR version** on the affected artifact / hash / schema (e.g. `runtime_hash_version` v2.0.0; `canonical_outputs_schema_version` v2.0.0).
- Requires an **explicit migration strategy** OR an **intentional no-migration policy** (e.g. "historical pre-v2.0.0 rows remain read-only under v1.x verify path; no v1→v2 backfill"). The chosen policy MUST be stated in the AC approval.
- Requires **explicit Architecture Council approval** citing the rationale, the migration plan, the rollback plan, and the operational impact.
- Examples: changing the canonicalization recipe (sort order, separator choice); removing a field from `canonical_outputs`; redefining the meaning of an existing field; changing `derivation_seq` semantics.
- **Required evidence in PR:** (a) AC approval citation; (b) migration script OR no-migration policy doc; (c) test that historical fixture rows produced under the prior major version are STILL served correctly via the legacy verify path (no silent corruption); (d) test that new-major rows cannot be cross-verified against the old recipe (fail-closed boundary).

### Rules common to all classes

- **Compatibility class is declared FIRST** — before any implementation code is written, before any test is authored. It is part of the governance citation, not a post-hoc label.
- **Misclassification is itself a governance violation.** If a change advertised as Backward Compatible breaks a historical fixture, the PR is rejected and the change must be re-classified and re-approved.
- **Class downgrade is not permitted mid-PR.** If a change reveals it requires Breaking-Change semantics, the PR is closed, re-submitted under the higher class with fresh AC approval.
- **No "soft breaking" changes.** Any change that risks invalidating a historical row's verification is Breaking Change by definition, regardless of perceived blast radius.
- **The compatibility class itself is amendable only via the AC-approval-then-versioning process** defined above. Reclassifying a historical change requires a new governance amendment, not a silent edit.

### Compatibility is transitive (user directive 2026-06-15, immutable)
When a governed change **depends on** another governed change (artifact dependency, engine dependency, hash-recipe dependency, schema dependency, or any other declared upstream coupling), the **effective compatibility class of the dependent change is the highest (most restrictive) class in the entire dependency chain**.

**Ordering (least → most restrictive):**

```
Backward Compatible  <  Forward Compatible  <  Breaking Change
```

**Combination matrix (applied pairwise across the full chain):**

| Self | × | Upstream | = | Effective Class |
|---|---|---|---|---|
| Backward | × | Backward | = | Backward |
| Backward | × | Forward | = | **Forward** |
| Backward | × | Breaking | = | **Breaking** |
| Forward | × | Forward | = | Forward |
| Forward | × | Breaking | = | **Breaking** |
| Breaking | × | Breaking | = | Breaking |

**Operational rules:**

- The dependent PR MUST cite every upstream governed change in its dependency chain, with each upstream's declared compatibility class.
- The effective class is computed by reducing the chain via the matrix above (max over the ordering). The result is stated explicitly in the PR description as `effective_compatibility_class`.
- If the effective class is **higher** than the change's self-declared class, the higher class governs — the PR must satisfy all evidence requirements of the higher class (AC approval citation, migration strategy or no-migration policy, breaking-boundary tests, etc.).
- **Hidden dependencies are a governance violation.** Every upstream coupling that could affect compatibility MUST be declared explicitly. A PR that fails to declare a dependency whose class would have raised the effective class is rejected and re-submitted with the full chain disclosed.
- **Transitivity applies recursively.** If upstream A depends on upstream B, the effective class folds B into A before A folds into the dependent change. The reduction is a fold over the full transitive closure of dependencies, not just the direct upstreams.
- **The dependency chain itself is auditable.** Every governed artifact carries a `governed_dependencies` field listing the SHAs/versions it depends on; the verify path can reconstruct the chain and recompute the effective class for any historical change.
- **Examples:**
  - `readiness_composite_rule_v1.json` (self: Backward) depends on no prior governed change → effective: Backward.
  - A hypothetical `fln_identity_mapping_v2.json` (self: Forward, adds a new optional Identity attribute) depending on a hypothetical `runtime_hash_version` v2.0.0 (Breaking) → effective: **Breaking**. The Identity v2 PR must carry AC approval and a migration strategy even though the Identity change itself looked Forward.
  - A hypothetical `archetype_conditions_v1.json` (self: Backward) depending on a hypothetical `runtime_hash_version` v1.1.0 (Forward) → effective: **Forward**. The Archetype PR must declare the minimum runtime version required to consume archetype-producing rows.

---

## Reference-template doctrine (user directive 2026-06-15, immutable; refined 2026-06-15 — normative-not-prescriptive)

**The `financial_age_confidence_rule_v1.json` activation PR — once landed — becomes the canonical reference template for every subsequent Sprint 5 activation in the locked sequence: Readiness → FLN → Identity → Archetype → Contradiction Conditions.**

### The reference template is NORMATIVE, not PRESCRIPTIVE

**The reference template standard applies to behavioural guarantees and governance outcomes, not necessarily to file layout or implementation mechanics.** If a future implementation achieves identical governance guarantees with a different internal structure — while preserving the 7-step loop, the five integrity axes, the compatibility rules, and the fail-closed semantics — it MAY be classified as Backward Compatible without requiring a Breaking change.

This is the explicit anti-ossification clause: engineering details (module names, directory structure, helper organisation, generator script shape, test-class naming, file count) are NOT part of the governed contract. Only outcomes are.

### What is normatively required (the behavioural contract)

A subsequent activation PR MUST preserve **all** of the following outcomes, by any sound implementation:

1. **The 7-step atomic loop** (Generator → Spot Audit → Freeze → Manifest → Boot Invariants → Engine Activation → GVD Paydown) executed as a single change set.
2. **The five integrity axes:**
   - Execution-context integrity via `assessment_runtime_hash` (versioned via `runtime_hash_version`).
   - Output-content integrity via `canonical_outputs_hash` (SHA-256 over canonicalized JSON).
   - Historical immutability via write-once `canonical_outputs`.
   - Replay determinism via the canonicalization recipe + per-row version dispatch.
   - Consumer safety via fail-closed verification at every consumption point.
3. **Compatibility classification** declared upfront (Backward / Forward / Breaking), with transitive reduction across the full dependency-chain closure.
4. **Fail-closed semantics** for all stubs and dependency cascades (`pending_artifact:*`, `dependency_unmet:*`), with the cascade enforced in code (not only documented) and proved by pytest at suite level.
5. **GVD discipline:** xfail count monotonically decreasing; no engine activation without paying down newly-passing CVCs in the same PR; no new entry to `EXPECTED_ENGINES_NOT_YET_EXECUTABLE` or `GVD_AWAITING_SPRINT_4_5` without governance citation.
6. **Mandatory test taxonomy (by outcome, not by class name):** determinism replay; output-bucket coverage (minimum one CVC per certified bucket); non-interference invariant against upstream canonical outputs; historical immutability against artifact upgrades; content-hash tamper detection; runtime-hash forward-compatibility regression; misclassification-fails-closed for compatibility class.
7. **Governance citations** in PR description: AC approval reference, compatibility class declaration, dependency chain disclosure, effective-class reduction, auditor's checklist.
8. **Documentation deliverables (by purpose, not by filename):** an acceptance doc capturing what was activated and how it was verified; a spot-audit doc capturing what was hand-verified before freeze; updates to the PRD reflecting the new canonical output.

### What is NOT normatively required (the prescriptive surface, free to evolve)

The following are illustrative of the Age Confidence PR but are **not** part of the governed contract; subsequent activations may diverge here under **Backward Compatible** without AC approval, provided the behavioural contract above is preserved:

- Specific file count, file names, directory layout under `backend/v3/`.
- Specific module factoring (e.g. whether the generator is one script or several; whether the engine and its rule-loader share a module or split).
- Specific test class names, test file organisation, or fixture layout.
- Specific helper utilities or internal abstractions.
- Specific naming of internal variables, constants, or intermediate types — provided externally-visible names (canonical output field names, `canonical_outputs_hash`, `runtime_hash_version`, fail-closed reason codes, etc.) are preserved.
- Specific generator-script shape (e.g. JSON-from-spec vs XLSX→JSON) — provided the output artifact is byte-deterministic, SHA-locked, and spot-audited.

### Classification rules for deviations

- **Mechanics-only deviation that preserves the behavioural contract → Backward Compatible.** No AC approval required beyond the standard activation governance; PR description still notes the deviation in the auditor's checklist so reviewers can confirm the contract is intact.
- **Any deviation that changes a behavioural-contract item (any of the eight items above) → governed deviation.** Must follow the standing-instruction process (AC approval, versioned amendment, compatibility class with transitivity, then code). Classification follows the compatibility matrix (Backward / Forward / Breaking) under the standard rules — likely Forward or Breaking depending on whether historical rows remain verifiable under the change.
- **Misuse of this clause is itself a governance violation.** Claiming a deviation is mechanics-only when it materially affects an outcome (e.g. silently changing canonicalization byte-output, weakening a fail-closed code path, dropping a test that proved a behavioural invariant) is misclassification and rejected.

### Reference-template versioning under the normative reading

- On Age Confidence PR landing, this document records `REFERENCE_TEMPLATE_VERSION = 1.0.0` with a pointer to the exact commit/files that demonstrate the behavioural contract. The pointer is **illustrative** — it shows one sound implementation; it is not the only sound implementation.
- A mechanics-only divergence in a later activation does NOT increment the reference-template version (the contract is unchanged).
- A behavioural-contract amendment (e.g. adding a sixth integrity axis, redefining the 7-step loop) increments the reference-template version under AC approval + compatibility classification.
- The auditor's checklist evolves alongside the contract; if the contract gains a new outcome requirement, every subsequent PR's checklist gains a new line.

### Auditor's checklist (template — outcomes only)

Every subsequent activation PR MUST include an explicit checklist confirming the eight behavioural-contract items above are satisfied, with any mechanics-only deviation enumerated and a one-line rationale (e.g. "engine module split into evaluator + rule-loader for testability — no contract change"). PRs that omit the checklist are rejected on procedural grounds, independent of code quality.

This doctrine is itself amendable only via the AC-approval-then-versioning process defined in the standing instruction above.

---
## Governance Minimalism Principle (user directive 2026-06-15, immutable; closing meta-rule)

**No new governance rule may be introduced unless it closes a demonstrable gap in one of the five protected concerns that cannot be addressed by existing governance:**

1. **Determinism** — identical inputs MUST always produce identical outputs across runs, processes, machines, library versions.
2. **Integrity** — stored canonical outputs MUST be verifiable as unaltered (content-addressable hashing, fail-closed verification).
3. **Replayability** — historical assessments MUST be reproducible from their persisted snapshot + bound artifact/engine versions, without drift.
4. **Compatibility** — changes MUST declare and honour their Backward / Forward / Breaking classification with transitive reduction.
5. **Production risk** — fail-closed semantics, dependency cascades, write-once persistence, governance precedence over implementation.

### The introduction test

Before the Architecture Council accepts any new governance rule, the proponent MUST answer **all** of the following in writing:

- **Which protected concern does this rule close a gap in?** (Cite one of determinism / integrity / replayability / compatibility / production risk.)
- **What is the concrete gap?** Describe a specific scenario where existing governance permits an undesirable outcome.
- **Can the gap be closed by an existing rule, by clarification or restatement?** If yes, the new rule is rejected; instead, the existing rule is clarified.
- **What is the cost of the rule?** Operational overhead, PR friction, learning curve, false-rejection risk.
- **What is the marginal benefit over existing rules?** Quantified where possible (e.g. "blocks N additional misuse patterns").

A rule whose answers do not demonstrate a closed gap AND a positive benefit/cost ratio is **rejected** at the introduction stage. It does not reach the standing-instruction governance process.

### Rejection bias

When in doubt, the AC's bias is **rejection**. Governance debt compounds: every additional rule increases PR friction, raises the bar for contribution, and risks creating contradictions with future rules. The framework as of this document is treated as **sufficiently complete for the foreseeable activation surface** (Sprint 5 + Sprint 4 contradiction backlog + Sprint 6 narrative/results + Sprint 7 replay/admin). New rules are presumed unnecessary unless proven otherwise.

### What this principle does NOT cover

This principle restricts the **introduction of new rules**. It does NOT restrict:

- **Clarification or restatement** of existing rules in response to ambiguity. Clarifications must preserve the rule's intent and produce no behavioural change for compliant PRs; they are recorded as workflow-document amendments under Backward Compatible.
- **Amendment of existing rules** to close a newly-discovered gap within an already-protected concern. Amendments follow the full standing-instruction process (AC approval, versioning, compatibility classification).
- **Removal or relaxation of existing rules** when they are demonstrated to no longer close any gap. Removal is a Breaking Change by default and requires the full Breaking-Change evidence.

### Application to this document

The governance framework as of this commit comprises:

1. Standing instruction: governance precedes implementation.
2. Governance Compatibility Principle (Backward / Forward / Breaking, with transitive reduction).
3. Reference-template doctrine (normative, not prescriptive).
4. The 7-step atomic activation loop.
5. Hard rules (write-once, content-addressable, runtime-hash composition + versioning, dependency cascades, GVD discipline, fail-closed boot invariants).
6. Per-artifact activation requirements (initial activation locked for `financial_age_confidence_rule_v1.json`).
7. Activation ordering (locked: Age Confidence → Readiness → FLN → Identity → Archetype → Contradiction Conditions).
8. This Governance Minimalism Principle.

These eight sections constitute the complete governance surface. **Any future proposal to add a ninth section bears the burden of the introduction test above.**

This principle is itself amendable only via the AC-approval-then-versioning process defined in the standing instruction above. The bar for amending the Governance Minimalism Principle is intentionally high: it exists to prevent the framework from devouring its own coherence.

### Self-limiting clause (user directive 2026-06-15, immutable; framework terminator)

**The Governance Minimalism Principle is exempt from recursive expansion.** No meta-governance rule may be introduced to govern the Governance Minimalism Principle itself — i.e. no rule about how the Minimalism Principle is applied, interpreted, exempted, escalated, audited, or extended — unless that meta-rule:

1. Addresses one of the five protected concerns (determinism / integrity / replayability / compatibility / production risk), AND
2. Satisfies the introduction test in the same form required for any new governance rule (concrete gap, no existing-rule remedy, positive benefit/cost ratio), AND
3. Carries explicit Architecture Council approval citing this self-limiting clause and demonstrating why the proposed meta-rule is not itself an instance of recursive expansion.

**This is the framework's terminator.** It exists to prevent infinite meta-governance — rules about rules about rules — that would erode the framework's coherence faster than any single bad rule could.

**Operational consequences:**

- A proposal of the shape "we need a process to evaluate Minimalism-Principle exemptions" is **rejected by default** as recursive expansion, unless it independently satisfies all three conditions above.
- A proposal of the shape "the Minimalism Principle should have its own classification taxonomy" is **rejected by default** as recursive expansion.
- A proposal of the shape "the introduction test needs sub-criteria for marginal-benefit quantification" is **rejected by default** as recursive expansion.
- A proposal that genuinely closes a determinism / integrity / replayability / compatibility / production-risk gap, and happens to interact with the Minimalism Principle as a consequence, is **not** recursive expansion — it is a legitimate governance addition under the standard introduction test. The Self-limiting clause is not a shield against substantive gap-closing rules; it is a barrier against meta-procedural ones.

**This Self-limiting clause is presumed immutable and may only be amended under an extraordinary constitutional override requiring unanimous Architecture Council approval AND a demonstrable existential threat to one or more of the five protected concerns (determinism / integrity / replayability / compatibility / production risk).**

Operational consequences of the override gate:

- **Unanimity is binary, not consensus-by-quorum.** Every seated AC member must affirmatively approve, in writing, with their rationale recorded in the governance memory. A single abstention or absence is a veto.
- **The existential threat must be demonstrable, not speculative.** The proponent must cite a concrete scenario (with worked example, code path, or production incident) in which the Self-limiting clause as written would force the framework to permit an undesirable outcome that violates one of the five protected concerns. Theoretical, hypothetical, or "future-proofing" arguments are insufficient.
- **The override is one-shot.** Each invocation amends the clause exactly once, scoped to the demonstrated threat. Standing rights to invoke further overrides are not granted by a successful override.
- **The override invocation is itself a Breaking Change** under the Governance Compatibility Principle and requires the full Breaking-Change evidence (migration strategy or explicit no-migration policy, legacy verify path preserved, fail-closed boundary tests).
- **The override invocation is auditable and irreversible.** The pre-override text of the clause is preserved verbatim in the governance memory alongside the new text; the amendment is dated, signed by every AC member, and cannot be silently reverted. Reverting requires a fresh constitutional override under the same gate.
- **The override gate itself is subject to the Self-limiting clause.** Adding sub-criteria to the override gate, easing the unanimity requirement, broadening the definition of "existential threat," or creating a fast-path exemption are all recursive expansion under the Self-limiting clause and are rejected by default. The gate is the strictest amendment path in the framework by design.

This refinement preserves the terminator's function — preventing infinite meta-governance — while leaving a single, deliberately narrow constitutional escape hatch for the rare case where the framework's own immovability would itself become a production-risk concern.

**Framework status: PERMANENTLY FROZEN as of 2026-06-15, subject only to constitutional override.**

---


## The 7-step activation loop

For every certified governed artifact (1 of the 5 Sprint 5 specs OR `contradiction_conditions_v1.json`):

```
1. Generator (deterministic XLSX→JSON or JSON-from-spec; SHA computed)
        ↓
2. Spot Audit (markdown report; rows audited, checks performed, SHAs, anomalies, freeze recommendation)
        ↓
3. FREEZE (explicit user/AC approval — no code merges before this)
        ↓
4. Manifest registration (configs.<artifact_key> + version_compatibility matrix updates)
        ↓
5. Boot Invariants (loader extends with artifact-specific checks; fails closed on any violation)
        ↓
6. Engine Activation (corresponding evaluate_* stub swapped for data-driven impl;
                     EXPECTED_ENGINES_NOT_YET_EXECUTABLE entry removed in SAME PR;
                     canonical outputs persisted IMMUTABLY into the assessment snapshot
                     — never recomputed against newer artifacts/rules on replay)
        ↓
7. GVD xfail Paydown (any CVCs now passing removed from GVD_AWAITING_SPRINT_4_5 in SAME PR;
                     strict-xfail enforces this discipline)
```

## Hard rules

- **Engines may be activated independently** in the order specified below. No inter-dependency in scaffolding code even when one engine logically depends on another (e.g. Identity ← FLN). The catalogue records dependency for governance; stubs are decoupled.
- **Every activation is ATOMIC.** Generator → Spot Audit → Freeze → Manifest → Boot → Activation → GVD paydown all live in the same change set. No partial activations.
- **No engine may become executable** without all of: certified JSON artifact, SHA-locked manifest entry, passing boot invariants, and a passing spot audit.
- **`sprint5_engine_status` must be accurate at all times.** Pytest `TestForwardCompatibilityTripwire` enforces — any silent transition from stub to executable fails the build.
- **GVD xfail count is monotonically decreasing.** It may only go down per activation (or stay the same when an activation doesn't pay down any CVCs). Adding to `GVD_AWAITING_SPRINT_4_5` requires explicit user approval recorded in the PR description.
- **Engines declare hard runtime dependencies.** An engine MAY NOT derive its output if a declared upstream dependency is non-executable or invalid. The engine MUST fail closed with `reason: "dependency_unmet:<upstream_engine>"`. Specifically:
  - **Identity → Primary FLN.** Identity's evaluator MUST check the executable status of `primary_fln` first. If FLN is non-executable, Identity emits `dependency_unmet:primary_fln` regardless of its own artifact status. (User directive 2026-06-15: *"If FLN is non-executable or invalid, Identity must fail closed rather than derive independently."*)
  - **Dependency cascade is enforced in `sprint5_engines.py`**, not just documented. Pytest `TestDependencyCascade` enforces the rule at suite level.
- **No PR may**:
  - Skip the spot audit step
  - Add a new engine to `EXPECTED_ENGINES_NOT_YET_EXECUTABLE` without a documented blocking artifact + spec path
  - Add a new CVC to `GVD_AWAITING_SPRINT_4_5` without explicit user approval AND a documented engine dependency
  - Activate an engine without removing its tripwire entry in the same PR
  - Activate an engine without paying down any newly-passing GVD xfails in the same PR
- **Failure on any boot invariant** at startup means the app refuses to serve. The activated engine's tests fall back to the previous build state until the violation is fixed.
- **`canonical_outputs` is WRITE-ONCE (user directive 2026-06-15).** Once the initial derivation for an assessment is committed, the `canonical_outputs` object for that `derivation_seq` is **immutable**. No code path — finalize re-run, admin tool, migration, replay endpoint, narrative engine, share-card renderer, CRM exporter, follow-up enrichment, artifact upgrade, manual patch — may update, overwrite, partially mutate, or shadow an existing `canonical_outputs` object. Any reprocessing (artifact upgrade, post-hoc rule correction, schema migration that needs to surface a new derived field) MUST create a new row with `derivation_seq = prev + 1` carrying its own fresh `canonical_outputs` object. The prior row remains byte-identical forever. This rule applies to every field inside `canonical_outputs` (Identity, FLN, financial_age, Readiness, Archetype, pillar scores, score band, age band, contradictions fired, reflection gaps, opportunities, lead signals). Pytest invariants (mandatory in every activation PR): (a) attempting to write a duplicate `(assessment_id, derivation_seq)` row fails; (b) re-finalizing an assessment appends a new `derivation_seq` row and leaves all prior rows byte-identical; (c) no service method exposes an `update` / `upsert` path against `canonical_outputs`.
- **`canonical_outputs` is CONTENT-ADDRESSABLE (user directive 2026-06-15).** Every `derivation_seq` row MUST persist a `canonical_outputs_hash` alongside the `canonical_outputs` object itself. The hash is **SHA-256** of a **canonicalized JSON serialization** of `canonical_outputs` using the project's standard canonicalization recipe (UTF-8, `sort_keys=True`, `separators=(",", ":")`, no trailing whitespace, no NaN/Infinity, integer-typed numbers preserved as integers, no float coercion of integer ATTRs, deterministic ordering of all lists that are sets-by-semantics e.g. fired contradiction IDs sorted ascending). The exact recipe is encoded in `backend/v3/services/canonical_hash.py` (single source of truth) and reused by ALL consumers. Required behaviour:
  - **Write path:** on finalize commit, compute `canonical_outputs_hash` from the serialized `canonical_outputs` and persist it atomically with the row. The hash is part of the row, not a derived view.
  - **Verify path (mandatory in replay, export, share-card render, CRM sync, lead export, admin display, narrative engine consumption, integrity audit):** before consuming a stored `canonical_outputs`, recompute its SHA-256 from the stored object and compare to the stored `canonical_outputs_hash`. **On mismatch, fail closed** — surface a `canonical_outputs_integrity_violation` error, log it, refuse to serve. No silent recovery, no auto-repair.
  - **Replay endpoints (Sprint 7) MUST emit `canonical_outputs_hash` in the response payload** so downstream consumers can independently re-verify integrity.
  - **`assessment_runtime_hash` composition extends to include `canonical_outputs_hash`** — the runtime hash incorporates the **stored `canonical_outputs_hash` string value**, NOT a re-hash of the mutable `canonical_outputs` object itself. Composition recipe v1.0.0: `assessment_runtime_hash = SHA-256(canonicalized(runtime_hash_version + manifest_sha + artifact_shas_sorted + engine_versions_sorted + canonical_outputs_hash))`. This keeps the runtime hash stable and auditable: it depends only on stable scalar inputs (SHA strings + version strings), never on a live object whose serialization could drift. Any tampering with stored `canonical_outputs` is still detected because the verify path recomputes `canonical_outputs_hash` from the stored object and compares it to the persisted hash; if that hash changes, the runtime hash composition (which uses the persisted hash) also no longer matches what was originally recorded.
  - **`runtime_hash_version` is persisted alongside `assessment_runtime_hash` (user directive 2026-06-15).** Every `derivation_seq` row MUST store a `runtime_hash_version` string (initial value `"1.0.0"`) that identifies the exact composition recipe used to produce its `assessment_runtime_hash`. Required behaviour:
    - `runtime_hash_version` is a first-class field of the row, persisted atomically with `assessment_runtime_hash` and `canonical_outputs_hash`.
    - Each composition recipe version is implemented as a separate, named function in `backend/v3/services/runtime_hash.py` (e.g. `compute_v1_0_0(...)`, `compute_v1_1_0(...)`). The active version constant `RUNTIME_HASH_VERSION_CURRENT` selects the recipe used for **new** derivations; **old** rows are always re-verified using the recipe matching their stored `runtime_hash_version`.
    - Bumping `RUNTIME_HASH_VERSION_CURRENT` is a governed event: it requires an entry in the activation workflow PR, a documented rationale (e.g. new field added to canonical hash composition), and a regression test proving that every historical row still verifies under its original recipe.
    - **Verify path:** on replay/audit, dispatch on the stored `runtime_hash_version` to the corresponding recipe function. **Unknown version → fail closed** with `runtime_hash_version_unsupported`. No fallback, no auto-upgrade.
    - **Replay endpoints (Sprint 7) MUST emit `runtime_hash_version` alongside `assessment_runtime_hash` and `canonical_outputs_hash`** so external consumers can pick the correct verification algorithm.
    - **Pytest invariants (mandatory in every activation PR):** (a) every new derivation row carries `runtime_hash_version = RUNTIME_HASH_VERSION_CURRENT`; (b) a historical fixture stored under recipe v1.0.0 still verifies after `RUNTIME_HASH_VERSION_CURRENT` advances to v1.1.0 (forward-compatibility regression); (c) an unknown `runtime_hash_version` raises `runtime_hash_version_unsupported`.
  - **No service may accept a `canonical_outputs` payload from a client.** The hash is computed server-side from server-derived content. External consumers may submit the hash for verification but never the body for storage.
  - **Pytest invariants (mandatory in every activation PR):** (a) `canonical_outputs_hash` is written on every finalize and present on every row; (b) tampering with any byte of stored `canonical_outputs` causes the verify path to raise; (c) two byte-identical `canonical_outputs` objects produce identical hashes regardless of dict-key insertion order at construction time (canonicalization invariant); (d) every consumer code path (replay, share-card, CRM, admin, audit, narrative) is covered by a mismatch-fails-closed test.

## What the main agent commits to per activation

For each artifact handover, expect:
1. `/app/scripts/<artifact>_generate.py` — deterministic generator
2. `/app/memory/<artifact>_spot_audit.md` — full audit + freeze recommendation
3. `/app/backend/v3/config/<artifact>.json` — frozen JSON
4. `/app/backend/v3/config/config_manifest.json` — extended entry + compatibility
5. `/app/backend/v3/config/loader.py` — new boot invariants
6. `/app/backend/v3/services/<engine>.py` — activated evaluator
7. `/app/backend/v3/tests/test_sprint5.py` (or test_sprint4.py for contradictions) — tripwire entry removed + new positive tests
8. `/app/memory/PRD.md` + activation-specific acceptance doc

Each handover is a single PR / single commit reviewable in isolation.

---

## Independent release + reversibility guardrail (user directive 2026-06-16, immutable)

**Every Sprint 5 engine activation MUST be independently releasable AND independently reversible.** This is a structural constraint on activation PRs — not an optional pattern.

### Independent release

Each activation lands as a self-contained PR that:
- Activates exactly ONE engine (matches the locked activation order; no batching multiple engines into a single PR).
- Does not require concurrent changes to engines that are still pending their certified artifacts.
- Pays down only the GVD CVCs unblocked by *this* engine (no opportunistic flips of unrelated xfails).
- Adds no implicit dependencies on engines that are themselves not yet activated (explicit `dependency_unmet:*` cascades are the only allowed coupling, and they continue to be enforced by the loader).

### Independent reversibility (rollback semantics)

**Rollback NEVER mutates existing canonical_outputs.** Rollback is forward-looking only: it prevents future derivations from using the affected engine version/artifact, while every historical row remains byte-identical and re-verifiable under its original recipe.

Required rollback properties (enforced in every activation PR):

1. **Artifact-SHA-pinned engine dispatch.** The engine version stored in each row's `runtime_hash` composition input encodes the artifact SHA, so rollback simply means deregistering that engine version from the dispatch table for new finalizes. Historical rows continue to verify under their stored `runtime_hash_version` + the engine version they recorded.
2. **Manifest-level deactivation.** Rollback is a manifest edit (registering the artifact as `rolled_back: true` with a rollback rationale), not a code deletion. The engine module itself remains in the codebase — it is the manifest that decides whether new finalizes invoke it.
3. **Loader fail-closed on rolled-back artifacts.** If a finalize attempt would dispatch to a rolled-back engine, the loader returns the engine to its prior fail-closed stub (`pending_artifact:*` or `dependency_unmet:*`) for new derivations. Historical rows are not affected.
4. **No `canonical_outputs` mutation.** No service method, admin tool, migration, or rollback procedure may modify or shadow any persisted `canonical_outputs` row. The write-once invariant in the Hard Rules section is the operational lock; this guardrail confirms rollback inherits it.
5. **GVD xfail re-introduction on rollback.** When an engine rolls back, the GVD CVCs that were paid down by that engine's activation are re-introduced as `xfail(strict=True)` in the same rollback PR. The xfail count snapshot is part of the rollback audit trail.
6. **Downstream cascade.** Rolling back engine N forces all downstream engines that depend on N (per dependency cascade) to revert to `dependency_unmet:<rolled_back_upstream>` for new finalizes. Historical rows that recorded the downstream engine's output remain intact and verifiable.
7. **Rollback is a governed event.** Its compatibility class MUST be determined by the standard compatibility rules and is **normally Backward Compatible**, but may be **Forward Compatible or Breaking** if the rollback affects runtime interoperability, historical verification, or declared public contracts. Specifically:
   - **Normally Backward Compatible** — the typical rollback (engine N reverts to its prior fail-closed stub for *new* finalizes; no historical row mutated; no consumer contract changed). Historical rows continue to verify bit-for-bit under their original recipe; replay/share-card/admin endpoints serve them unchanged. Evidence: regression test loading a historical fixture from the rolled-back engine's pre-rollback derivation and asserting it still verifies + still serves.
   - **Forward Compatible** — if the rollback also changes a runtime input that older runtimes cannot interpret (e.g. rollback removes a previously-exported engine-version string from the public dispatch surface, or rollback re-numbers a downstream cascade reason code). Older runtimes serving rolled-back-era rows may not understand the new fail-closed reason; new runtimes serving historical rows continue to verify under the legacy recipe. Evidence: min-runtime-version declaration in the rollback PR.
   - **Breaking** — if the rollback affects historical verification (e.g. requires invalidating the per-row `runtime_hash_version` dispatch path) or breaks a declared public contract (e.g. removes a `canonical_outputs` field that downstream consumers documented dependency on, or changes the publicly-advertised replay-endpoint response shape). A Breaking rollback requires the full Breaking-Change evidence under the Compatibility Principle: AC approval citing the breaking surface, migration strategy OR explicit no-migration policy, legacy verify path preserved for pre-rollback rows, fail-closed boundary tests proving new-era and pre-rollback-era rows do not silently cross-verify.

   The compatibility class is declared **FIRST** in the rollback PR description (per the Compatibility Principle's introduction test), with explicit rationale referencing this clause. Defaulting to Backward Compatible without analysis is misclassification and a governance violation; the standard rules of misclassification rejection apply (PR rejected; re-submitted under correct class with fresh AC approval). Transitivity also applies: if the rolled-back engine has downstream dependents, the rollback's effective class is the max over the full downstream impact closure.

### Required artifacts in EVERY activation PR

To satisfy this guardrail, each activation PR adds the following (extending the reference-template behavioural contract — items 1–8 in the doctrine section remain unchanged; this is item 9):

- **9. Rollback rehearsal.** A pytest test that:
  - Finalises an assessment with the engine active → row stored.
  - Programmatically rolls back the engine in a sandboxed config (no production manifest mutation in the test).
  - Verifies: (a) the original row still verifies bit-for-bit under its stored `runtime_hash_version` + engine version; (b) a fresh finalize after rollback returns the engine to its fail-closed stub; (c) downstream engines that depended on the rolled-back engine revert to `dependency_unmet:*`.
  - Failure of any of (a)–(c) blocks the activation PR.

### What rollback is NOT

- **Not a delete.** Rolled-back engines remain in the codebase, on disk, and discoverable. Re-activation under a corrected artifact does not require a fresh code merge.
- **Not a migration.** Historical rows are never rewritten. There is no v1→v2 backfill, no canonical_outputs recompute. Replay endpoints continue to serve the original rows under their original recipe.
- **Not a global pause.** Rolling back engine N does not pause other independently-released engines. Engines M ≠ N continue to operate per their own activation status.

This guardrail is itself amendable only via the standing-instruction governance process.

---

## Artifact Recovery Amendment (user directive 2026-06-16, Forward Compatible)

**Governance amendment authored by AC 2026-06-16.** Changes the future activation workflow only; no historical row, config, or public output is affected.

### Motivation
Sprint 5 activation as originally governed required the AC to author each certified artifact from scratch. Substantial constitutional content already exists across Constitution, Rules Engine, UXRB, AINC, CAD, and GVD sources. Rewriting from scratch would be wasteful and risks contradicting existing certified truth.

### Amendment
The activation contract for Sprint 5 + AINC artifacts is amended to permit **artifact recovery**:

- **Recovery** = extraction of existing certified content (verbatim or trivially normalized) from constitutional sources, with objectively missing gaps filled ONLY by mechanically-derivable interpolation from neighbouring governed patterns.
- **Synthesis** = invention of behavioural logic without constitutional ancestor. **Remains forbidden** at all times.
- **Gap surfacing (mandatory).** Any gap not mechanically derivable from existing governed patterns MUST be surfaced explicitly in the recovery draft as `pending_ac_authorship: <precise description>`. **Inventing gap content is a governance violation** and rejects the draft.

### Two-phase gate
Every recovered artifact goes through two phases:

**Phase 1 — Recovery draft (non-activating):**
- Output: `/app/memory/recovery_drafts/<artifact>.draft.json` + spot-audit memo at `/app/memory/recovery_drafts/<artifact>.spot_audit.md`
- MUST cite constitutional source for every extracted content block (source file + section/decision reference)
- MUST enumerate all `pending_ac_authorship:*` gaps
- Draft is NOT placed in `/backend/v3/config/`, NOT registered in manifest, NOT loaded at runtime
- Existing FROZEN STATE preserved

**Phase 2 — AC approval + full activation:**
- AC reviews the draft + spot-audit
- On approval: standard 8-step staged atomic activation + side-effect-free certification protocol runs
- On rejection: draft is discarded or amended; no activation occurs

### Boundaries by artifact class
- **Narrative template recovery** (narrative_spec_v1) — allowed from AINC v2 + UXRB v1.1 + Sprint 6 K1/K2/K3 decisions.
- **Behavioural mapping recovery** (readiness / fln_identity / reflection_gap_fln / contradiction_conditions / archetype / age_confidence) — MUST cite Rules Engine / CAD / GVD / Constitution sources. MUST NOT infer new behavioural truth.

### Priority order (revised by AC 2026-06-16 after narrative_spec_v1 draft review)

Original order placed narrative_spec_v1 first because it has the lowest behavioural-truth risk. AC subsequently observed that narrative_spec_v1 is a **consumer** of every engine — it cannot become executable until the engine artifacts exist. Recovering the engines first reduces later rework and lets AINC become "almost a packaging exercise."

**Revised recovery order (locked 2026-06-16):**

1. `readiness_composite_rule_v1`
2. `reflection_gap_fln_mapping_v1` (produces Primary FLN)
3. `fln_identity_mapping_v1` (Identity from FLN)
4. `archetype_conditions_v1`
5. `financial_age_confidence_rule_v1` (existing Financial Age logic + deterministic confidence reducer)
6. `contradiction_conditions_v1` (92 structured rules)
7. **Final narrative reconciliation pass** — re-open `narrative_spec_v1.draft.json`, resolve every prose slot that was blocked on an engine label set, produce the fully-populated spec for AC approval, then run Phase 2 activation.

**narrative_spec_v1 draft remains in `recovery_draft_ac_approved_certification_ready` status** through recoveries 1–6. Its structure is locked; its prose completion is deferred to step 7.

### Superseded order (retained for provenance)
Original order (2026-06-16 initial): narrative → readiness → fln_identity → reflection_gap_fln → contradiction → archetype → age_confidence.

### Architectural principle — Faithful multi-source preservation (AC 2026-06-16)

**Where two constitutional sources use different terminology but describe related concepts, preserve both and introduce an explicit mapping layer rather than rewriting either source.** Recovery must remain faithful to the original constitutional evidence.

Practical consequence: when a recovery encounters a taxonomy conflict (as `reflection_gap_fln_mapping_v1` did between GVD reflection-gap labels and `rules_engine.contradiction_rules` labels), the correct output is:
- Preserve both taxonomies verbatim in the recovery draft
- Do NOT force normalisation of either source
- Introduce a FUTURE separate crosswalk artifact as needed to bridge the taxonomies
- The crosswalk artifact goes through the same Recovery → Spot Audit → AC Review → Freeze Candidate workflow

### Terminology update
"Awaiting certified artifact" → "Awaiting recovered-and-certified artifact derived from existing constitutional sources."

### Compatibility class
**Forward Compatible.** Changes the activation workflow for future artifacts only. Does not mutate historical assessments, existing configs, public outputs, or canonical data.

---

## Activation ordering (locked by user 2026-06-15)

1. **`financial_age_confidence_rule_v1.json`** — smallest atom surface (3 confidence rules + evidence-metric vocabulary). Lowest-risk loop validator.
2. **`readiness_composite_rule_v1.json`** — 4 composite states from ≤5 dimension bands. Self-contained.
3. **`reflection_gap_fln_mapping_v1.json`** — produces the canonical Primary FLN. **Must precede Identity** (Identity derives from FLN per DIMM Section 7).
4. **`fln_identity_mapping_v1.json`** — produces the canonical Financial Identity. Depends on FLN output.
5. **`archetype_conditions_v1.json`** — presentation/classification layer. Activated after canonical behavioural outputs (Identity + FLN + Readiness) are stable; Identity-vs-Archetype display tie-break is meaningful only once Identity is executable.
6. **`contradiction_conditions_v1.json`** — biggest single artifact (92 structured rules covering C001–C092). Flips `contradiction_coverage` from `"partial"` to `"full"` and pays down the largest single batch of GVD xfails.

**Rationale for this order (per user 2026-06-15):**
> *"Identity should derive from the FLN (or at minimum be resolved after it), while Archetype is a presentation/classification layer and should be activated after the canonical behavioural outputs are stable."*

---

## Per-artifact activation requirements (locked at PR time)

### `financial_age_confidence_rule_v1.json` (first activation)

User directive 2026-06-15. The activation PR for this artifact MUST include:

1. **Determinism replay test** — proves identical `{age: <int>, confidence: "High|Medium|Low"}` output for identical inputs across repeated runs. Same shape as the existing `TestCanonicalReplay` invariants, scoped specifically to the age + confidence pair.
2. **Confidence-level coverage** — at least one GVD case (or synthetic equivalent until GVD cases are available for this confidence axis) covering EACH confidence level: High, Medium, Low. Three minimum.
3. **Non-interference invariant** — a regression test proving that toggling/replacing the confidence label does NOT alter:
   - `financial_age.financial_age_score`
   - `financial_age.band.age_band_id`
   - `financial_identity` output
   - `primary_fln` output
   - any pillar score, ATTR aggregation, score band, behaviour label, reflection gap, opportunity, lead signal, or readiness state.

The non-interference test is the constitutional guarantee that confidence is descriptive only.

4. **Historical immutability — canonical assessment-snapshot persistence (user directive 2026-06-15, refined 2026-06-15)** — when this artifact activates, BOTH `age` AND `confidence` are treated as **canonical assessment outputs** and MUST be persisted into the **immutable assessment snapshot itself**, not merely into the ATTR snapshot. They MUST NEVER be recomputed from newer artifacts or rules during replay, historical view, share-card rendering, lead-export, CRM push, or any downstream consumer. Concretely:
   - `v3_pipeline_runs.canonical_outputs.financial_age = { "age": <int>, "confidence": "High|Medium|Low" }` is written ONCE at finalize, alongside Identity, FLN, Readiness, Archetype, pillar scores, score band, age band, behaviour labels, reflection gaps, opportunities, and lead signals — i.e. as a first-class field of the canonical snapshot.
   - The ATTR snapshot continues to carry age + confidence as ATTRs for downstream rule evaluation, but the **authoritative historical value lives in `canonical_outputs`** of the assessment snapshot. Any consumer (replay, share-card, CRM, admin portal, narrative engine) MUST read from `canonical_outputs`, never recompute.
   - Replay endpoints (Sprint 7) MUST read these stored values verbatim — never re-run the engine against the historical snapshot using a newer artifact version. The same rule applies to every other canonical output (Identity, FLN, Readiness state, Archetype, scores, bands).
   - The `assessment_runtime_hash` binds the assessment to the specific artifact SHA(s) + engine version(s) used at derivation time, so the persisted canonical outputs are forensically tied to the exact ruleset that produced them.
   - **Pytest invariant (mandatory in the activation PR):** re-running `/finalize` on a completed assessment after the artifact upgrades MUST NOT change the originally-stored age + confidence (or any other canonical output) in `v3_pipeline_runs.canonical_outputs` for prior records. Append-only `derivation_seq` semantics extend to every canonical output. The new derivation produces a new row; the old row remains byte-identical.
   - **No "lazy recompute" path is permitted.** There is no endpoint, no service method, no admin tool that recomputes a historical assessment's canonical outputs from a newer artifact. Re-derivation, if ever required, MUST create a new `derivation_seq` row and MUST NOT overwrite or shadow the prior row.

This applies to every Sprint 5 activation — once any canonical output (Identity, FLN, Age, Age confidence, Readiness state, Archetype, pillar scores, score band, age band) is persisted into the assessment snapshot, it is **frozen in the historical record**.

### Future-artifact requirements (pattern)

Subsequent activation PRs should follow the same pattern adapted to the artifact's domain:
- Determinism replay test for the artifact's output(s).
- Coverage across every certified output category (e.g. each FLN, each Identity, each Archetype) — minimum one CVC per certified bucket.
- Non-interference invariant proving canonical outputs upstream of the activated engine are unchanged.
