# QA Engineering Labs — project audit

**Audit date:** 2026-12-17

## Current shape
A QA portfolio with Python API automation, contract-negative Booking API cases, Playwright checkout regression, a fintech payment/ledger platform, DWH data-quality testing and mobile/TV test-design materials.

## Strengths
- Explicit risk-based QA strategy and traceability approach.
- Strong executable evidence: 62 API tests, 31 contract/negative tests, 24 checkout scenarios and service-backed fintech/DWH labs.
- Covers unit/API/integration/UI/data-quality and recovery testing.
- CI workflows are split by project, which supports independent environments.
- Mobile/TV materials are explicitly described as test-design evidence rather than physical-device execution.

## Gaps and risks
1. Root README test counts and child workflow state can drift.
2. Child projects have different Python versions, services and dependency sets.
3. Some advanced extensions (dbt/Cube/mobile device matrices) are design-only and must not be presented as implemented.
4. Cross-project coverage needs a consistent evidence naming and release-summary convention.
5. Payment/DWH negative paths should stay tied to business invariants and reconciliation.

## Priority
Make the portfolio reproducible per child, strengthen test evidence and maintain strict status boundaries between code, CI, manual design and device execution.
