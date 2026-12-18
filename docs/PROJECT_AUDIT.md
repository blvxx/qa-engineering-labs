# QA Engineering Labs — project audit

**Audit date:** 2026-12-18

## Current shape

A QA portfolio with Python API automation, contract-negative Booking API cases, Playwright checkout regression, a fintech payment/ledger platform, DWH data-quality testing and mobile/TV test-design materials.

## Strengths

- Explicit risk-based QA strategy and traceability approach.
- Strong executable evidence across API, contract, checkout, fintech and DWH labs.
- Covers unit/API/integration/UI/data-quality and recovery testing.
- CI workflows are split by project, which supports independent environments.
- Payment/ledger tests include business invariants and a guarded local fault-injection drill.
- Mobile/TV materials are explicitly described as test-design evidence rather than physical-device execution.
- E2E portfolio links now point to the two real workflows for the Todo app and Workboard SPA; the documented scenario counts match the test declarations.

## Gaps and risks

1. **No machine-readable root inventory yet.** The repository contains multiple child projects with different test commands, dependencies, services and workflow boundaries.
2. **CI evidence summary is not generated.** Root documentation should eventually identify the tested commit SHA and workflow result without treating an old successful run as current-main evidence.
3. **README counts still need periodic reconciliation.** E2E counts were corrected in this pass; all other counts should continue to be checked against declarations and current run artifacts.
4. **Design-only extensions** (dbt/Cube/mobile device matrices) must not be presented as implemented or physically verified.
5. **Evidence conventions differ across children.** Standardize report naming and reviewer paths without merging environments.
6. **Payment and DWH negative paths** should remain tied to business invariants, replay semantics and reconciliation.

## Priority

Add a small root inventory and evidence checker without combining child dependencies. Then deepen fintech/DWH negative paths and make each flagship lab reproducible from its README.
