# Lab 1: Setup

**Goal:** a working environment with every check green. **Time:** 30 minutes.

> **Instructor-provided environment?** Skip the "create" steps in 1.1 and 1.2; only check.

## Lab 1.0: Codespaces and GitHub Copilot

1. Give the instructor your GitHub username so a Copilot license can be assigned, then accept the invitation.
2. Open this repository on GitHub and select **Code > Codespaces > Create codespace on main**. Codespaces includes Python 3.11 and Copilot.

   ![Codespaces tab in the signed-in GitHub Code menu; cropped to omit the old file listing and account controls](../images/setup_code_space.png)

   An existing codespace appears as a named row; use **+** to create another only if needed. Your first-time view may instead show **Create codespace on main**.

3. Confirm the **GitHub Copilot** extension is installed, sign in, and check that Copilot Chat lists several models.

   ![Copilot extension](../images/prereq-copilot-extension-install.png)
   ![Copilot sign-in](../images/prereq-copilot-signin.png)
   ![Copilot models](../images/prereq-copilot-models-enabled.png)

**Local machine instead?** Install [VS Code](https://code.visualstudio.com/download), [Python 3.11+](https://www.python.org/downloads/) and, for Lab 3, [Node.js 22+](https://nodejs.org/en/download). Then `git clone <this-repo-url>`.

4. Open **Chat: Open Customizations** (Command Palette). These are the harness files you will explore:

   ```
   .github/
   ├── copilot-instructions.md                         # repository-wide guidance
   ├── instructions/frontend.instructions.md           # applies to frontend files
   ├── instructions/python-packages.instructions.md   # applies to package files
   ├── agents/code-review.agent.md                    # correctness review specialist
   ├── agents/security-review.agent.md                # security review specialist
   └── skills/ap-acceptance-test/SKILL.md              # workflow, invoked in Lab 3
       skills/teach/SKILL.md                           # bundled teaching skill, invoked separately
   ```

   Instructions are loaded by scope; you do not invoke them with a slash command. Ask Copilot:
   `In this repo, which code is allowed to call Azure AI?` It should answer "Python only".
   Skills and subagents are introduced in Lab 3.

**Checkpoint 1.0:** Copilot Chat answers and lists the instruction files and skill.

## Lab 1.1: Open your Foundry project

1. Sign in at [portal.azure.com](https://portal.azure.com). Set up MFA with Microsoft Authenticator if prompted.

2. Open [ai.azure.com](https://ai.azure.com) and select the workshop Foundry project.

Participants should have the **Foundry User** role on the project. The instructor prepares the project and model deployments; participants should not create resources or deployments during setup. If you cannot see the project, ask the instructor to check access.

Follow your tenant's actual sign-in and MFA prompts. Do not photograph an Authenticator enrollment QR, recovery code, API key or personal account details.

## Lab 1.2: Check the three model deployments

| Purpose | Default name | `.env` variable |
|---|---|---|
| Chat, Layout + GenAI, Text2SQL, File Search | `gpt-4.1-mini` | `FOUNDRY_DEPLOYMENT_CHAT` |
| Content Understanding fields | `gpt-4.1` | `FOUNDRY_DEPLOYMENT_CU_COMPLETION` |
| Content Understanding embeddings | `text-embedding-3-large` | `FOUNDRY_DEPLOYMENT_EMBEDDING` |

Open **Build > Models** and confirm all three show **Succeeded**. Write down the exact names. The instructor should deploy any missing models before the lab.

**Missing one?** Ask the instructor to provision it. The instructor can open **Discover > Models**, select the model and deploy it using the approved workshop configuration. Content Understanding supports only [some models](https://learn.microsoft.com/azure/ai-services/content-understanding/service-limits#supported-generative-models).

![Real Microsoft Foundry model catalog. Availability depends on your project and region.](../images/lab4-foundry-model-catalog.png)

## Lab 1.3: Create `.env`

From the project **Overview** page, use the endpoint and API key provided through the instructor's approved secure channel. Then:

```bash
cp .env.template .env
```

```dotenv
FOUNDRY_ENDPOINT=https://<resource-name>.openai.azure.com/
FOUNDRY_API_KEY=<your-key>
FOUNDRY_PROJECT_ENDPOINT=https://<resource-name>.services.ai.azure.com/api/projects/<project-name>
FOUNDRY_DEPLOYMENT_CHAT=<chat-deployment-name>
FOUNDRY_DEPLOYMENT_CU_COMPLETION=<gpt-4.1-deployment-name>
FOUNDRY_DEPLOYMENT_EMBEDDING=<text-embedding-3-large-deployment-name>
```

Leave the other values as they are. The Content Understanding endpoint is derived from `FOUNDRY_ENDPOINT`.

> **Security:** never paste the key into chat, screenshots or a commit. `.env` is gitignored.

## Lab 1.4: Install and check

```bash
uv pip install --python "$(command -v python3)" -r requirements.txt
python src/scripts/02_content_understanding.py --setup   # once per resource: connects CU to your models
python src/scripts/00_check_setup.py
```

Use an existing Python installation; do not create or activate a virtual environment. If `uv` or a required package is unavailable, ask the instructor rather than switching package managers.

Expected:

```
PASS  .env configuration                  https://<resource>.openai.azure.com/
PASS  Chat model (gpt-4.1-mini)            ready
PASS  CU completion model (gpt-4.1)        ready
PASS  CU embedding model (text-embedding-3-large) 3072 dimensions
PASS  Content Understanding Layout         https://<resource>.cognitiveservices.azure.com/
PASS  CU model defaults                    gpt-4.1->gpt-4.1, text-embedding-3-large->text-embedding-3-large
PASS  AP database                          9 invoices loaded
```

## Lab 1.5: Offline tests and pipeline (no Azure calls)

```bash
python -m unittest discover -s src/scripts -p 'test_*.py'
python src/scripts/05_ap_verification_pipeline.py --offline
```

| Invoice | Outcome | Why |
|---|---|---|
| `INV-SOS-2026-0415` | APPROVED | Everything matches |
| `INV-TTS-2026-118` | ON HOLD | Unit price +8.7% over PO (limit 2%) |
| `INV-BEL-7781` | ON HOLD | Billed 120 pallets, received 100 |
| `INV-CMP-2026-0057` | ON HOLD | Bank account differs from vendor master |

These are outcomes from the workshop's fictional Contoso fixtures and rules. They are not client policy or approved client decisions.

**Checkpoint 1.5:** tests pass and you see these four outcomes. Continue to [Lab 2](02_capabilities_lab.md).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Missing or placeholder value` | Create and fill in `.env`. |
| `401` | Key and endpoint belong to different resources. |
| `404 DeploymentNotFound` | A `FOUNDRY_DEPLOYMENT_*` name does not match **Build > Models** (case-sensitive). |
| Content Understanding `404` | Set `FOUNDRY_CU_ENDPOINT=https://<resource>.cognitiveservices.azure.com/`. |
| `CU model defaults` FAIL | Rerun `02_content_understanding.py --setup`. |
| `429` | Shared quota; wait a minute. |
| Module or file not found | Check the selected existing Python interpreter and run from the repo root; ask the instructor if a dependency is missing. |
