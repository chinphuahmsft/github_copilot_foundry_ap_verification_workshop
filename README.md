# GitHub Copilot + Microsoft Foundry Workshop: AP Document Review

Explore an AP document-review use case with GitHub Copilot and Microsoft Foundry. The discovery summary in [`data/meeting_transcript.txt`](data/meeting_transcript.txt) describes manual review, OCR/AI-assisted comparison of PO, Invoice and Tax Invoice, a dashboard and a chatbot. Matching payments to Bank Statements was raised as a possible follow-on. Exact fields, rules, volumes and integrations still need client confirmation.

**Important:** this workshop's Contoso documents, database, policy and outcomes are fictional teaching fixtures. They do not represent the client's actual controls or decisions. Content Understanding, policy search, Text2SQL and the rules demo use **Python**; Lab 3 builds a **React/Vite frontend** and **Python/FastAPI backend**.

## Labs

| Lab | Topic | Time |
|---|---|---|
| [1. Setup](workshop_guideline/01_setup_lab.md) | Python environment, Node.js frontend tooling, Foundry models, keys and smoke checks | 30 min |
| [2. Capabilities](workshop_guideline/02_capabilities_lab.md) | Content Understanding (Layout + GenAI vs field extraction), Vector Search, Text2SQL and the pipeline | 45 min |
| [3. Build the app with Copilot](workshop_guideline/03_agentdev.md) | Build the demo; instructions, explicit `/teach`, intent-triggered review subagents | 75 min |
| [4. Foundry portal](workshop_guideline/04_foundry_portal.md) | No-code policy agent with File Search | 30 min |
| [5. Foundry agents + Agent Framework](workshop_guideline/05_agent_framework.md) | Runtime instructions/skills/tools; graph -> human-in-the-loop -> handoff -> selected-agent app integration | 120 min |

Quick reference: [Foundry_tutorial.md](Foundry_tutorial.md).

## Architecture

```
Client direction:
PO + Invoice + Tax Invoice --> OCR / AI flags differences --> dashboard + chat --> human review
Payment + Bank Statement    --> possible later reconciliation

Workshop demo:
synthetic Contoso files --> Python tools and rules --> prepared workflow examples
React app <--- /api/* --- FastAPI (Python) <---------- optional learner integration

Lab 5 learning sequence:
Foundry portal agent + File Search
Prepared examples: graph -> human review -> multi-agent handoff
Copilot exercise: local memo agent + skill/tools -> Python API -> reviewer UI
```

## Copilot harness: rules, workflows and delegation

| File | Kind | Loaded |
|---|---|---|
| `.github/copilot-instructions.md` | Repository instructions | Automatically for the workspace |
| `.github/instructions/*.instructions.md` | File-scoped instructions | Automatically when the `applyTo` pattern matches |
| `.github/skills/ap-acceptance-test/SKILL.md` | Repeatable workflow | Automatically when relevant or explicitly with `/ap-acceptance-test` |
| `.github/skills/teach/SKILL.md` | Matt Pocock's teaching workflow | Explicit `/teach`, using a separate learning directory |
| `.github/agents/*.agent.md` | Custom agent profile | Select from the Chat agent picker; can also be delegated to as a subagent |

Instructions are loaded by scope, not invoked with a slash command. Type `/` in Copilot Chat to find a skill. Lab 3 includes the bundled Matt Pocock `/teach` in a separate learning workspace, plus intent-based and named delegation to the bundled `code-review` and `security-review` agents. Copilot sessions use `task`; Local sessions can expose `runSubagent`. Verify the actual delegated call rather than assuming intent guarantees routing.

Runtime skills in Lab 5 are explicitly registered with the agent; they are not automatically inherited from Copilot. The graph, human-review gate and handoff are prepared runnable examples; learners use Copilot for the final app-integration exercise. The sequential baseline remains separate.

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
python src/scripts/02_content_understanding.py --setup   # once per Foundry resource
python src/scripts/00_check_setup.py
python -m unittest discover -s src/scripts -p 'test_*.py'
python src/scripts/05_ap_verification_pipeline.py --offline
```

All names, tax IDs, bank accounts, policy rules and outcomes in the Contoso demo data are fictitious. They are workshop assumptions, not client requirements, financial advice or legal advice. To regenerate the sample documents (overwrites files in `data/`): `python src/scripts/generate_sample_data.py`.
