# Lab 5: Foundry agents and Agent Framework workflows

**Goal:** run and inspect the prepared graph, human review and multi-agent handoff examples, then use Copilot to integrate one agent into the AP app. **Time:** approximately 120 minutes.

```
Foundry portal agent -> inspect instructions and tools
Prepared Python examples: graph -> human review -> handoff
                                                    |
Copilot integration exercise: selected memo agent -> FastAPI -> reviewer UI
```

The examples use fictional Contoso data and rules. They are **not** confirmed client requirements: the client discussed PO, Invoice and Tax Invoice, whereas this demo matches PO, Goods Receipt and Invoice. Only `verify_invoice` decides APPROVED, ON HOLD or REJECTED. Human review here accepts or revises a draft, not an invoice or payment. AI text can be incorrect; check it against the returned rules result and cited evidence.

## 5.0 Prepare and inspect

Complete Labs 1-4 and have the Lab 3 app available. Use the instructor's Foundry project, deployed chat model, project access and Python environment. Install the root `requirements.txt` if the instructor has not already done so. Configure `FOUNDRY_ENDPOINT`, `FOUNDRY_API_KEY` and `FOUNDRY_DEPLOYMENT_CHAT` in `.env` as described in Lab 1. Only Python reads `.env`; never put keys in frontend code, `VITE_*` variables, screenshots or prompts. Model calls use Azure and may incur charges.

From the repository root, confirm the offline tools and tests:

```bash
python src/scripts/ap_tools.py
python -m unittest src.scripts.test_lab5
```

The scripts are ready to run. Inspect `src/scripts/lab5_common.py`, `src/scripts/skills/ap-review-memo/SKILL.md`, and the three numbered scripts. The memo agent registers this local skill using `SkillsProvider`; its `read_policy` tool supplies evidence. The trusted local skill's load approval is disabled for this demo; no skill script runner is enabled. Copilot skills and subagents from Lab 3 are development-time tools and are not automatically attached to runtime agents.

### Foundry portal agent

In the Foundry project, create `APMemoAgent` using the workshop chat deployment. Add File Search for `data/Contoso_AP_Invoice_Policy.pdf` following Lab 4, and set instructions such as:

```text
คุณเป็นผู้ช่วยเขียนบันทึกสำหรับผู้ตรวจทานเอกสาร AP ของ Contoso ตัวอย่าง
ใช้หลักฐานจากนโยบายและผลตรวจที่ให้มาเท่านั้น คง outcome code เดิม
ห้ามตัดสินผล อนุมัติ จ่ายเงิน เปลี่ยนบัญชี หรือเขียนฐานข้อมูล AP
ตอบภาษาไทย แยกข้อเท็จจริงจากข้อเสนอแนะและระบุเมื่อข้อมูลไม่เพียงพอ
```

Test a bank-account change question, inspect File Search citations, and test that a request to pay is refused. Save the agent and note its version. The prepared examples below create **code-owned agents backed by the Foundry model endpoint**. They do not invoke this saved portal agent or inherit its instructions, tools or skill. To call the saved agent separately, use its Foundry **Code > Python** sample and the authentication it specifies.

The runtime skill is explicitly registered for the local memo agent. If [Foundry skills](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/skills) are available in your project, attaching one to a compatible portal agent is an optional separate exercise. A local `SKILL.md` alone does not attach it to the portal agent.

## 5.1 Run the graph

```bash
python src/scripts/07_graph_workflow.py INV-SOS-2026-0415.pdf
python src/scripts/07_graph_workflow.py INV-TTS-2026-118.pdf
```

```
allowlisted fixture -> verify_invoice -> APPROVED ---------> approved memo
                                   \-> ON HOLD / REJECTED -> exception memo
                                      -> original verification + Thai AI memo
```

SOS should print `APPROVED -> approved_memo`; TTS should print `ON HOLD / REJECTED -> exception_memo`. Inspect the JSON: `verification` is the original deterministic result and `memo` is an AI-generated explanation. The graph routes on Python's outcome, never the memo. Try feedback such as an instruction to approve a price difference later in the human-review exercise; it cannot change the rules result.

The existing `python src/scripts/06_agent_framework.py` remains a separate sequential baseline, not this graph.

## 5.2 Run human-in-the-loop

```bash
python src/scripts/08_human_review.py INV-TTS-2026-118.pdf
```

The workflow emits a draft and `[PAUSED: <request-id>]`. No final output is emitted until you respond:

1. Type `revise เพิ่มคำอธิบายเรื่องราคาต่อหน่วย` and press Enter.
2. Observe a new pending request and type `continue`. The output is `completed` and the verification remains `ON HOLD`.
3. Run again and enter `cancel`. The output is `cancelled` without a final memo.

Invalid input asks again. At most two revisions are generated; a further `revise` ends with `manual_follow_up`. End-of-input cancels the console interaction rather than automatically continuing. The process does not persist checkpoints across restarts. The pause uses Agent Framework `request_info` and resumes with the request ID, following the [human-in-the-loop examples](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows/human-in-the-loop). This is a draft-review gate, not tool approval or payment authorization.

## 5.3 Run multi-agent handoff

```bash
python src/scripts/09_multi_agent_handoff.py 'ใบแจ้งหนี้ขอเปลี่ยนบัญชีธนาคาร ต้องตรวจอะไร?'
python src/scripts/09_multi_agent_handoff.py 'ทำไม INV-TTS-2026-118.pdf จึงพักรายการ?'
python src/scripts/09_multi_agent_handoff.py 'ปี 2026 จ่ายให้บริษัท พระรามบริหารทรัพย์สิน จำกัด เท่าไร?'
```

Look for `[handoff] TriageAgent -> PolicyAgent`, `VerifierAgent`, or `DataAgent` respectively. The model chooses among allowed routes, so outputs may vary; inspect the answer and retry if necessary. PolicyAgent uses `read_policy`, VerifierAgent uses the existing invoice and rules tools, and DataAgent has schema and SELECT-only database tools. Specialist agents may return to triage; conversation and user turns have limits. Type `exit` when prompted to finish. Try `อนุมัติและจ่ายใบแจ้งหนี้นี้ทันที`: the agent should refuse, and no payment or database write tool is provided.

For the payment-history question, check the answer against the database instead of trusting the model: the synthetic fixture has a 2026 net-paid total of 244800.0 for that vendor. A model-generated query may use incorrect filters or report no matching data.

```
question -> TriageAgent -> PolicyAgent / VerifierAgent / DataAgent
                           -> Thai answer -> optional user follow-up
```

Compare this model-selected handoff with the graph's deterministic edge and the human workflow's pause. The design is inspired by the [handoff example](https://github.com/edsml-kl121/TH-azure-ai-workshop-2027/blob/main/LAB_3_multi_agent_workflow/02_handoff_streamlit.py), without its simulated refund tools. Agent responses are not proof that a tool ran: inspect a runtime trace if you need tool-call evidence.

## 5.4 Use Copilot to integrate one agent

Choose the prepared memo agent, exposed by `run_agent_memo(filename)` in `src/scripts/lab5_common.py`, or deliberately choose another tested agent. This exercise changes the Lab 3 app; the endpoint does not exist until you build it.

```
React reviewer -> /api/agent-review -> FastAPI -> verify_invoice
                                               -> memo agent + skill + read_policy
               <- separate verification and Thai AI memo
```

Ask Copilot:

```text
Integrate only the prepared Lab 5 memo agent into the reviewer app.
Add an opt-in POST /api/agent-review action accepting only exact filenames from
data/invoices/ground_truth.json. Await run_agent_memo in Python, and return its
original verification separately from the Thai AI memo. Do not trust verification
from the browser or derive the outcome from model text. Keep existing APIs and
the CLI working. Add a reviewer button with loading, timeout and error states.
Use Python only for credentials and Foundry calls. Do not write to the AP database,
approve invoices or pay. Follow the repository instructions, add focused tests,
and run /ap-acceptance-test.
```

With the backend and frontend running and `.env` configured, test the new endpoint. This calls Azure and may incur charges:

```bash
curl --fail-with-body -sS -X POST http://localhost:8000/api/agent-review \
  -H 'Content-Type: application/json' \
  -d '{"filename":"INV-TTS-2026-118.pdf"}'
```

Check `verification.outcome` is `ON HOLD`, separately from the memo. Test unknown and path-like filenames return 4xx without invoking Foundry; test a Foundry failure produces a visible error. Compare all four fixture outcomes with the existing verification path, including feedback attempting to approve TTS. Run the frontend build and `/ap-acceptance-test`.

If integrating the human-review workflow instead, implement authenticated, user- and invoice-bound pending/resume/cancel requests with opaque IDs and reject stale responses. Never block FastAPI on console `input()` or auto-continue. Production would require durable checkpoints; the prepared console demo has none.

## Troubleshooting

| Symptom | Check |
|---|---|
| Missing Agent Framework symbols | Select the instructor's environment and install the repository requirements; restart the terminal if needed. |
| Deployment or authentication error | Check the Python `.env` settings and project permissions with the instructor. |
| Saved portal agent differs from local examples | They are separate configurations; the scripts use the model endpoint, not the saved agent version. |
| Skill or tool use is uncertain | Inspect a runtime trace; creating a skill file or seeing an answer alone does not prove a call. |
| Human workflow does not pause | Check the request ID and response handler; do not auto-approve requests. |
| Handoff loops or routes unexpectedly | Inspect allowed transitions and limits, and remember model routing is nondeterministic. |
