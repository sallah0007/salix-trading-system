# A07 rows 1-3 (NL-0098 q1-q3) re-walk, R56 BATCH 38 (Dec 2 2026)

CODER FINDING != SALIX DECISION. Recommendation only. No award, no reclassification, no reset: all 100 remain UR / QUALIFIED false; A07/COVERAGE OPEN; the four obligations and every hold are unchanged. No source text is copied here (paraphrase, cite by ordinal).

DERIVATION_CLASS = INDEPENDENTLY_DERIVED (source ordinals); EXACT_INPUTS = Coder's own download of MLCore V1.16 (Drive 1cf1uR0w..., 1692 non-empty paragraphs; p = 1-based non-empty-line ordinal in that copy) and repository main 33decbf9; METHOD = print p250, p290-296, p996-998 and grep the repository for each named field; REPRODUCIBLE_BY_MANAGER = YES.

## Source anchors read
- p998 (V0.5 integration, upstream-derived feature generation contract, p996-997): a learned/state/pocket-derived feature consumed downstream must carry an upstream model-generation identity and be generated causally for the forecast evaluated; "required metadata includes" (non-exhaustive wording) UPSTREAM_MODEL_ID, UPSTREAM_MODEL_VERSION, UPSTREAM_TRAIN_WINDOW, UPSTREAM_PREDICTION_TS, UPSTREAM_EVIDENCE_CLASS and a causal generation method.
- p250: feature identity includes upstream model/generation identity for learned features and transform fit window / evidence class. p296: a model generation records model ID/version/hash, training dataset/window identity, evidence class, complete ancestry. p290/p293: contributors preserve FORECAST_TS / AVAILABLE_ASOF_TS and generation identity / certification vintage (comparison context, not the feature-package context).

## Existing owning bodies (repository main)
- `tracker/build_output_check.py`: learned-derived builds must carry UPSTREAM_MODEL_ID, UPSTREAM_GENERATION_ID, GENERATION_AUTHORITY_CLASS (refusal LEARNED_DERIVED_WITHOUT_UPSTREAM_GENERATION_IDENTITY); upstream ancestry without fit refs refused (UPSTREAM_ANCESTRY_WITHOUT_LEARNED_DERIVATION). Tests in `test_r13_build_output.py`.
- `tracker/quant_intake_adapter._check_ancestry`: the two ids are ancestry EDGES checked against a supplied resolver's closure (query receipt, closure PASS, subject/upstream/fit-ref nodes reached, a content-carrying learned edge); otherwise UNKNOWN/held.

## Row-by-row (all PARTIAL stays PARTIAL)
| Row | Source says | Owning body today | Residual (exact) |
|---|---|---|---|
| 1 (q1) | MODEL_ID and MODEL_VERSION both required (p998) | MODEL_ID and GENERATION_ID carried and ancestry-checked; no UPSTREAM_MODEL_VERSION field anywhere in the package/intake bodies | Whether GENERATION_ID is the source's "version" is NOT stated by the sources read; Coder will not assume equality |
| 2 (q2) | TRAIN_WINDOW and EVIDENCE_CLASS (p998, p250, p296) | none for the upstream model; `check_fit_refs` covers fit-reference currency only, not an upstream model's train window or evidence class | No field, no value domain for UPSTREAM_EVIDENCE_CLASS, no window encoding in the sources read |
| 3 (q3) | PREDICTION_TS and a causal generation method (p998; nested OOF vs prospective described p997) | none | No timestamp semantics (identity vs causal/finalization, a known repeat bug class), no method enum |

## Why no code in #353 (SUPERSEDED IN PLACE by R56 BATCH 40; history kept)
[#353 said a generic opt-in port "would add no meaningful negative control". Root195 observed that was not established by a grep and that exact subject/readback correlation and a false relation are meaningful checks. Accepted: that sentence was my unestablished claim and is superseded.] What stays true: unconditional required package fields, and any codec/domain/VERSION==GENERATION equality, remain un-invented (p997 states the duty for features CONSUMED downstream; it is not a Tracker-package schema).

## R56 BATCH 40 repair (opt-in, candidate)
`admit(..., upstream_metadata_source=)`: a SUPPLIED subject-bound readback `source(feature_key, upstream_model_id, upstream_generation_id) -> dict|None` is compared with the package's `build_output` for the six p998-named keys (opaque, type-exact equality) and must echo THIS subject. Missing basis is HELD; foreign subject, changed value, malformed, uncopyable or raising readback FAILS; no source = legacy unchanged; no fit refs = never consulted. Test `test_r56_upstream_metadata_readback.py` (4 bodies; 8 author mutants: 7 killed at first, the snapshot mutant survived until I added an uncopyable-record control, then killed). NOT covered (exact): the causal relation to the evaluated forecast context at `MLConsumerPath.consume` (needs a supplied event->upstream relation port and its encoding; not authored in this batch, named next), the real metadata instances, and any claim that VERSION equals GENERATION_ID.

## Irreducible input (per row set 1-3)
- INPUT: statement of (a) whether UPSTREAM_MODEL_VERSION equals GENERATION_ID or is a separate field; (b) the evidence-class value domain; (c) the train-window and prediction-ts encodings and which timestamp class applies; (d) the causal-generation-method vocabulary; (e) whether the Tracker build package or only the ML consumer carries them.
- SOURCE-OWNER ROLE: the ML Core / Contract field-definition owner (Manager-side).
- BLOCKED ACTION: any claim that the all100 NL-0098 qualifiers are equivalent-covered; adding required package fields.
- RECOMMENDED SALLAH DECISION: none needed to proceed; if Manager wants these rows closed, have the field-definition owner state (a)-(e), then Coder authors the matching check with negative controls. Keep UR meanwhile.
