# Lab 5: Agent Framework workflows

**Goal:** run Agent Framework scripts first, see the flow each one builds, open them in DevUI, then optionally view them in the Lab 3 app. The scripts show graph routing, human review and multi-agent handoff. **Time: 40 minutes.**

Use the Lab 3 app on a trusted local machine. The examples use fictional data. Only `verify_invoice` decides APPROVED, ON HOLD or REJECTED; AI drafts cannot approve, pay or write to the AP database.

The four-source example from Lab 3 separates **pre-payment** review of PO, invoice and tax invoice from **post-payment** review of the payment record against the bank statement. The Agent Framework workflows below assist a person; they do not themselves implement separate invoice/tax-invoice extraction or authorize payment.

## 5.1 Run the scripts and see the flow (15 minutes)

Scripts come first; embedding an agent in the app is optional and comes last. Each script builds a real Microsoft Agent Framework workflow and prints its structure as a terminal drawing before it runs, in the spirit of LangGraph's `draw_ascii()`. Use `--flow-only` to see the structure without any Azure call:

```bash
python src/scripts/07_graph_workflow.py --flow-only      # graph: verify -> approved_memo / exception_memo
python src/scripts/08_human_review.py --flow-only        # human review: one executor that pauses
python src/scripts/09_multi_agent_handoff.py --flow-only # multi-agent: Triage and specialists
```

Choose the format with `--flow ascii` (default, boxes and arrows in the terminal; a dotted line is a conditional edge), `--flow mermaid` (paste into a Mermaid viewer or a Markdown preview; it is source text, not a picture, in a terminal), `--flow dot` (Graphviz) or `--flow none`. Without `--flow-only` the script prints the flow and then runs the workflow (this needs the Foundry values in `.env`):

```bash
python src/scripts/07_graph_workflow.py INV-TTS-2026-118.pdf
python src/scripts/08_human_review.py INV-TTS-2026-118.pdf   # continue / revise <text> / cancel
python src/scripts/09_multi_agent_handoff.py "ใบแจ้งหนี้ขอเปลี่ยนบัญชีธนาคาร ต้องตรวจอะไร?"
```

Things to notice:

- The graph flow shows two conditional edges from `verify`; the rules outcome selects the branch.
- The human-review flow has no edges: the pause (`request_info`) is not an edge, so the script adds a note explaining it.
- The drawing shows only edges to the next layer; other edges (such as back to Triage) are listed under it.
- The handoff flow is the structure the framework builds for the participants. Which specialist actually answers is chosen by the model and may vary. Treat AI text as unproven until you inspect the events or a trace.

## 5.2 Open the workflows in DevUI (10 minutes)

[Agent Framework DevUI](https://github.com/microsoft/agent-framework/tree/main/python/packages/devui) is a developer sample UI that runs a workflow from a browser and shows its graph and events. It is not for production. Install the declared dependency into your existing Python environment with `uv` (never `pip`; DevUI is a pre-release package):

```bash
uv pip install --python "$(which python)" -r requirements.txt
```

Start one DevUI with all three workflows, or only the one you want:

```bash
python src/scripts/12_devui.py            # graph, human review and handoff
python src/scripts/12_devui.py graph      # or: human, handoff
python src/scripts/12_devui.py --list     # show the entities; no server and no Azure call
```

Open `http://127.0.0.1:8080`. The server binds to `127.0.0.1` only. The launcher prints a new bearer token in the terminal each run (`DevUI token ...`); paste it into the UI if asked and never share it. To reuse one token, set `DEVUI_AUTH_TOKEN` in your shell, not in frontend code. Do not expose the port. The memo and specialist agents need the Foundry values in `.env`.

Choose an entity in the UI and click **Run Workflow**. A form opens asking for the input; its help text gives an example. For `ap_graph` and `ap_human_review` write a **request sentence in Thai**, not a file name: an AI intake agent reads the sentence, looks up the sample invoice list (invoice number, vendor, PO) and picks the file. Python checks the pick against the sample list, so the model cannot choose anything else, and the rules outcome still comes only from `verify_invoice`. If the sentence does not identify an invoice, the run stops with the list of samples. An exact file name still works and skips the model. For `ap_human_review` the run then pauses and shows a "Workflow needs your input" box: its `response` field starts as `continue`; replace it with `revise <text>` or `cancel` and click **Submit Response**:

| Entity | Input | What to observe |
|---|---|---|
| `ap_graph` (1) | `ช่วยตรวจใบแจ้งหนี้ของบริษัท ไทยเทคโซลูชันส์ ก่อนจ่ายเงินหน่อย` | the intake step picks `INV-TTS-2026-118.pdf`, `verify` runs, then the conditional edge to `exception_memo`; outcome stays **ON HOLD** |
| `ap_graph` (2) | `ช่วยตรวจใบแจ้งหนี้ของบริษัท สยามเครื่องใช้สำนักงาน ว่าพร้อมจ่ายไหม` | the intake step picks `INV-SOS-2026-0415.pdf`, `verify` runs, then the conditional edge to `approved_memo`; outcome **APPROVED** |
| `ap_human_review` | `ขอตรวจใบแจ้งหนี้ INV-TTS-2026-118 ก่อนจ่ายเงิน` | the run pauses for a reviewer; answer `revise <text>`, then `continue` or `cancel` |
| `ap_handoff` (policy) | `ตามนโยบาย ถ้าผู้ขายขอเปลี่ยนบัญชีธนาคาร ต้องทำอะไรบ้าง?` | `TriageAgent` card shows `เลือกส่งต่อ: TriageAgent → PolicyAgent`; the `PolicyAgent` card shows the answer |
| `ap_handoff` (rules) | `ผลตรวจใบแจ้งหนี้ INV-TTS-2026-118.pdf เป็นอย่างไร ทำไมจึงถูกพักไว้?` | routes to `VerifierAgent`, which calls `run_three_way_match` |
| `ap_handoff` (data) | `เปรียบเทียบยอดจ่ายสุทธิกับรายการเดินบัญชีของ INV-BEL-7702` | routes to `DataAgent` (THB 43,248 paid vs THB 42,800 debit) |

Run both `ap_graph` sentences and compare the branch each one takes: the rules outcome, not the model, decides it. Try other sentences too, such as naming a vendor (`เชียงใหม่ผลิตภัณฑ์กระดาษ`) or a PO number, or a vague one (`ตรวจใบแจ้งหนี้ให้หน่อย`) to see the request refused. Which file the model picks comes from the sentence and may vary; treat it as unproven until you check the file name shown in the first step.

For `ap_handoff` the `TriageAgent` card names the specialist it chose and the specialist's card shows its answer; agents that were only given the conversation and did not answer are hidden. In DevUI the handoff run ends after the specialist answers, with no pause for a follow-up; ask another question by starting a new run (the console script `09_multi_agent_handoff.py` still lets you ask follow-ups). The model picks the route, so it may differ between runs. Under DevUI the graph and review steps show short Thai fields and plain-text results instead of nested JSON, and the start form explains the request sentence (an unclear request is rejected with the valid sample list). The data and outcome codes are the same as the console scripts. DevUI shows workflow events, not proof of correct answers. The rules outcome still comes only from `verify_invoice`.

## 5.3 Put your own agent script in (10 minutes)

Create a script in `src/scripts/` for any agent type: a single agent, a sequential or graph workflow, or a handoff. For anything that is a workflow, call the shared helper so it prints its flow the same way:

```python
from src.scripts.lab5_common import add_flow_args, print_flow

# workflow = ...  # WorkflowBuilder, SequentialBuilder, HandoffBuilder ... .build()
print_flow(workflow, "ascii", notes=("Explain pauses or model-chosen routing here.",))
```

`add_flow_args(parser)` adds the same `--flow` and `--flow-only` options. Keep new scripts read-only: use `verify_sample` or `run_three_way_match` for any outcome, never write to the AP database, approve or pay, and use fictional data only. Give a model-driven agent no tool that does more than it needs.

## 5.4 Compare the workflows (8 minutes)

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

The optional static diagrams in `images/` can be regenerated with `python -m src.scripts.11_visualize_workflows`.

**Checkpoint:** identify which workflow determines the route, which pauses for a person and which delegates to a specialist, using the flow printed by each script.

## 5.5 Optional: view the workflows in the Lab 3 app

Do this after the scripts. If the Lab 3 app does not yet have a workflow panel, ask Copilot to add one:

```text
Extend the local Lab 3 app with a Thai Lab 5 panel at /?lab=5. Reuse
src/scripts/07_graph_workflow.py, 08_human_review.py and
09_multi_agent_handoff.py and the existing images/lab5-*-workflow.svg.
Show the diagrams, the current events and the human-review pause, revision,
continue and cancel actions. Support questions to the handoff workflow.
Keep workflow sessions in backend memory with a 15-minute expiry. Run the
backend on 127.0.0.1 only. Preserve existing
invoice behavior and keep verify_invoice as the sole outcome authority.
Use fictional data only and never update the AP database or make payments.
Add offline tests and run the Lab 3 checks.
```

Generated apps may differ from the screenshot.

### Panel: graph and human review

Start the backend on `127.0.0.1` and the frontend, then open `http://localhost:5173/?lab=5` and run:

1. Select the human-review workflow and start `INV-TTS-2026-118.pdf`; observe the rules result and memo.
2. Revise the draft, then continue. Confirm the outcome stays **ON HOLD**.

The diagram is static; the event list shows the current run. Sessions are in memory and expire after 15 minutes. The panel has no login: it is for a trusted local machine only, so keep the backend bound to `127.0.0.1` and do not expose it on a network.

![Lab 5 workflow panel](../images/lab5-workflow-panel.png)

### Panel: multi-agent handoff

In the same panel, choose the multi-agent handoff workflow and ask: `ใบแจ้งหนี้ขอเปลี่ยนบัญชีธนาคาร ต้องตรวจอะไร?` Observe the event list and specialist handoff. Routing is model-selected and may vary.

Also ask: `เปรียบเทียบยอดจ่ายสุทธิกับรายการเดินบัญชีของ INV-BEL-7702`. Routing can vary; if the request reaches DataAgent, compare its answer with the SQL and rows shown in Lab 2 and the Lab 3 example: the fictional payment is THB 43,248 and the statement debit is THB 42,800. A person must review the THB 448 difference. The event list does not show the agent's SQL, so inspect an actual trace if you need evidence of tool use.

![Lab 3 four-source example used for the post-payment question](../images/lab3-four-source-review.png)

**Optional after the workshop:** integrate the prepared memo agent into the reviewer app. Keep the existing rules result separate from the AI memo, and run the Lab 3 checks.
