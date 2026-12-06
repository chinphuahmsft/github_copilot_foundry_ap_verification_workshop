---
name: ap-pre-payment-review
description: Review invoices before payment (PO, goods receipt, invoice, tax invoice) using the deterministic AP rules. Use for "ตรวจก่อนจ่าย", ready-to-pay or why-on-hold questions.
---

# AP pre-payment review

1. Delegate to the InvoiceVerifier background agent: "ตรวจใบแจ้งหนี้ตัวอย่างทุกใบ" (it calls `verify_all_sample_invoices`) or name the files (it calls `run_three_way_match` per file).
2. Copy the outcome code (APPROVED / ON HOLD / REJECTED), approver and withholding tax exactly as returned. Never choose, soften or change an outcome.
3. List every failed or held check with its check id, policy section and the values compared (PO vs GRN vs invoice, VAT, vendor bank, duplicates).
4. Ask the PolicyResearcher for the policy section that explains each exception and cite it.
5. If a file is unknown or a rule errors, report "ข้อมูลไม่เพียงพอ" for that file. Do not guess.
6. Next steps are recommendations for a human reviewer only. Never approve, pay or change AP data.
