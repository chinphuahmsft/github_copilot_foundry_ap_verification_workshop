"""Publish a participant-specific prompt agent to an existing Foundry project."""

from __future__ import annotations

import importlib
import re

from src.scripts.common import required


def agent_name(suffix: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", suffix) or len(suffix) > 40:
        raise ValueError("AP_AGENT_SUFFIX must be 1-40 letters, numbers or hyphen-separated segments.")
    return f"APPolicyAgent-{suffix}"


def main() -> None:
    from azure.ai.projects import AIProjectClient
    from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition
    from azure.identity import DefaultAzureCredential

    name = agent_name(required("AP_AGENT_SUFFIX"))
    endpoint = required("FOUNDRY_PROJECT_ENDPOINT")
    policy = importlib.import_module("src.scripts.03_vector_search")

    with DefaultAzureCredential() as credential, AIProjectClient(endpoint=endpoint, credential=credential) as project:
        with project.get_openai_client() as client:
            vector_store_id, created, file_ids = policy.ensure_policy_vector_store(client)
            try:
                store = client.vector_stores.retrieve(vector_store_id)
                if (
                    store.status != "completed"
                    or store.file_counts.total == 0
                    or store.file_counts.completed != store.file_counts.total
                ):
                    raise RuntimeError(f"Policy vector store {vector_store_id} is not fully indexed.")
                agent = project.agents.create_version(
                    agent_name=name,
                    definition=PromptAgentDefinition(
                        model="gpt-6-luna",
                        tools=[FileSearchTool(vector_store_ids=[vector_store_id], max_num_results=4)],
                        instructions=(
                            "คุณเป็นผู้ช่วยอธิบายนโยบายบัญชีเจ้าหนี้สำหรับการฝึกอบรม Contoso "
                            "ตอบภาษาไทยโดยใช้ผล File Search เท่านั้น และอ้างอิงเลขข้อของนโยบาย "
                            "หากไม่พบคำตอบ ให้ตอบว่า "
                            "'ไม่พบข้อมูลนี้ในนโยบายตัวอย่าง กรุณาตรวจสอบกับผู้รับผิดชอบ' "
                            "นโยบายนี้เป็นข้อมูลจำลองสำหรับการอบรม ไม่ใช่ข้อกำหนดของลูกค้า "
                            "ห้ามอนุมัติ จ่ายเงิน เปลี่ยนบัญชี หรือเขียนฐานข้อมูล"
                        ),
                    ),
                    description="Participant-specific fictional AP policy training agent",
                )
            except Exception:
                if created:
                    client.vector_stores.delete(vector_store_id)
                    for file_id in file_ids:
                        client.files.delete(file_id)
                raise
        print(f"Policy vector store: {vector_store_id} (retained for the agent).")
        print(f"Published Foundry agent {agent.name}, version {agent.version}.")


if __name__ == "__main__":
    main()
