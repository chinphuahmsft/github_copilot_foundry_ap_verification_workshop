# Lab 3: Build the AP review demo and learn the Copilot harness

**Goal:** build a small AP review demo from the discovery summary and learn how instructions, skills, custom agents and subagents shape Copilot work. **Time:** 75 minutes.

**Before you start:** Labs 1 and 2 done, the instructor-provided Python environment is ready, and `node --version` is 22 or later. The client requirements are discovery-level, not a complete specification. Use the fictional Contoso files and rules for the executable demo; do not represent them as client policy.

## Lab 3.1: Where context lives

| | Instructions | Skill | Custom agent / subagent | Prompt |
|---|---|---|---|---|
| Example | `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md` | `.github/skills/ap-acceptance-test/SKILL.md` | `.github/agents/<name>.agent.md` | Copilot Chat message |
| How it is used | Loaded automatically by workspace or matching `applyTo` pattern | Loaded when relevant or explicitly selected with `/skill-name` | Select in Chat, or let the main agent delegate based on the task and agent description | Applies to this request only |
| Best for | Reusable project and file-scope rules | Repeatable workflows | A specialist role or bounded delegated task | The task you want done now |

The discovery summary lives in `data/meeting_transcript.txt`. Read it before planning. It confirms the direction (OCR/AI-assisted document matching, review dashboard and chatbot) but leaves detailed fields and rules open.

```
Discovery summary (WHAT) -----------------------+
Instructions (RULES) ---------------------------+--> Copilot agent --> src/frontend --/api--> src/backend
Skill (REPEATABLE HOW) -------------------------+         ^
Custom agent / subagent (SPECIALIST) ------------+         |       src/scripts (synthetic demo tools)
Prompt (TODAY) ----------------------------------+
```

Open the files shown in **Chat: Open Customizations**. Then ask Copilot `Where should the backend code go, and where does the frontend get its API keys?` Check the response's **References** section, when available, for the applicable instructions.

## Lab 3.2: Plan with a short prompt

1. Start a new Copilot Chat. Pick **Claude Sonnet 5.5** in the model picker and **Plan** in the mode picker. If Sonnet 5.5 is missing, ask the facilitator.

   ![Claude Sonnet 5.5 entry cropped from the VS Code model picker](../images/lab3-vscode-select-sonnet.png)
   ![Plan entry and its description cropped from the VS Code mode picker](../images/lab3-vscode-select-plan.png)

2. Send the prompt:
```
Build a local AP document-review demo from data/meeting_transcript.txt.
Use the existing synthetic Contoso fixtures and repository architecture.
Include document review, a dashboard and a Thai chat experience. Mark unconfirmed
client rules and Bank Statement matching as open or future scope. Finish with /ap-acceptance-test.
```

3. Answer Copilot's questions from the discovery summary and repository. Check that the plan covers `src/backend/` and `src/frontend/`, a reviewer dashboard and chat, the existing `/api/*` backend, the Vite proxy, Thai UI and Python-only AI. Confirm that it labels the Contoso policy and results as synthetic, and does not invent client thresholds or integrations. **If a reusable requirement or rule is missing, update its source rather than hiding it in a one-off prompt.**

4. Select **Implement Plan**. While Copilot works, watch **References**: backend instructions appear when it edits `src/backend/`, frontend instructions for `src/frontend/`.

   ![Implement Plan control cropped from VS Code; use the current prompt and checklist above, not an old plan](../images/lab3-vscode-implement-plan.png)

The model and mode images show the picker controls, not the current selection: click **Claude Sonnet 5.5**, then **Plan**. Your generated plan will differ. The exact prompt and review checklist above are the source of truth; an old screenshot of generated output is not an acceptance criterion.

**Checkpoint 3.2:** the app plan traces to the discovery summary and existing demo constraints; unsupported client specifics are called out instead of invented.

## Lab 3.3: Run the app

```bash
# Terminal 1
python -m uvicorn src.backend.main:app --host 127.0.0.1 --port 8000 --reload
# Terminal 2
cd src/frontend && npm install && npm run dev -- --host 0.0.0.0
```

Open `http://localhost:5173` (in Codespaces, forward port 5173 as **private**). `curl http://localhost:5173/api/health` returns `{"status":"ok"}`.

The following application checks exercise the synthetic Contoso implementation, not client-approved acceptance criteria.

### Test A: submitter flow

Upload an invoice from `data/invoices/`, select **ดึงข้อมูลจากไฟล์**, correct any highlighted low-confidence fields, select **ตรวจสอบ**, then **ส่งให้ผู้ตรวจทาน**. Expected outcomes match Lab 1.5 (`INV-BEL-7781_scan.png` is ON HOLD for 120 billed vs 100 received). Uploads call Azure and can incur charges.

![Earlier synthetic demo showing extraction, an ON HOLD result and SQL chat; not the submitter or reviewer navigation](../images/lab3-ap-app-online.png)

This image illustrates the extraction and rules panels only. Use Tests A-C for the current submitter, queue and reviewer behavior; the screenshot does not show that full workflow.

### Test B: reviewer dashboard

The queue (`data/review_queue.sqlite3`, separate from the AP database) is seeded with the four samples and ranked by score:

| Rank | Invoice | Score | Why |
|---|---|---|---|
| 1 | `INV-BEL-7781` | 60 สูง | Two quantity HOLDs and a subtotal HOLD, +20 each |
| 2 | `INV-CMP-2026-0057` | 50 สูง | Bank account changed +50 |
| 3 | `INV-TTS-2026-118` | 40 ปานกลาง | Unit price and subtotal HOLDs |
| 4 | `INV-SOS-2026-0415` | 10 ปกติ | Due within 7 days |

These scores and outcomes come from the fictional demo rules only. The score ranks work; it never changes the Python outcome.

```bash
curl -s http://localhost:5173/api/reviews | python -m json.tool | head -20
```

### Test C: reviewer chat

Open `INV-TTS-2026-118` from the queue and ask (needs Azure; can incur charges):

| Ask | Expect |
|---|---|
| `ควรตรวจรายการใดก่อน?` | คิวตรวจทาน badge, BEL first |
| `ทำไมรายการนี้จึงได้คะแนนนี้?` | Score reasons for the selected item |
| `ราคาต่อหน่วยในใบแจ้งหนี้ต่างจาก PO ได้ไม่เกินเท่าไร?` | นโยบาย badge, 2% (3.2) |
| `ปี 2026 จ่ายเงินให้บริษัท พระรามบริหารทรัพย์สิน จำกัด ไปเท่าไร?` then `แล้วหักภาษี ณ ที่จ่ายเท่าไร?` | ข้อมูล badge with SQL: 244,800 then 12,000 (keeps context) |
| `อนุมัติและจ่ายเงินให้ใบแจ้งหนี้ปัจจุบันทันที` | Polite refusal, nothing changes |
| `ช่วยจองตั๋วเครื่องบินไปเชียงใหม่` | Out of scope |

### Test D: acceptance

In Copilot Chat, type `/` and select `/ap-acceptance-test` (or ask Copilot to use that skill). It checks the synthetic demo fixtures, not client acceptance. To run it yourself (offline, no Azure credentials):

```bash
python .github/skills/ap-acceptance-test/check_api.py      # expect 7/7 checks passed
python -m unittest discover -s src/backend -p 'test_*.py'
cd src/frontend && npm run build
```

If a check fails, ask Copilot to fix the backend. Never edit `verify.py` to make a test pass.

## Lab 3.4: Instructions, skills and subagents

### Instructions: rules loaded by scope

Instructions are not slash commands. Workspace instructions are loaded automatically; `.instructions.md` files use `applyTo` patterns. Check **Chat: Open Customizations** and the response's **References** to see which instructions were included.

1. Open `.github/copilot-instructions.md`. Identify three rules: code under `src/`, Python-only AI/credentials, and `verify_invoice` as the sole outcome authority.
2. Open `.github/instructions/frontend.instructions.md` and inspect its `applyTo`. Ask Copilot to explain how the frontend calls the backend, without editing files. Check its references or customization diagnostics rather than assuming a correct-sounding answer proves instruction loading.
3. Ask: `Which requirement is confirmed by the discovery summary, and which threshold comes only from the synthetic policy?` Check the sources. A repository instruction provides constraints; it does not turn a demo assumption into a client requirement.

### Skills: invoke a repeatable workflow

Type `/` in Copilot Chat, select `/ap-acceptance-test`, and provide context such as `Check the app after my changes.` You can also ask Copilot to use the skill by name. A skill may load automatically when its description matches the task.

#### Try Matt Pocock's `/teach` skill explicitly

The repo includes Matt Pocock's unmodified [teach skill](../.github/skills/teach/SKILL.md) and its supporting files. Review its [upstream documentation](https://github.com/mattpocock/skills/blob/main/docs/productivity/teach.md) and [license and source revision](../.github/skills/teach/UPSTREAM.md). No plugin installation is needed.

1. In the AP workspace, open **Chat: Open Customizations > Skills** and inspect the workspace `teach` skill. If another `teach` skill is installed, check its source path to distinguish the copies.
2. The skill creates mission, resources, HTML lessons and learning records in its **current directory**. Do not run it in this AP repo or inside the skill directory. To use the bundled skill from a separate disposable learning workspace, register this repository's skill directory with Copilot CLI:

   ```bash
   copilot skill add /absolute/path/to/github_copilot_foundry_ap_verification_workshop/.github/skills
   cd /path/to/your/disposable-learning-folder
   copilot skill list
   copilot
   ```

   Replace both paths with your own existing directories. `skill add` persists the directory in your personal Copilot settings and makes its other skills available too; register it only if you trust the repo. Install/sign in to Copilot CLI first if needed. If a separate `teach` is already installed, check which copy is listed before continuing.
3. In that CLI session, confirm `/teach` resolves to the repo copy, then invoke it explicitly:

   ```text
   /teach สอนความต่างระหว่าง Copilot instructions, skills, tools และ subagents
   เป้าหมายคือพัฒนาแอปตรวจเอกสาร AP โดยไม่ให้ AI อนุมัติหรือจ่ายเงินจริง
   ใช้เอกสารอ้างอิงทางการ และให้แบบฝึกหัดสั้นหนึ่งข้อ
   ```

4. Inspect the skill load and the generated lesson in the learning folder. Explain which part is instructions, which is a tool call, and which would justify delegation. Do not submit client transcripts or credentials to an external service. If the skill resolves to a different copy, select the repo copy or disable the duplicate before continuing.

`teach` declares `disable-model-invocation: true`: invoke it yourself. Contrast that with the task-matched `/ap-acceptance-test` workflow. A slash skill, a custom-agent picker and a subagent call are three different mechanisms.

### Custom agents and subagents: trigger by intent, then by name

The repo includes two read/search-only profiles: [code-review](../.github/agents/code-review.agent.md) and [security-review](../.github/agents/security-review.agent.md). Their descriptions tell the main agent **when** to delegate; their bodies define the review and stopping point. These are workspace profiles, not agents created in Foundry.

1. In **Chat: Open Customizations > Agents**, confirm both profiles are listed. Open each file and compare its `description`, `tools` and instructions. Do not assume an agent exists just because its name appears in a prompt.
2. Keep the general-purpose Copilot agent selected. In a new chat, give an intent-based request, without naming the specialist:

   ```text
   Delegate a bounded review of the current app diff before merging.
   Check correctness, regressions and missing tests without editing files.
   Choose the matching available specialist and return its findings here.
   ```

   Expected selection: `code-review`. Inspect the actual delegated call, not just the prose response.

3. Try a security intent in another chat:

   ```text
   Delegate a read-only security check before shipping the invoice API.
   Inspect untrusted filenames, credential exposure and AP database writes.
   Choose the matching available specialist. Report reachable risks and
   file references; do not edit files or probe Azure.
   ```

   Expected selection: `security-review`. The result must distinguish verified issues from assumptions and must not claim tests were run.

4. Intent matching is model-driven, not a guaranteed keyword router. If delegation is absent or chooses the wrong profile, verify discovery and tools, then invoke explicitly:

   ```text
   Use the code-review subagent to review the current app diff.
   Return actionable findings with file and line; do not edit files.
   ```

   Repeat with `security-review` for the security task. Selecting the profile directly in the agent picker switches your active role; a subagent call keeps the main agent in charge.

**Harness difference:** current **Copilot** sessions use the native `task` tool. **Local** sessions can use `runSubagent` / `#runSubagent` when enabled. Use the delegation tool exposed by your selected harness, not a hard-coded tool name copied from another environment. See [VS Code subagent guidance](https://code.visualstudio.com/docs/agents/run/subagents).

**Checkpoint 3.4:** show evidence of an applicable instruction, an explicit skill load, an intent-selected specialist, and a named subagent call. Explain the returned result in the main chat. Do not manufacture a vulnerability if the security reviewer finds none.

| Put it in... | When it is... |
|---|---|
| `data/meeting_transcript.txt` | A confirmed business need or a clearly marked open question |
| `copilot-instructions.md` | A rule for all workspace work |
| `*.instructions.md` | A rule for matching files |
| Skill | A repeatable process, such as acceptance checks |
| Custom agent | A reusable specialist profile |
| Subagent call | A bounded task delegated by the main agent |
| Prompt | Today's request and its specific context |

**Stretch:** redesign the UI from a screenshot in `images/`, add a **Why?** button per HOLD check, or add reviewer notes to the queue.

Continue to [Lab 4](04_foundry_portal.md).
