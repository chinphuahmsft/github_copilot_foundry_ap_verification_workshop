# GitHub Copilot + Microsoft Foundry Workshop: AP Document Review

Explore an AP document-review use case with GitHub Copilot and Microsoft Foundry. The discovery summary in [`data/meeting_transcript.txt`](data/meeting_transcript.txt) describes manual review, OCR/AI-assisted comparison of PO, Invoice and Tax Invoice, a dashboard and a chatbot. Matching payments to Bank Statements was raised as a possible follow-on. Exact fields, rules, volumes and integrations still need client confirmation.

**Important:** this workshop's Contoso documents, database, policy and outcomes are fictional teaching fixtures. They do not represent the client's actual controls or decisions. Content Understanding, policy search, Text2SQL and the rules demo use **Python**; Lab 3 builds a **React/Vite frontend** and **Python/FastAPI backend**.

## Bangchak agenda

**10:00 AM-3:00 PM**, with lunch from **12:00-1:00 PM**. The three-hour lab block includes 30 minutes of breaks.

| Time | Activity | Owner |
|---|---|---|
| 10:00-10:15 | Introduction and overview | Kandanai |
| 10:15-10:30 | Fabric planning | Pongsatit (Ohm) Isarankura Na Ayuthaya |
| 10:30-11:00 | GitHub/Copilot sign-in, Foundry login and [Lab 1](workshop_guideline/01_setup_lab.md) | |
| 11:00-11:25 | [Lab 2](workshop_guideline/02_capabilities_lab.md) | Kandanai; TAs: Chin, Ice |
| 11:25-11:45 | [Lab 3](workshop_guideline/03_agentdev.md), part 1 | Kandanai; TAs: Chin, Ice |
| 11:45-12:00 | Break within the lab block | |
| 12:00-1:00 | Lunch | |
| 1:00-1:25 | [Lab 3](workshop_guideline/03_agentdev.md), part 2 | Kandanai; TAs: Chin, Ice |
| 1:25-1:45 | [Lab 4](workshop_guideline/04_foundry_portal.md) | Kandanai; TAs: Chin, Ice |
| 1:45-2:15 | [Lab 5](workshop_guideline/05_agent_framework.md) | Kandanai; TAs: Chin, Ice |
| 2:15-2:30 | Break within the lab block | |
| 2:30-3:00 | Beyond the labs: buffer and client Q&A | |

Lab 3 continues after lunch. The labs take 2.5 hours of exercises plus two 15-minute breaks, for 3 hours total. GitHub/Copilot access and the Foundry project should be provisioned before the session.

Quick reference: [Foundry_tutorial.md](Foundry_tutorial.md).

## Architecture

```
Client direction:
PO + Invoice + Tax Invoice --> OCR / AI flags differences --> dashboard + chat --> human review
Payment + Bank Statement    --> possible later reconciliation

Workshop demo:
synthetic Contoso files --> Python tools and rules --> prepared workflow examples
React app <--- /api/* --- FastAPI (Python) <---------- optional learner integration

Lab sequence:
Lab 4: Foundry portal agent + File Search
Lab 5: visualized graph -> human review -> multi-agent handoff
```

## Copilot harness: rules, workflows and delegation

| File | Kind | Loaded |
|---|---|---|
| `.github/copilot-instructions.md` | Repository instructions | Automatically for the workspace |
| `.github/instructions/*.instructions.md` | File-scoped instructions | Automatically when the `applyTo` pattern matches |
| `.github/skills/teach/SKILL.md` | Matt Pocock's teaching workflow | Explicit `/teach`, using a disposable copy of this workspace |
| `.github/agents/*.agent.md` | Custom agent profile | Select from the Chat agent picker; can also be delegated to as a subagent |

Instructions are loaded by scope, not invoked with a slash command. Type `/` in Copilot Chat to find a skill. Lab 3 includes the bundled Matt Pocock `/teach` in a separate learning workspace, plus intent-based and named delegation to the bundled `code-review` and `security-review` agents. Copilot sessions use `task`; Local sessions can expose `runSubagent`. Verify the actual delegated call rather than assuming intent guarantees routing.

Workspace skills are discovered from this repository without `copilot skill add`. For a custom agent, select it in the Chat **Agent** dropdown, or ask the main agent to use it as a subagent. In Copilot CLI, `/agent` opens the agent selector; VS Code and CLI commands can differ.

### Inspect Copilot customizations

1. Open this repository in VS Code and open Copilot Chat.
2. Click **Open Customizations** at the top right of the chat panel, or open the Command Palette (`Cmd+Shift+P` on macOS, `Ctrl+Shift+P` on Windows/Linux) and run **Chat: Open Customizations**.
3. Select **Agents** to browse or search the available agents. The **Workspace** section includes `code-review`, `security-review` and `user-experience-standin`; **User** includes personal and extension-provided agents.
4. Explore **Instructions**, **Skills**, **Hooks**, **Tools**, **MCP Servers** and **Plugins** in the same panel to inspect other available customizations. Categories and contents can vary by session and installed extensions.

The panel shows available configurations, not proof that a particular instruction, skill or agent was used in a response. Check the chat's tool calls and activity for that session.

The graph, human-review gate and handoff are prepared runnable examples. Runtime skills are explicitly registered with the local memo agent; they are not automatically inherited from Copilot.

## Repository layout

```
├── .github/                       # Copilot instructions, skills, read-only review agents
├── .env.template                  # copy to .env (Lab 1)
├── requirements.txt               # Python dependencies for all labs
├── data/                          # Thai policy, invoices, AP database, meeting notes, fonts
├── src/                           # all code lives here
│   ├── scripts/                   # predefined lab scripts (Labs 1, 2, 5) and shared Python
│   ├── backend/                   # Python/FastAPI, created by Copilot in Lab 3
│   └── frontend/                  # React/Vite, created by Copilot in Lab 3
├── images/
└── workshop_guideline/
```

## Quick start

Use an existing Python environment. Skip package installation in an instructor-prepared environment.

```bash
uv pip install --python "$(command -v python3)" -r requirements.txt
cp .env.template .env              # fill in Foundry values
python src/scripts/00_check_setup.py
python -m unittest discover -s src/scripts -p 'test_*.py'
python src/scripts/05_ap_verification_pipeline.py --offline
```

All names, tax IDs, bank accounts, policy rules and outcomes in the Contoso demo data are fictitious. They are workshop assumptions, not client requirements, financial advice or legal advice. To regenerate the sample documents (overwrites files in `data/`): `python src/scripts/generate_sample_data.py`.
