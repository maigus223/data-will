# Changelog

All notable changes to DataWill spec will be documented here.

## [0.1.1] - 2026-12-03

Clarifications only: every document valid under 0.1 stays valid and keeps the same meaning.

### Added
- `trigger_ids` on a right: which triggers grant it (absent = any trigger) (SPEC §5)
- `match` on an `accepted_proofs` entry: `all` (default) or `any` (SPEC §7)
- `attesters` on a proof: who may attest, K-of-N with `min_count` (SPEC §7)
- SPEC §6: several triggers combine as alternatives (OR); one `accepted_proofs` entry per trigger
- Validator: validates your own files (`python scripts/validate.py my-will.json`)
- Validator: checks timestamps, unique ids and every cross-reference (asset_id, trigger_id, trigger_ids, audience)
- Validator: warns on unknown types/permissions and on triggers that have no accepted proofs
- `tests/invalid/`: documents the validator must reject, checked in CI
- Examples: `attesters` and `inactivity_days` in the familial example, `trigger_ids` in the rich example

### Fixed
- `version` pattern accepted values such as `0.10` or `0.1abc`; now `0.1` or `0.1.x` only
- Timestamps were not really checked (the `date-time` format is ignored by default)
- Signature placeholder text differed between SPEC.md, examples/README.md and the examples

## [0.1.0] - 2026-10-05

### Added
- Initial experimental draft
- Document structure: version, id, declarant, assets, beneficiaries, triggers, accepted_proofs, timestamps
- Optional: instructions, previous_id, language, signature (optional in v0.1)
- Asset types: account, file, key, service, other (open list)
- Permissions: read, export, manage, delete, transfer (open list)
- Trigger types: death, incapacity, inactivity, custom (open list)
- Proof types: official_death_certificate, court_decision, attestation, inactivity_proof, medical_certificate, date_reached, custom (open list)
- 3 examples: simple, familial, riche (using @example.com)
- JSON Schema: schema/datawill-0.1.schema.json
- Validator: scripts/validate.py
- Static preview page index.html (no external requests) + scripts/sync_index.py to refresh its embedded copies
- Optional React demo in demo/ (reads files at build time)
- CI: GitHub Action validates examples and checks index.html is in sync
- Issue templates, CONTRIBUTING, SECURITY
- CITATION.cff ("Cite this repository" on GitHub)

### Changed
- Signature clarified as optional in v0.1 with placeholder allowed

### Fixed
- Examples now use @example.com (reserved) instead of @email.com
- Preview page no longer ships a truncated copy of the spec; its embedded copies are generated from the repository files
