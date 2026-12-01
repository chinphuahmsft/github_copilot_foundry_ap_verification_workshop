# Lab 1: Setup

**Time: 30 minutes.** This includes Codespaces, environment setup and offline verification. GitHub, Copilot and Foundry accounts must already be provisioned.

## Open the workspace

On GitHub, choose **Code > Codespaces > Create codespace on main**.

![GitHub repository with the Code menu open to Codespaces](../images/setup_code_space.png)

In Codespaces, confirm GitHub Copilot is signed in. For a local machine, install VS Code, Python 3.11+ and Node.js 22+, then clone this repository.

## Connect to Foundry

1. Sign in at [portal.azure.com](https://portal.azure.com) with the account provided by the instructor. Complete your organization's MFA prompts if asked.

   ![Example Microsoft Authenticator setup prompt](../images/lab1-azure-sign-in.png)
   ![Example Azure portal home page after sign-in](../images/lab1-azure-portal.png)

2. Open [ai.azure.com](https://ai.azure.com) and select the instructor-provided Foundry project. Confirm the chat deployment is ready under **Build > Models**. Ask the instructor if you cannot access it.

   If you have Azure portal access to the workshop resource group, you can also find the Foundry resource under **Resource groups**. This example has identifying details removed:

   ![Example Azure resource group containing Foundry resources](../images/lab1-azure-resource-group.png)

Never share passwords, API keys, MFA enrollment QR codes or recovery codes in chat or screenshots.

For the Foundry SDK labs, sign in with the Azure CLI using the same account:

```bash
az login
```

Copy `.env.template` to `.env` and fill in the endpoint, key and deployment values provided by the instructor:

```bash
cp .env.template .env
```

Install dependencies and check configuration:

```bash
uv pip install --python "$(command -v python3)" -r requirements.txt
python src/scripts/00_check_setup.py
```

Do not run Content Understanding `--setup` or `--recreate` on the shared resource.

## Verify offline

```bash
uv pip install --python "$(command -v python3)" -r requirements.txt
python -m unittest discover -s src/scripts -p 'test_*.py'
python src/scripts/05_ap_verification_pipeline.py --offline
```

Expected outcomes: SOS **APPROVED**; TTS, BEL and CMP **ON HOLD**. These are synthetic workshop fixtures, not client rules.

**Checkpoint:** environment check and tests pass. Continue to [Lab 2](02_capabilities_lab.md).
