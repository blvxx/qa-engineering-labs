# Provider-to-Ledger Export Reconciliation

## What it checks

The local CLI compares two agreed CSV exports:

- the payment provider's settlement export;
- the internal system's ledger-posting export.

It identifies:
- payment IDs present in one source but missing from the other;
- duplicate payment IDs within either export;
- amount differences;
- currency-code differences;
- aggregate totals by currency, without combining unlike currencies.

The utility writes JSON, Markdown and self-contained HTML reports. The HTML file opens locally in a browser, has no external assets or network calls, and can be printed or saved as PDF by the recipient. It does not connect to a provider, bank, database or API, and it does not change the source CSV files.

## Input format

Each CSV must contain these three logical fields (header matching is case-insensitive and ignores surrounding spaces):

| Column | Meaning | Example |
|---|---|---|
| payment_id | Stable, pseudonymised match key | SYN-1001 |
| amount_minor | Non-negative integer in the currency's minor units | 12500 |
| currency | Three-letter currency code | RUB |

The tool assumes one row per payment ID in each source. A ledger that records one payment as multiple journal lines, partial captures, fees or refunds needs an agreed composite match key or a pre-aggregation rule. Do not treat those accounting models as duplicate errors without first confirming the intended model.

The parser validates field syntax and keeps all calculations in integer minor units. Currency totals are separate. Common two-decimal currencies are formatted as decimal amounts; other three-letter codes are displayed in minor units rather than guessed.

## Run the synthetic sample

From the fintech-qa-platform directory:

    python scripts/reconcile_exports.py --provider-csv samples/provider-settlement.csv --ledger-csv samples/ledger-postings.csv --output-dir reports/export-reconciliation
    pytest tests/test_reconcile_exports.py -q

The sample intentionally contains an amount mismatch, one provider row without a ledger posting, and one ledger row without a provider settlement.

GitHub Actions runs the same command and uploads the generated report as the fintech-export-reconciliation-demo artifact.

## Client-data procedure

For real work:
1. Obtain written authorisation and agree the exact source exports and reconciliation rule.
2. Export only the fields needed for the agreed flow.
3. Replace original payment identifiers with consistent pseudonymous IDs in both exports before running the tool.
4. Remove customer names, email addresses, phone numbers, card data, tokens, bank-account details and unrelated columns.
5. Run locally in a private, approved workspace; do not upload exports to GitHub or this public repository.
6. Transfer only the approved report through the client's agreed secure channel.
7. Delete working exports and generated evidence according to the agreed retention schedule.

The report replaces payment IDs with PAY-0001-style references and points to source row numbers. It does not include raw IDs or source file paths. The original source rows remain with the client, who can resolve each row reference locally.

## Interpretation and limitations

A PASS means only that the supplied rows match under the agreed key and one-row-per-payment assumption. It does not establish that:
- a payment was authorised or finally settled;
- the provider export is complete or authentic;
- the ledger posting has the correct accounting classification;
- fees, refunds, reversals, chargebacks or split settlements were modelled correctly;
- the whole client system is defect-free.

A finding must be investigated with the client system owner before changing any financial records. The tool produces evidence for review; it does not post, repair, reverse or reconcile transactions automatically.
