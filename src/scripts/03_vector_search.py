"""Ground AP policy answers with Foundry File Search (vector search)."""

from __future__ import annotations

import argparse
import re
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter

try:
    from .common import POLICY_PDF, client_for, config
except ImportError:
    from common import POLICY_PDF, client_for, config

POLICY_INSTRUCTIONS = (
    "You are Contoso's AP policy assistant. Answer ONLY from the AP Invoice Verification Policy found with file search. "
    "Answer in Thai and quote the section number. If the policy does not cover the question, reply exactly: "
    "'ไม่พบข้อมูลนี้ในนโยบายบัญชีเจ้าหนี้ กรุณาติดต่อ ap-policy@contoso.example'"
)
DEFAULT_QUESTIONS = [
    "การตรวจเอกสารสามทางยอมให้ราคาต่อหน่วยต่างจาก PO ได้เท่าไร?",
    "บัญชีธนาคารในใบแจ้งหนี้ต่างจากทะเบียนผู้ขาย ต้องทำอย่างไร?",
    "ใครต้องอนุมัติใบแจ้งหนี้ยอดรวม 267,500 บาท?",
    "ใบแจ้งหนี้บริการ IT หักภาษี ณ ที่จ่ายอัตราใด และต้องออกเอกสารอะไร?",
    "คอนโทโซมีนโยบายทำงานจากที่บ้านอย่างไร?",
]


def ensure_policy_vector_store(client) -> tuple[str, bool, list[str]]:
    import os

    existing = os.getenv("AP_POLICY_VECTOR_STORE_ID", "").strip()
    if existing:
        return existing, False, []
    reader = PdfReader(POLICY_PDF)
    if not reader.pages:
        raise ValueError(f"Policy PDF has no pages: {POLICY_PDF.name}")
    vector_store = client.vector_stores.create(name="contoso-ap-policy")
    file_ids = []
    try:
        for page_number, page in enumerate(reader.pages, start=1):
            writer = PdfWriter()
            writer.add_page(page)
            page_file = BytesIO()
            page_file.name = f"{POLICY_PDF.stem}__page_{page_number:04}.pdf"
            writer.write(page_file)
            page_file.seek(0)
            uploaded = client.files.create(file=page_file, purpose="assistants")
            file_ids.append(uploaded.id)
        client.vector_stores.file_batches.create_and_poll(
            vector_store_id=vector_store.id,
            file_ids=file_ids,
        )
    except Exception:
        client.vector_stores.delete(vector_store.id)
        for file_id in file_ids:
            client.files.delete(file_id)
        raise
    return vector_store.id, True, file_ids


def cited_sources(response) -> list[str]:
    sources = []
    page_name = re.compile(rf"^{re.escape(POLICY_PDF.stem)}__page_(\d{{4}})\.pdf$")
    for item in response.output:
        if item.type != "message":
            continue
        for content in item.content:
            for citation in getattr(content, "annotations", []):
                if citation.type != "file_citation":
                    continue
                filename = citation.filename or citation.file_id
                page = page_name.fullmatch(filename)
                source = (
                    f"{POLICY_PDF.name}, หน้า {int(page.group(1))}"
                    if page else f"{filename}, ไม่ระบุหน้า"
                )
                if source not in sources:
                    sources.append(source)
    return sources


def ask_policy(client, vector_store_id: str, question: str, model: str) -> str:
    response = client.responses.create(
        model=model,
        instructions=POLICY_INSTRUCTIONS,
        input=question,
        tools=[{"type": "file_search", "vector_store_ids": [vector_store_id], "max_num_results": 4}],
        include=["file_search_call.results"],
    )
    sources = cited_sources(response)
    references = "\n".join(f"- {source}" for source in sources) if sources else "- ไม่พบแหล่งอ้างอิงในคำตอบ"
    return f"{response.output_text}\n\nแหล่งอ้างอิง:\n{references}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("questions", nargs="*")
    parser.add_argument("--keep", action="store_true", help="Keep a newly created vector store.")
    args = parser.parse_args()
    cfg = config()
    client = client_for(cfg)
    vector_store_id, created, file_ids = ensure_policy_vector_store(client)
    print(f"Vector store: {vector_store_id}")
    try:
        for question in args.questions or DEFAULT_QUESTIONS:
            answer = ask_policy(client, vector_store_id, question, cfg["chat_deployment"])
            print(f"\n[user] {question}\n[assistant] {answer}")
    finally:
        if created and not args.keep:
            client.vector_stores.delete(vector_store_id)
            for file_id in file_ids:
                client.files.delete(file_id)
            print("\nDeleted the temporary vector store.")
        elif created:
            print(f"\nKeep it by setting AP_POLICY_VECTOR_STORE_ID={vector_store_id} in .env.")


if __name__ == "__main__":
    main()
