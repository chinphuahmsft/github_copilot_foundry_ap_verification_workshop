"""Publish a participant-specific prompt agent to an existing Foundry project."""

from __future__ import annotations

import os
import re

from src.scripts.common import required


def agent_name(suffix: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", suffix) or len(suffix) > 40:
        raise ValueError("AP_AGENT_SUFFIX must be 1-40 letters, numbers or hyphen-separated segments.")
    return f"APPolicyAgent-{suffix}"


def main() -> None:
    from azure.ai.projects import AIProjectClient
    from azure.ai.projects.models import PromptAgentDefinition
    from azure.core.exceptions import ResourceNotFoundError
    from azure.identity import DefaultAzureCredential

    name = agent_name(required("AP_AGENT_SUFFIX"))
    endpoint = required("FOUNDRY_PROJECT_ENDPOINT")
    model = os.getenv("FOUNDRY_DEPLOYMENT_CHAT", "").strip()
    if not model:
        raise ValueError("Set FOUNDRY_DEPLOYMENT_CHAT to an existing model deployment.")

    with DefaultAzureCredential() as credential, AIProjectClient(endpoint=endpoint, credential=credential) as project:
        try:
            project.agents.get(agent_name=name)
        except ResourceNotFoundError:
            pass
        else:
            raise RuntimeError(f"Agent {name} already exists. Choose a different AP_AGENT_SUFFIX.")

        agent = project.agents.create_version(
            agent_name=name,
            definition=PromptAgentDefinition(
                model=model,
                instructions=(
                    "คุณเป็นผู้ช่วยอธิบายนโยบายบัญชีเจ้าหนี้สำหรับการฝึกอบรม Contoso "
                    "ใช้เฉพาะข้อมูลที่ให้มา ระบุเมื่อไม่มีหลักฐาน และตอบเป็นภาษาไทย "
                    "ห้ามอนุมัติ จ่ายเงิน เปลี่ยนบัญชี หรือเขียนฐานข้อมูล"
                ),
            ),
            description="Participant-specific fictional AP policy training agent",
        )
        print(f"Created Foundry agent {agent.name}, version {agent.version}.")


if __name__ == "__main__":
    main()
