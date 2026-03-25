# Phase-Wise Implementation Roadmap

## Phase 2 Kickoff Checklist (Current Status)
Status: Completed

- [x] Citation parser and baseline cross-verification report added (`processing/citation_verifier.py`).
- [x] SCR-style formatter added (`generation/scr_formatter.py`).
- [x] Section tagging upgraded to keyword + semantic-assisted classifier (`processing/section_tagger.py`).
- [x] Neutrality guardrails and deterministic outcome normalization added (`generation/post_processor.py`).
- [x] Endpoint wiring completed for citation verification and SCR formatted output (`main.py`).
- [x] Initial Phase 2 tests added (`tests/test_phase2.py`).
- [x] Strengthened external citation validation source integration with authoritative Indian acts list.
- [x] Added template compliance scoring for SCR structure (field-level presence and quality checks).

## Phase 1 Closure Checklist (Current Status)
Status: Completed

- [x] `DOC/DOCX` ingestion path implemented (`ingest/doc_loader.py` + `main.py` routing).
- [x] OCR fallback implementation wired for scanned PDFs (`ingest/ocr_fallback.py`, `ingest/pdf_loader.py`).
- [x] File integrity checks (extension, size, readability) and duplicate prevention (SHA-256 hash store).
- [x] Metadata extraction implemented with coverage scoring (`processing/metadata_extractor.py`).
- [x] IRAC/CREAC thematic summary generator implemented (`generation/summary_generator.py`).
- [x] Structured output expanded with required headnote fields (`generation/headnote_generator.py`, `main.py`).
- [x] Runtime capability reporting added for OCR and `.doc` support (`/health` and `/generate`).
- [x] Phase 1 automated tests added (`tests/test_phase1.py`): DOCX ingestion, OCR fallback path, duplicate detection, IRAC/CREAC structure, metadata quality report.

## Phase 0: Stabilization (2-4 days)
Goal: Make the current system reliable before adding scope features.

Tasks:
1. Lock dependency versions and freeze a working environment (`requirements.txt`, Docker parity).
2. Add startup checks for Firebase path, model availability, and DB accessibility.
3. Add structured logging and request IDs in `main.py`.
4. Add baseline tests for `/health` and `/generate` happy path.

Exit Criteria:
1. Local and Docker run consistently.
2. No runtime config surprises.
3. CI runs basic API tests.

## Phase 1: Compliance MVP (2-3 weeks)
Goal: Satisfy minimum Scope of Work functional clauses end-to-end.

Tasks:
1. Add `DOC/DOCX` ingestion pipeline with conversion to normalized text.
2. Implement OCR fallback in `ingest/ocr_fallback.py` for scanned pages.
3. Add file integrity checks (hash, type validation, size limits) and file-level duplicate detection.
4. Implement metadata extraction: case number, parties, counsel, coram, reservation/pronouncement dates, outcome, statutes, precedents, keywords.
5. Add IRAC/CREAC thematic summary generator in `generation/`.
6. Expand output contract to include required headnote fields: issues, facts, statutes/principles, findings/ratio, authorities, bench, outcome.

Exit Criteria:
1. Input support includes PDF + DOC/DOCX + scanned PDF.
2. Metadata is present for most clean judgments.
3. IRAC/CREAC sections are consistently produced.

## Phase 2: Headnote Quality and Legal Conformance (2-4 weeks)
Goal: Align output with Supreme Court headnote style and legal quality expectations.

Tasks:
1. Implement citation parser and cross-verification layer (statutes and precedents).
2. Add headnote formatter/template engine for SCR-style structure.
3. Improve section tagging from keyword rules to model-assisted classification.
4. Add neutrality guardrails (remove biasing language, keep judicial tone).
5. Add deterministic post-processing rules for bench composition and outcome lines.

Exit Criteria:
1. Citation verification coverage is reported per document.
2. SCR-style template compliance checklist passes.
3. Reviewer quality score reaches target threshold.

## Phase 3: Human-in-the-Loop QA Workflow (1-2 weeks)
Goal: Meet randomized reviewer checks and full audit logging requirement.
Status: In Progress

- [x] Build random sampling service for generated headnotes (`processing/qa_sampler.py`).
- [x] Design and implement QA database schema (`database/qa_store.py`).
- [x] Create reviewer APIs: approve/reject/comment (`main.py` -> `/reviews/{qa_id}`).
- [x] Persist QA logs with timestamps, user IDs, actions (`database/qa_store.py`).
- [x] Implement re-generation endpoint for reviewer feedback (`main.py` -> `/revision`).
- [x] Baseline QA audit trail persistence with PostgreSQL support.

## Phase 4: Knowledge Graph and Retrieval Enrichment (2-3 weeks)
Goal: Implement scope-mandated legal knowledge graph and use it for improved output quality.
Status: In Progress

- [x] Design and implement Knowledge Graph schema (Statutes, Maxims, Precedents) (`database/kg_store.py`).
- [x] Build entity extraction and relation mapping pipeline (`processing/kg_pipeline.py`).
- [x] Integrate KG extraction into the main generation workflow (`main.py`).
- [ ] Next: Use graph signals in retrieval/ranking to improve headnote completeness.

## Phase 5: Deliverables and Integration (1-2 weeks)
Goal: Produce required output formats and MHC exchange interfaces.

Tasks:
1. Add export renderers for `PDF`, `DOCX`, and `HTML`.
2. Add stable API contracts for exchange workflows.
3. Package lightweight SDKs (Python first) for MHC integration.
4. Add versioned schema and backward compatibility policy.

Exit Criteria:
1. Same content exports correctly in all required formats.
2. API docs and SDK usage examples are complete.
3. Integration tests pass with sample MHC-style payloads.

## Phase 6: Production Hardening (1-2 weeks)
Goal: Operational readiness for judicial environment.

Tasks:
1. Security hardening: auth scopes, file scanning, rate limits, secrets handling.
2. Observability: metrics, tracing, error dashboards.
3. Performance tuning: batch embedding, async I/O, caching.
4. Test expansion: unit, integration, regression, golden-output tests.

Exit Criteria:
1. SLA/SLO baseline is defined and monitored.
2. Security review items are closed.
3. Regression suite protects output quality.

## Suggested Build Order by Current Codebase
1. `ingest/` first (`pdf_loader.py`, `ocr_fallback.py`, new `docx_loader.py`, validator).
2. `generation/` second (IRAC + structured headnote fields + formatter).
3. `processing/` third (metadata extractor, better section classifier, citation parser).
4. `main.py` fourth (new endpoints, output format negotiation, QA hooks).
5. `tests/` continuously (start now, not at the end).

## Weekly Milestones
1. Week 1: Multi-format ingestion + OCR + file integrity checks.
2. Week 2: Metadata + IRAC/CREAC + expanded structured headnote JSON.
3. Week 3: Citation verification + SCR-style formatter + QA logging MVP.
4. Week 4: PDF/DOCX/HTML export + SDK/API contract + hardening.
