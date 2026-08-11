# AGENTS.md

## Project Mission

This repository builds the Bihar advocate data layer for Advocate Finder.

## Source-Of-Truth Policy

- Prefer official eCourts / District Court sources.
- Do not introduce unrelated data sources without an explicit project requirement.
- Preserve source URLs and document metadata where possible.
- Do not fabricate missing advocate information.

## Scope

Current: 7-8 district pilot.

Long-term: 38 Bihar districts.

The pilot must use the same architecture intended for the 38-district system.

## Engineering Principles

- Understand existing code before modifying it.
- Prefer small, focused changes.
- Do not rewrite working components unnecessarily.
- Do not introduce dependencies without justification.
- Keep scraping, parsing, normalization, validation, and storage responsibilities separated where practical.
- Make failures observable.
- Preserve raw/source information needed for debugging and reprocessing.
- Do not silently discard records.
- Do not silently invent missing values.

## Data Principles

- Raw source data and normalized data should be distinguishable.
- Preserve provenance.
- Make district/source/document relationships explicit.
- Handle duplicates deterministically.
- Do not use AI/LLM guesses to fill missing factual fields.

## Testing Principles

Before changing parsing behavior:

- Run existing tests/checks.
- Test against representative documents.
- Test malformed/missing data.
- Test duplicate handling.
- Verify output counts.

## Git Principles

- Do not commit secrets.
- Do not commit local virtual environments.
- Do not commit temporary/debug files.
- Keep commits focused.
- Do not rewrite another engineer's unrelated work.

## Agent Behavior

Before coding:

1. Inspect the repository.
2. Read `CONTEXT.md`.
3. Read the relevant source files.
4. Explain the proposed change briefly.
5. Make the smallest appropriate change.
6. Run relevant tests/checks.
7. Report exactly what changed and what was tested.

Do not make broad architectural changes unless explicitly requested.
