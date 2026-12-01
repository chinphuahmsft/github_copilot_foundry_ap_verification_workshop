# Lab 5: Agent Framework workflows

**Goal:** see graph routing, human review and multi-agent handoff. **Time: 30 minutes.**

Use the Lab 3 app on a trusted local machine. The examples use fictional data. Only `verify_invoice` decides APPROVED, ON HOLD or REJECTED; AI drafts cannot approve, pay or write to the AP database.

The four-source example from Lab 3 separates **pre-payment** review of PO, invoice and tax invoice from **post-payment** review of the payment record against the bank statement. The Agent Framework workflows below assist a person; they do not themselves implement separate invoice/tax-invoice extraction or authorize payment.

If the Lab 3 app does not yet have a workflow panel, ask Copilot to add one:

```text
Extend the local Lab 3 app with a Thai Lab 5 panel at /?lab=5. Reuse
src/scripts/07_graph_workflow.py, 08_human_review.py and
09_multi_agent_handoff.py and the existing images/lab5-*-workflow.svg.
Show the diagrams, the current events and the human-review pause, revision,
continue and cancel actions. Support questions to the handoff workflow.
Keep workflow sessions in backend memory with a 15-minute expiry and require
the AP_LAB5_TOKEN from the backend environment on every session request.
Never put the token in source code or a VITE variable. Preserve existing
invoice behavior and keep verify_invoice as the sole outcome authority.
Use fictional data only and never update the AP database or make payments.
Add offline tests and run the Lab 3 checks.
```

Generated apps may differ from the screenshot. The graph example can also be run from the terminal:

```bash
python src/scripts/07_graph_workflow.py INV-TTS-2026-118.pdf
```

## 5.1 Visualize graph and human review (12 minutes)

In the repository-root `.env`, set `AP_LAB5_TOKEN` to a unique random value of at least 32 characters, then restart the backend. Open `http://localhost:5173/?lab=5`, enter the token and run:

1. Select the human-review workflow and start `INV-TTS-2026-118.pdf`; observe the rules result and memo.
2. Revise the draft, then continue. Confirm the outcome stays **ON HOLD**.

The diagram is static; the event list shows the current run. Sessions are in memory and expire after 15 minutes. The token is demo protection, not production authentication. Never put it in frontend code, `VITE_*` variables or chat.

![Lab 5 workflow panel before entering the local token](../images/lab5-workflow-panel.png)

## 5.2 Visualize multi-agent handoff (10 minutes)

In the same panel, choose the multi-agent handoff workflow and ask: `ใบแจ้งหนี้ขอเปลี่ยนบัญชีธนาคาร ต้องตรวจอะไร?` Observe the event list and specialist handoff. Routing is model-selected and may vary.

Also ask: `เปรียบเทียบยอดจ่ายสุทธิกับรายการเดินบัญชีของ INV-BEL-7702`. Routing can vary; if the request reaches DataAgent, compare its answer with the SQL and rows shown in Lab 2 and the Lab 3 example: the fictional payment is THB 43,248 and the statement debit is THB 42,800. A person must review the THB 448 difference. The event list does not show the agent's SQL, so inspect an actual trace if you need evidence of tool use.

![Lab 3 four-source example used for the post-payment question](../images/lab3-four-source-review.png)

## 5.3 Compare the workflows (8 minutes)

| Workflow | What controls the next step? |
|---|---|
| Graph | A deterministic edge from the rules outcome |
| Human review | A reviewer response resumes or cancels a paused draft |
| Multi-agent | The model chooses an allowed specialist |

Run the offline checks:

```bash
python src/scripts/ap_tools.py
python -m unittest src.scripts.test_lab5
```

The matching console examples are in `src/scripts/07_graph_workflow.py`, `08_human_review.py` and `09_multi_agent_handoff.py`. The optional diagrams can be regenerated with `python -m src.scripts.11_visualize_workflows`.

**Checkpoint:** identify which workflow determines the route, which pauses for a person and which delegates to a specialist. AI text is not proof that a tool ran; inspect the events or trace.

**Optional after the workshop:** integrate the prepared memo agent into the reviewer app. Keep the existing rules result separate from the AI memo, and run the Lab 3 checks.
