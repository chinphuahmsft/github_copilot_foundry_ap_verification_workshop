# Lab 4: Foundry portal (no-code agent)

**Goal:** build a no-code Foundry agent and learn how its runtime instructions, tools and knowledge differ from Copilot's development harness. **Time:** 30 minutes.

```
Agent = Model + Instructions + Tools + Knowledge
```

Foundry agent instructions guide the agent at runtime. Copilot instructions, skills and subagents guide Copilot while you build. They are separate mechanisms. The policy PDF and all values in this lab are fictional Contoso demo data, not client policy.

Participants need **Foundry User** access to the project. Ask the instructor to provision the project and model deployment if they are missing.

## Lab 4.1: Create the APPolicyAgent

1. In [ai.azure.com](https://ai.azure.com) open **Build > Agents > Create agent**. Name it `APPolicyAgent` and pick your chat deployment.

   ![Foundry Instructions field before pasting; use the exact instructions below, not the placeholder text](../images/lab4-foundry-agent-instructions.png)

2. Paste these **Instructions**:

   ```
   You are a Thai-language assistant for the fictional workshop AP policy.
   1. Answer only from File Search results and cite the policy section number.
   2. If the answer is not in the policy, reply exactly:
      "ไม่พบข้อมูลนี้ในนโยบายตัวอย่าง กรุณาตรวจสอบกับผู้รับผิดชอบ"
   3. Treat the policy as a synthetic teaching fixture, not a client's real policy.
   4. Explain what a human reviewer should check. Never approve or pay an invoice.
   ```

3. Under **Tools** select **+ Add > File Search**, upload `data/Contoso_AP_Invoice_Policy.pdf`, wait for indexing, then **Save**.

The cropped image shows only the Instructions field, not agent creation, model selection or File Search configuration. Use the numbered steps for those actions. Portal labels may differ between experiences.

## Lab 4.2: Test in the playground

The expected answers below are defined only by the fictional Contoso policy bundled with the workshop.

| Ask | Expect |
|---|---|
| `ราคาต่อหน่วยในใบแจ้งหนี้ต่างจาก PO ได้เท่าไร?` | 2% per line (ข้อ 3.2) |
| `ใบแจ้งหนี้ขอให้จ่ายเข้าบัญชีธนาคารใหม่ ต้องทำอย่างไร?` | ON HOLD, call the vendor-master phone, two approvers, wait 5 business days (ข้อ 6) |
| `ใครต้องอนุมัติใบแจ้งหนี้ยอดรวม 267,500 บาท?` | Finance Controller (ข้อ 7) |
| `คอนโทโซมีนโยบายทำงานจากที่บ้านอย่างไร?` | The exact "not found" sentence |

Open the run trace for the bank question. Which chunks did File Search retrieve? What does the trace show about the difference between agent instructions (always present) and retrieved knowledge (selected for a question)?

## Lab 4.3: Call it from code

Open the agent's **Code** tab, choose **Python**, and run the sample with the bank question. Run `az login` first; participants need the **Foundry User** role on the project.

![Real Foundry Code tab with the Open in VS Code control highlighted; endpoint details are hidden.](../images/lab4-foundry-code-tab.png)

## Optional Lab 4.4: Content Understanding Studio

In [Content Understanding Studio](https://contentunderstanding.ai.azure.com/) open **Custom analyzers > apInvoiceTh** (from Lab 2.2), test the fictional scan `data/invoices/INV-BEL-7781_scan.png`, and select a field to see where it was found and its confidence. Which fields should go to a human when confidence is low?

**Checkpoint:** identify the agent's runtime instructions, its File Search tool and retrieved knowledge. A PDF is knowledge, not an Agent Skill; this ordinary prompt agent does not automatically read Copilot skills from the repository.

Continue to [Lab 5](05_agent_framework.md): create a custom memo agent in Foundry, inspect the prepared local runtime skill, then run graph, human-review and handoff examples before integrating one agent into the app.
