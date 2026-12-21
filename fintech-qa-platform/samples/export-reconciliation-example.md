# Provider-to-ledger reconciliation report

**Result:** ATTENTION_REQUIRED  
**Data classification:** synthetic  
**Generated:** fixed example based on the committed synthetic input files

## Executive summary

- Provider rows: **5**
- Ledger rows: **5**
- Unique payment IDs: **6**
- Matched records: **3**
- Findings: **3**
- Missing provider records: **1**
- Missing ledger records: **1**
- Duplicate provider IDs: **0**
- Duplicate ledger IDs: **0**
- Amount mismatches: **1**
- Currency mismatches: **0**

## Totals by currency

| Currency | Provider rows | Provider total | Ledger rows | Ledger total | Difference (provider − ledger) |
|---|---:|---:|---:|---:|---:|
| KZT | 2 | 45.00 KZT | 1 | 35.00 KZT | 10.00 KZT |
| RUB | 3 | 278.00 RUB | 4 | 297.00 RUB | -19.00 RUB |

Totals are calculated independently by currency. They are not combined into a single grand total.

## Findings

- **REC-001 · MEDIUM · amount_mismatch** (PAY-0003): The provider and ledger amounts differ. Provider row: provider:4; ledger row: ledger:4.
- **REC-002 · HIGH · missing_ledger_record** (PAY-0005): A provider settlement row has no matching ledger posting. Provider row: provider:6; ledger rows: none.
- **REC-003 · HIGH · missing_provider_record** (PAY-0006): A ledger posting exists without a matching provider settlement row. Provider rows: none; ledger row: ledger:6.

## Limitations

- All input values are synthetic.
- The example assumes one row per payment ID in each source.
- It demonstrates file-level reconciliation only; it is not an accounting opinion or a live provider integration.
- The source files are not changed and payment IDs are not included in the report.

## Recommended next action

Inspect the referenced source rows in the local synthetic exports, confirm the differences and verify that the expected one-row-per-payment rule applies.
