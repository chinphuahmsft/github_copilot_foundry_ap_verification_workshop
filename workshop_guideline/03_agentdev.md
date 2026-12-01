# Lab 3: Build the review app

**Time: 45 minutes.** Build a Thai AP demo with Copilot using the repository fixtures and rules. Client-specific rules remain unconfirmed.

## Plan and implement

In Copilot Chat, choose **Plan** and use this prompt:

```text
Build a local Thai AP review app from data/meeting_transcript.txt.
Use the existing synthetic Contoso fixtures and repository rules.
Create the React/Vite frontend in src/frontend/ and FastAPI backend in
src/backend/. Include invoice review, a reviewer queue and chat.
Show a linked fictional four-source example using
data/four_source/invoice-INV-BEL-7702.json,
data/four_source/tax-invoice-INV-BEL-7702.json, and the matching PO, payment
and bank-statement entries in data/ap_database.sql. Load the SQL into an
in-memory SQLite database and query it read-only. Display PO, invoice and tax
invoice side by side for human review, showing customer, vendor, amounts and
document dates where present. Explicitly show missing fields. Label PO amounts
before VAT separately from invoice amounts including VAT. Separately show the
recorded net payment and bank-statement debit after payment, their dates and
their difference. Do not treat different date types or gross/net amounts as
automatic discrepancies; do not infer missing data or invent matching rules.
The historical example is already paid: do not submit it as a new invoice.
Do not use the comparison or bank statement to change the verify_invoice result.
Use CU prebuilt Layout followed by GenAI for invoice extraction, without
configuring CU model defaults or creating custom analyzers.
Keep AI and credentials in Python. Do not invent client rules or integrations.
```

Check the plan respects the repository instructions, then choose **Implement Plan**.

## Run and explore

```bash
# Terminal 1
python -m uvicorn src.backend.main:app --host 127.0.0.1 --port 8000 --reload
# Terminal 2
cd src/frontend && npm install && npm run dev -- --host 127.0.0.1
```

Open `http://localhost:5173`. Load a sample, verify it, open the top queue item, and ask why it needs review. File extraction and chat use Azure; sample loading and rule checks are offline.

![Review app using synthetic sample data](../images/lab3-ap-app-current.png)

Then load the **four-source example**. Your generated layout may differ:

![Four-source historical review showing pre-payment documents and post-payment statement](../images/lab3-four-source-review.png)

- **Before payment:** compare PO `PO-2026-0092`, invoice `INV-BEL-7702`, and tax invoice `TAX-BEL-7702`. The PO has no customer field in the sample database. Its THB 40,800 is before VAT; the invoice and tax invoice each show THB 43,656 including VAT. Dates describe different documents and need not be equal.
- **After payment:** recorded net payment is THB 43,248 and statement entry `BST-004` is THB 42,800, a THB 448 difference for a person to investigate. The fictional payment already includes THB 408 withholding tax.
- Separate fictional invoice and tax-invoice PDFs and their corresponding structured JSON fixtures are in `data/four_source/`. This example displays the JSON, not OCR output. Existing incoming invoice PDFs combine invoice and tax-invoice details; use them to practice CU Layout and GenAI extraction. Comparing independently uploaded invoice and tax-invoice PDFs is not provided by the supplied scripts.
- This historical case is already paid. Do not rerun it as a new invoice: the existing verifier checks invoice history for duplicates. The comparison is not a decision, and only `verify_invoice` determines an invoice outcome. No payment or AP database update occurs.

Run the local checks:

```bash
python src/scripts/check_workshop_api.py
python -m unittest discover -s src/backend -p 'test_*.py'
cd src/frontend && npm run build
```

## Improve the UI with the UX stand-in

In a new Copilot chat, keep the general agent selected and request:

```text
Use the user-experience-standin to improve the frontend. Follow its review
cycle, preserve behavior and Thai UI, then run the checks above.
```

Review the agent's three reports in `.github/ux-feedback/` and the delegated tool activity. The agent profile defines the persona, goals, output folder and report names.

## Use Copilot skills and agents

In Copilot Chat, open **Open Customizations** or run **Chat: Open Customizations** from the Command Palette. Inspect **Agents**, **Instructions**, **Skills**, **Tools** and **MCP Servers**.

Instructions apply by scope. The customization panel shows what is available; chat activity shows what was actually used.

With the app running, invoke `/teach` in VS Code Copilot Chat to learn the app architecture:

```text
/teach Explain the architecture of the app we built, including its frontend, backend, and verify_invoice.
```

The skill creates learning files in the workspace. Review them before keeping or committing them.

Next, open Copilot CLI in the VS Code integrated terminal and run:

```text
/fleet In parallel, use @user-experience-standin to review the running app and use the workspace security-review skill in .github/skills/security-review/SKILL.md to review the app for vulnerabilities. Explain how /fleet delegates work to subagents and how to inspect their activity. Return separate findings; do not edit application code.
```

Use `/tasks` in Copilot CLI to inspect the reviews. Check that the UX agent and security-review **skill** were actually used. `/fleet` is a Copilot CLI command, not a VS Code Chat slash command.

**Checkpoint:** app starts, the selected sample's rules result is shown, all four sources are visible in their appropriate stages, and the offline checks pass.

Continue to [Lab 4](04_foundry_portal.md).
