# Copilot Instructions — QA Engineering Labs

Read AGENTS.md, README.md, qa-project-inventory.json and the selected lab's README/test plan before changing files. Every child lab has an independent runtime, dependency set, services and test command.

## Quality rules
- Keep tests traceable to requirements, acceptance criteria and business risk.
- Cover positive, negative, boundary, state-transition and recovery behavior.
- API live tests must stay opt-in and excluded from deterministic default CI.
- Use synthetic fixtures and disposable databases; never commit real tokens, payment data, personal information or client environments.
- For payment/ledger flows, assert idempotency, balanced entries, atomicity and authorization—not only HTTP status.
- For DWH tests, preserve source-to-mart provenance, data-quality gate ordering, replay/idempotency and reconciliation semantics.
- Do not claim mobile/TV device testing without a documented device/build matrix.

## Repository operations
- Do not install all child dependencies into one environment.
- When child paths, dependencies, commands or workflow triggers change, update qa-project-inventory.json and run python scripts/validate_qa_inventory.py.
- Report exactly which child suite, services and runtime versions were tested. One green child suite is not whole-repository verification.
