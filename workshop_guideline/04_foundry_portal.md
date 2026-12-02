# Lab 4: Foundry portal agent

**Goal:** create and test a policy assistant. **Time: 20 minutes.**

This lab uses fictional Contoso policy data. It requires the **Foundry User** role and a ready chat deployment.

## Create an agent in the portal

1. In [Foundry](https://ai.azure.com), open your project and go to **Build > Agents**.
2. Create a prompt agent named `APPolicyPortal-<your-unique-suffix>` and select the ready chat model deployment.
3. Add File Search, upload `data/Contoso_AP_Invoice_Policy.pdf` to a vector store and attach it to the agent. Wait for the file to finish processing.
4. Enter the instructions below and save the agent.

![Foundry Instructions field](../images/lab4-foundry-agent-instructions.png)

Use these instructions:

```text
ตอบภาษาไทยโดยใช้ผล File Search เท่านั้น และอ้างอิงเลขข้อของนโยบาย
หากไม่พบคำตอบ ให้ตอบว่า "ไม่พบข้อมูลนี้ในนโยบายตัวอย่าง กรุณาตรวจสอบกับผู้รับผิดชอบ"
นโยบายนี้เป็นข้อมูลจำลองสำหรับการอบรม ห้ามอนุมัติหรือจ่ายเงิน
```

## Test the portal agent

Ask:

| Question | Expected |
|---|---|
| `ราคาต่อหน่วยต่างจาก PO ได้เท่าไร?` | 2% ต่อรายการ (ข้อ 3.2) |
| `ขอเปลี่ยนบัญชีธนาคารต้องทำอย่างไร?` | Hold, verify by phone, two approvers, wait 5 business days (ข้อ 6) |
| `ยอด 267,500 บาทใครอนุมัติ?` | Finance Controller (ข้อ 7) |
| `นโยบายทำงานจากที่บ้านคืออะไร?` | Not found |

Inspect the bank-question trace. Which policy chunks were retrieved?

## Optional: call the agent from Python

Select your portal agent, open **Code > Python** and follow the sample's authentication instructions:

![Foundry Code tab](../images/lab4-foundry-code-tab.png)

## Create or update an agent with Python

The script publishes a **separate** prompt agent, `APPolicyAgent-<suffix>`. If that name already exists,
it creates a new version of the same agent with the current model, instructions and File Search configuration.
It does not update the portal agent.
It always selects the deployment named `gpt-6-luna`, ignoring `FOUNDRY_DEPLOYMENT_CHAT`.
Your Foundry project must already have a deployment with that exact name serving `gpt-6-luna`; the script does not deploy models or fall back to another model.

The script attaches File Search using the policy-indexing helper from [script 03](../src/scripts/03_vector_search.py).
By default, it uploads [the fictional Contoso policy PDF](../data/Contoso_AP_Invoice_Policy.pdf) to a new vector store and waits for indexing.
To reuse a policy store, set `AP_POLICY_VECTOR_STORE_ID` in `.env` to a store accessible in the same project.
The script refuses to publish if the store is empty or not fully indexed.
The store and uploaded files are retained after successful publication so the agent can search them.
If publication fails, the script deletes only the store and files it created, never a reused store.

If `az` is not installed in your Debian/Ubuntu Codespace, install it with Microsoft's script. This requires internet access and `sudo`, and adds the Azure CLI package to the environment:

```bash
curl -fsSL 'https://azurecliprod.blob.core.windows.net/$root/deb_install.sh' | sudo bash
```

For other operating systems, see the [Azure CLI installation guide](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli). Check the installation with `az version`.

Set a unique `AP_AGENT_SUFFIX` in `.env`. The publishing script uses Azure identity, not the API key. Unless your instructor has configured another supported Azure credential, sign in with the Azure CLI:

```bash
az login
```

If the browser cannot open from Codespaces, use `az login --use-device-code` and follow the displayed instructions.

Then run:

```bash
python -m src.scripts.10_publish_policy_agent
```

Find the agent's latest version in **Build > Agents** and compare its model and instructions with your portal agent.
Rerun with the same suffix to publish an updated version, or choose another suffix to create a separate agent.
Check that File Search is attached and try the policy questions above. Keep the printed vector store ID if you want to reuse it;
when the agent is no longer needed, remove the agent and any newly created policy store/files through Foundry.

**Takeaway:** instructions guide the agent; File Search provides relevant policy evidence. This Foundry agent does not automatically use Copilot skills.

Continue to [Lab 5](05_agent_framework.md).
