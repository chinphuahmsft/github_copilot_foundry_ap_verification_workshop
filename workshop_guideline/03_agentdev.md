# Lab 3: Build the review app

**Time: 45 minutes.** Build a Thai AP demo with Copilot using the repository fixtures and rules. Client-specific rules remain unconfirmed.

## The scenario in plain terms

**AP (Accounts Payable) is money going out:** paying the suppliers we buy goods and services from. It is not money customers pay us (that is Accounts Receivable, AR, and not part of this workshop). In this story, Contoso, a fictional company, is the buyer, and suppliers send Contoso bills.

Each purchase leaves a paper trail, and the app helps an AP officer check it at two moments:

| Moment | Documents | Question |
|---|---|---|
| **Before we pay** | **PO** (purchase order: what Contoso ordered and agreed to pay), **Invoice** (the supplier's bill), **Tax Invoice** (the Thai VAT document from the supplier) | Do they agree on supplier, items, quantity and amount? If not, hold the bill for a person to review instead of paying it |
| **After we pay** | **Bank Statement** (Contoso's bank account record) | Did the money we recorded as paid really leave our account, for the same amount? |

```
 Contoso ──PO──> Supplier ──Invoice + Tax Invoice──> Contoso AP
                                                         │ before payment: compare PO / Invoice / Tax Invoice
                                                         v
                                          rules (verify_invoice): APPROVED / ON HOLD / REJECTED
                                                         │ payment made by people, outside this app
                                                         v
                                          after payment: compare recorded payment with Bank Statement
```

The app only reads, compares and explains. It never approves, pays or changes the AP database; people do that. All companies, documents and amounts are synthetic.

## Plan and implement

In Copilot Chat, choose **Plan** and use this prompt:

```text
Build a local Thai AP review app based on data/requirements.txt.
Read the complete requirements and follow the repository instructions.
```

Check the plan respects the repository instructions, then choose **Implement Plan**.

The fictional dialogue in `data/meeting_transcript.txt` provides discovery context; it is not a real meeting transcript. The requirements file adds the workshop constraints and user-provided clarifications.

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

- **Before payment:** compare PO `PO-2026-0092`, invoice `INV-BEL-7702`, and tax invoice `TAX-BEL-7702`. The PO has no customer field in the sample database (on a supplier's invoice the "customer" is Contoso, the buyer). Its THB 40,800 is before VAT; the invoice and tax invoice each show THB 43,656 including VAT. Dates describe different documents and need not be equal.
- **After payment:** recorded net payment is THB 43,248 and statement entry `BST-004` is THB 42,800, a THB 448 difference for a person to investigate. The fictional payment already includes THB 408 withholding tax (in Thailand the buyer keeps a small percentage of some payments and pays it to the Revenue Department, so the supplier receives slightly less than the invoice total).
- Separate fictional invoice and tax-invoice PDFs and their corresponding structured JSON fixtures are in `data/four_source/`. This example displays the JSON, not OCR output. Existing incoming invoice PDFs combine invoice and tax-invoice details; use them to practice CU Layout and GenAI extraction. Comparing independently uploaded invoice and tax-invoice PDFs is not provided by the supplied scripts.
- This historical case is already paid. Do not rerun it as a new invoice: the existing verifier checks invoice history for duplicates. The comparison is not a decision, and only `verify_invoice` determines an invoice outcome. No payment or AP database update occurs.

Run the local checks:

```bash
python src/scripts/check_workshop_api.py
python -m unittest discover -s src/backend -p 'test_*.py'
cd src/frontend && npm run build
```

## Use Copilot skills and agents

In Copilot Chat, open **Open Customizations** or run **Chat: Open Customizations** from the Command Palette. Inspect **Agents**, **Instructions**, **Skills**, **Tools** and **MCP Servers**.

Instructions apply by scope. The customization panel shows what is available; chat activity shows what was actually used.

With the app running, invoke `/teach` in VS Code Copilot Chat to learn the app architecture:

```text
/teach Explain the architecture of the app we built, including its frontend, backend, and verify_invoice.
```

The skill creates learning files in the workspace. Review them before keeping or committing them.

Next, open Copilot CLI in the VS Code integrated terminal and run:

```
copilot
```

```text
/fleet In parallel, use user-experience-standin agent to review the running app and use /security-review to review the app for vulnerabilities.
```

```
Please implement/improve UI based on the UX feedback
```

Use `/tasks` in Copilot CLI to inspect the reviews. Check that the UX agent and security-review **skill** were actually used. `/fleet` is a Copilot CLI command, not a VS Code Chat slash command.

Review the agent's three reports in `.github/ux-feedback/` and the delegated tool activity. The agent profile defines the persona, goals, output folder and report names.


**Checkpoint:** app starts, the selected sample's rules result is shown, all four sources are visible in their appropriate stages, and the offline checks pass.

Continue to [Lab 4](04_foundry_portal.md).

