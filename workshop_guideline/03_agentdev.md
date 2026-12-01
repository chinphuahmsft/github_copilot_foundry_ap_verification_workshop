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

## Explore Copilot customizations

In Copilot Chat, open **Open Customizations** or run **Chat: Open Customizations** from the Command Palette. Inspect **Agents**, **Instructions**, **Skills**, **Tools** and **MCP Servers**.

Instructions apply by scope. Type `/` to find skills; try `/teach` only in a disposable copy. Select a workspace agent from the **Agent** dropdown or ask the general agent to delegate. Check chat activity to confirm which tools ran; the customization list only shows what is available.

**Checkpoint:** app starts, the selected sample's rules result is shown, and the offline checks pass.

Continue to [Lab 4](04_foundry_portal.md).
