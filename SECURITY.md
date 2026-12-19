# Security Policy

Report suspected vulnerabilities privately through GitHub's security reporting feature when enabled. Do not publish tokens, payment data, personal data, real client environments or exploit details in public issues.

QA safety boundaries:
- Live API tests remain opt-in and must not be required for ordinary CI.
- Use disposable databases and synthetic payment/ledger fixtures.
- Preserve authorization, idempotency, ledger balance, data integrity and rollback checks.
- Do not claim physical-device or mobile compatibility testing unless device/build/OS results are documented.
- Remove credentials and personal information from screenshots, traces and reports.
