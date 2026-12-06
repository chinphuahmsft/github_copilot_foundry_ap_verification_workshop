---
name: payment-run-check
description: Go / no-go check before the weekly supplier payment run, written for non-accountants. The system has already read (OCR) and rule-checked every invoice; this skill investigates what is left across invoices, bank and policy, then creates a CFO brief and supplier follow-up drafts as real files. Use for "ก่อนกดโอน", "รอบโอนเงิน", "payment run", "จ่ายได้ไหม" or when the user asks for a CFO summary or supplier emails.
---

# Payment run check (ก่อนกดโอนเงินรอบศุกร์)

The system already did the per-invoice work: OCR read each document and `verify_invoice` decided APPROVED / ON HOLD / REJECTED. Do not redo or second-guess that. Your job is what one invoice at a time cannot see: conflicts between AP records and the bank, unexplained money, what to do next, and who to tell.

## Todos (add them all with one `todos_add`)

1. อ่านผลตรวจของระบบและจัดช่อง (InvoiceVerifier)
2. เทียบการจ่ายเงินกับธนาคาร (LedgerAnalyst)
3. หาข้อนโยบายของทุกข้อยกเว้น (PolicyResearcher)
4. สร้างไฟล์สรุปให้ CFO (save_cfo_brief)
5. สร้างไฟล์ร่างติดตามผู้ขาย (save_supplier_followups)

## Steps

1. Start the three background tasks in the same turn so they run in parallel:
   - InvoiceVerifier: "งานรอบโอนเงิน: เรียก payment_run_triage และ verify_all_sample_invoices แล้วรายงานช่องและยอดรวม".
   - LedgerAnalyst: "กระทบยอด payments กับ bank statement และดึงรายการค้าง ณ วันที่ปิดงาน".
   - PolicyResearcher: "หาหมวดนโยบายเรื่อง เลขบัญชีผู้ขายเปลี่ยน, จำนวนรับไม่ครบ, ราคาต่อหน่วยเกิน, ผลรวมไม่ตรง และระดับผู้อนุมัติ".
2. Wait with `background_agents_wait_for_first_completion` until all three finish, then `background_agents_get_task_results`. Mark todos 1-3 complete.
3. Lanes come from `payment_run_triage` (code). Never move an item to another lane:
   - 🟢 โอนได้ = APPROVED. 🟡 พักไว้ก่อน = other ON HOLD / REJECTED. 🔴 สงสัยมิจฉาชีพ = bank account differs from vendor master. 🔍 เงินไม่ตรงกับธนาคาร = reconciliation exceptions.
4. Call `save_cfo_brief`. Code writes the file name, 4-lane summary, totals, lane table, next step and owner per case, and sources. You write only `plain_summary_th`: 2-4 plain sentences on the biggest risk and what the CFO must decide, using document numbers exactly as the tool's lanes show.
5. Call `save_supplier_followups` with one Thai draft per case in the checklist (fraud, hold and bank lanes; no draft for 🟢), each under a `## <document number>` heading: ถึงใคร, ช่องทาง, หัวเรื่อง, 3-5 lines with exact THB numbers. 🔴 case = phone callback script to the vendor-master number, never the invoice contact. Bank items go to Treasury or the bank. If the tool replies `MISSING`, call it again with drafts for every listed case. Mark todos 4-5 complete.
6. Call `todos_complete` for every remaining todo BEFORE writing the answer, so the answer is written once. Final answer in plain Thai: the four totals, the 🔴 item first, the two file paths returned by the tools, and "พิมพ์ /files เพื่อดูไฟล์".

## Never

Approve, pay, send email, change an outcome, or write to the AP database. Never say a file was created unless the save tool returned "Created ...".
