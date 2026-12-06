---
name: ap-exception-aging
description: Prioritise open AP invoices (ON_HOLD, PENDING, APPROVED not yet paid) by due date against the AP as-of date. Use for aging, backlog, due-soon or what-to-work-first questions.
---

# AP exception aging

1. Ask the LedgerAnalyst for open items as of the as-of date in your instructions (it calls `open_invoice_aging`).
2. The tool computes days to due (negative means overdue) and the bucket: overdue, due_7_days, later. Keep its order: bucket first, larger amounts first.
3. Point out items whose recorded status needs attention, such as an overdue APPROVED or PENDING invoice.
4. For an ON_HOLD item, ask the InvoiceVerifier for the reason only if its file is in the sample list; otherwise say the reason is not available.
5. Database status is a recorded state, not a new decision. Never change it.
