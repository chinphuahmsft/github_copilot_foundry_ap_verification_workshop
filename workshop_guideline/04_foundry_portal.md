# Lab 4: Foundry portal agent

**Goal:** create and test a policy assistant. **Time: 20 minutes.**

This lab uses fictional Contoso policy data. It requires the **Foundry User** role and a ready chat deployment.

## Create the agent

Using the Azure CLI session from Lab 1, set a unique `AP_AGENT_SUFFIX` in `.env`, then run:

```bash
python -m src.scripts.10_publish_policy_agent
```

In [Foundry](https://ai.azure.com), open **Build > Agents**, select `APPolicyAgent-<suffix>`, and attach File Search to `data/Contoso_AP_Invoice_Policy.pdf`.

![Foundry Instructions field](../images/lab4-foundry-agent-instructions.png)

Use these instructions:

```text
ตอบภาษาไทยโดยใช้ผล File Search เท่านั้น และอ้างอิงเลขข้อของนโยบาย
หากไม่พบคำตอบ ให้ตอบว่า "ไม่พบข้อมูลนี้ในนโยบายตัวอย่าง กรุณาตรวจสอบกับผู้รับผิดชอบ"
นโยบายนี้เป็นข้อมูลจำลองสำหรับการอบรม ห้ามอนุมัติหรือจ่ายเงิน
```

Save and test the agent.

## Test it

Ask:

| Question | Expected |
|---|---|
| `ราคาต่อหน่วยต่างจาก PO ได้เท่าไร?` | 2% ต่อรายการ (ข้อ 3.2) |
| `ขอเปลี่ยนบัญชีธนาคารต้องทำอย่างไร?` | Hold, verify by phone, two approvers, wait 5 business days (ข้อ 6) |
| `ยอด 267,500 บาทใครอนุมัติ?` | Finance Controller (ข้อ 7) |
| `นโยบายทำงานจากที่บ้านคืออะไร?` | Not found |

Inspect the bank-question trace. Which policy chunks were retrieved?

## Optional: call the agent from Python

Open **Code > Python** and run the sample using your Lab 1 Azure CLI session:

![Foundry Code tab](../images/lab4-foundry-code-tab.png)

**Takeaway:** instructions guide the agent; File Search provides relevant policy evidence. This Foundry agent does not automatically use Copilot skills.

Continue to [Lab 5](05_agent_framework.md).
