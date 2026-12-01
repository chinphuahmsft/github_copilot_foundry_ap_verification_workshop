# Lab 3: Build the review app

**Time: 45 minutes.** Build a Thai AP demo with Copilot using the repository fixtures and rules. Client-specific rules remain unconfirmed.

## Plan and implement

In Copilot Chat, choose **Plan** and use this prompt:

```text
Build a local Thai AP review app from data/meeting_transcript.txt.
Use the existing synthetic Contoso fixtures and repository rules.
Create the React/Vite frontend in src/frontend/ and FastAPI backend in
src/backend/. Include invoice review, a reviewer queue and chat.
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

With the app running, open a terminal from the repository root and create a disposable teaching workspace. Copy the generated app source without dependencies, build output or `.env` files:

```bash
TEACH_DIR="$(mktemp -d)"
git clone . "$TEACH_DIR"
rsync -a --exclude='node_modules/' --exclude='dist/' --exclude='__pycache__/' --exclude='.env*' src/backend src/frontend "$TEACH_DIR/src/"
cd "$TEACH_DIR"
copilot
```

In that CLI session, explicitly invoke `/teach` to learn the app architecture:

```text
/teach Explain the architecture of the app we built, including its frontend, backend, and verify_invoice.
```

Then open another Copilot CLI session in the original repository and run:

```text
/fleet In parallel, use @user-experience-standin to review the running app and use the workspace security-review skill in .github/skills/security-review/SKILL.md to review the app for vulnerabilities. Return separate findings; do not edit application code.
```

While `/fleet` runs, invoke `/teach` again in the disposable workspace:

```text
/teach Explain how /fleet delegates work to subagents and how to inspect their activity.
```

Use `/tasks` in the original session to inspect the reviews. Check that the UX agent and security-review **skill** were actually used. `/teach` requires explicit invocation and writes learning files in the disposable workspace; it cannot be nested inside `/fleet`. `/fleet` is a Copilot CLI command, not a VS Code Chat slash command.

**Checkpoint:** app starts, the selected sample's rules result is shown, and the offline checks pass.

Continue to [Lab 4](04_foundry_portal.md).
