---
name: ap-payment-reconciliation
description: Compare recorded AP payments with bank statement entries after payment and list differences, missing debits and unmatched bank lines. Use for reconciliation, bank match or month-end payment checks.
---

# AP payment reconciliation (after payment)

1. Delegate to the LedgerAnalyst background agent: "กระทบยอด payments กับ bank statement" (it calls `reconcile_payments_to_bank`). The resource `references/recon_queries.md` explains the matching logic if a reviewer asks how it works.
2. Match on `bank_statement_entries.payment_reference = invoices.invoice_number`, then compare `payments.net_paid` with `debit_amount`. A matching reference alone does not prove a match.
3. Report four groups: matched (difference 0), amount differences, payments with no bank debit, bank debits with no invoice.
4. Show amounts in THB with two decimals and ISO dates. Never say the account is reconciled; say which items need a human to investigate.
5. Never write journals, adjust payments or change AP data.
