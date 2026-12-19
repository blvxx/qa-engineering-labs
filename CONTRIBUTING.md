# Contributing

This repository is a monorepo of independent QA, integration and data-quality labs. Work on one child project at a time.

1. Read AGENTS.md, README.md, qa-project-inventory.json and the selected child project's README/test plan.
2. Install only that child's requirements and services; do not combine every lab into one environment.
3. Keep deterministic tests offline by default. Live API checks must remain opt-in and bounded.
4. Use synthetic fixtures; do not commit real payment data, personal data, tokens or client environments.
5. Tie tests to requirements, acceptance criteria and business invariants.
6. Record exact environment, workflow and test result. Update counts only from test reports.
7. Update qa-project-inventory.json if paths, dependencies, commands or workflow triggers change, then run its validator.
