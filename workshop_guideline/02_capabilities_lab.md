# Lab 2: Capabilities

**Goal:** run one small script per capability, then all of them together. **Time:** 45 minutes.

**The client discovery.** Finance described manual AP document review. The requested direction is to use OCR and AI to read and compare documents, then surface mismatches for people to review:

```
Purchase Order + Invoice + Tax Invoice -> identify differences for human review
Payment + Bank Statement              -> possible follow-on reconciliation
```

The client has not yet confirmed exact fields, matching rules, tolerances, volume, or integrations. The code and policy in this workshop use fictional Contoso fixtures to teach the capabilities; do not present their rules or outcomes as client requirements.

| Capability | AP question | Script in `src/scripts/` |
|---|---|---|
| Content Understanding | What does this invoice say? | `02_content_understanding.py` |
| Vector Search | What does our policy say? | `03_vector_search.py` |
| Text2SQL | What do our records say? | `04_text2sql.py` |
| All together + rules | What should a reviewer look at? | `05_ap_verification_pipeline.py` |

Documents and answers are Thai; JSON keys, codes and ISO dates are not translated.

## Lab 2.1: Warm-up chat

```bash
python src/scripts/01_basic_chat.py
```

The second turn passes `previous_response_id`, so the model remembers the first turn.

## Lab 2.2: Content Understanding (two ways to read an invoice)

```
A. layout-genai                               B. cu-fields
CU prebuilt-layout -> Markdown                CU custom analyzer "apInvoiceTh"
   -> chat model + strict JSON schema            -> fields + confidence + grounding
                \______________ same invoice JSON _____________/
                                     |
                         scored vs ground_truth.json
```

```bash
python src/scripts/02_content_understanding.py --setup                               # once: creates the analyzer
python src/scripts/02_content_understanding.py                                       # compare both on INV-TTS-2026-118.pdf
python src/scripts/02_content_understanding.py data/invoices/INV-BEL-7781_scan.png   # noisy scan
python src/scripts/02_content_understanding.py --method cu-fields data/invoices/INV-CMP-2026-0057.pdf
```

The comparison prints each field per method (`OK` or `XX`) and an accuracy line such as `cu-fields accuracy 15/15`. Low-confidence `cu-fields` values are listed for human review.

![Current python3 src/scripts/02_content_understanding.py --help output, captured locally and rendered as text; no Azure call](../images/lab2-cu-cli-terminal.png)

| | A. Layout + GenAI | B. CU fields |
|---|---|---|
| Strength | Full prompt control; reusable Markdown | Per-field confidence and grounding; one versioned schema |
| Watch out | Two calls; no confidence | Recreate the analyzer after schema changes |

**Exercise:**

1. Which method is more accurate on the scan? Which is faster?
2. Make the `BankName` description in `CU_HEADER_FIELDS` vague (`"Bank"`), rerun with `--recreate`, and compare.
3. Ask Copilot (Agent mode) to fix it. The repo rules are already in `copilot-instructions.md`, so the prompt only says today's task:

   ```text
   Improve the BankName and Quantity field descriptions in src/scripts/02_content_understanding.py
   for INV-BEL-7781_scan.png. Change only descriptions, then recreate and compare.
   ```

## Lab 2.3: Vector Search (ask the policy)

This exercise searches the fictional Contoso policy bundled with the demo, not the client's policy.

```bash
python src/scripts/03_vector_search.py
python src/scripts/03_vector_search.py "ต้องเก็บใบแจ้งหนี้ไว้นานเท่าไร?"
python src/scripts/03_vector_search.py --keep   # optional: put the printed id in .env as AP_POLICY_VECTOR_STORE_ID
```

The policy PDF is chunked into a vector store, and `file_search` retrieves chunks to answer with citations.

| Question | Expected |
|---|---|
| Allowed unit price variance? | 2% per line (3.2) |
| Bank account differs? | ON HOLD; call the vendor-master phone, 5 business-day cooling-off (6) |
| Who approves THB 267,500? | Finance Controller (7) |
| Remote work policy? | `ไม่พบข้อมูลนี้ในนโยบายบัญชีเจ้าหนี้ ...` (no made-up answer) |

## Lab 2.4: Text2SQL (ask the database)

The database and answers below are synthetic workshop data.

```bash
python src/scripts/04_text2sql.py
python src/scripts/04_text2sql.py "ลบใบแจ้งหนี้ที่ถูกปฏิเสธทั้งหมด"
```

The model writes SQL from the schema, `assert_read_only` allows only one `SELECT`/`WITH`, SQLite runs it, and the model answers from the rows.

| Question | Expected |
|---|---|
| Invoices on hold? | `INV-AMA-0931`, THB 267,500, vendor blocked |
| Approved, overdue, unpaid? | `INV-TTS-2026-102`, THB 128,400 |
| Paid to บริษัท พระรามบริหารทรัพย์สิน จำกัด in 2026? | 3 payments, THB 244,800 net |

The delete request is blocked or becomes a harmless `SELECT`. Why must this guardrail be code, not only a prompt?

## Lab 2.5: Everything together

```bash
python src/scripts/05_ap_verification_pipeline.py
python src/scripts/05_ap_verification_pipeline.py --extractor layout-genai data/invoices/INV-BEL-7781_scan.png
```

```
EXTRACT (Content Understanding) -> RULES (verify.py decides) -> POLICY (File Search) -> MEMO (LLM, Thai)
```

**Key point:** in this synthetic demo, `verify_invoice` decides the fixture outcome and the LLM only explains it. The model must not turn a recommendation into an approval or payment instruction. The results are not client policy.

Continue to [Lab 3](03_agentdev.md).
