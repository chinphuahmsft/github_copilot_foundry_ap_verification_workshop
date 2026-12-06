# Read-only reconciliation queries (SQLite)

## Payments vs bank debits
```sql
SELECT i.invoice_number, i.status, p.payment_date, p.net_paid,
       b.statement_entry_id, b.transaction_date, b.debit_amount,
       ROUND(p.net_paid - COALESCE(b.debit_amount, 0), 2) AS difference
FROM invoices i
JOIN payments p ON p.invoice_id = i.invoice_id
LEFT JOIN bank_statement_entries b ON b.payment_reference = i.invoice_number
ORDER BY i.invoice_number;
```

## Bank debits with no invoice
```sql
SELECT b.*
FROM bank_statement_entries b
LEFT JOIN invoices i ON i.invoice_number = b.payment_reference
WHERE i.invoice_id IS NULL;
```
