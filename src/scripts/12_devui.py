"""Lab 5: open the three prepared workflows in Agent Framework DevUI (local, fictional data).

    python src/scripts/12_devui.py              # graph, human review and handoff in one UI
    python src/scripts/12_devui.py graph        # only one of: graph, human, handoff
    python src/scripts/12_devui.py --list       # show what would be served; no server, no Azure

DevUI is a developer sample app, not production. It listens on 127.0.0.1 only. This script prints
the bearer token at startup (a new one each run, or the DEVUI_AUTH_TOKEN value if you set it). The memo and specialist agents need the Foundry
values in .env; the rules outcome still comes only from verify_invoice.
"""

from __future__ import annotations

import argparse
import importlib
import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.scripts.lab5_common import (
    MAX_REVISIONS, REPLY_HELP, draft_memo, make_client, make_intake_agent, make_invoice_resolver, make_memo_agent,
    step_summary,
)

HOST = "127.0.0.1"
DEFAULT_PORT = 8080
CHOICES = ("graph", "human", "handoff")
DESCRIPTIONS = {
    "graph": "ap_graph: the rules outcome picks the memo branch. Input: a request sentence (an AI intake agent picks the sample invoice).",
    "human": "ap_human_review: pauses for continue / revise <text> / cancel. Input: a request sentence.",
    "handoff": "ap_handoff: Triage hands off to Policy, Verifier or Data specialists. Input: a question; the cards show who routed to whom, and the run ends after the specialist answers (no pause).",
}
SAMPLE_INPUT = "ช่วยตรวจใบแจ้งหนี้ของบริษัท ไทยเทคโซลูชันส์ ก่อนจ่ายเงินหน่อย"  # ON HOLD -> exception_memo
APPROVED_INPUT = "ช่วยตรวจใบแจ้งหนี้ของบริษัท สยามเครื่องใช้สำนักงาน ว่าพร้อมจ่ายไหม"  # APPROVED -> approved_memo
SAMPLE_QUESTION = "ตามนโยบาย ถ้าผู้ขายขอเปลี่ยนบัญชีธนาคาร ต้องทำอะไรบ้าง?"  # PolicyAgent
SAMPLE_QUESTIONS = (
    ("PolicyAgent", SAMPLE_QUESTION),
    ("VerifierAgent", "ผลตรวจใบแจ้งหนี้ INV-TTS-2026-118.pdf เป็นอย่างไร ทำไมจึงถูกพักไว้?"),
    ("DataAgent", "เปรียบเทียบยอดจ่ายสุทธิกับรายการเดินบัญชีของ INV-BEL-7702"),
)


def _start_help() -> str:
    return (
        "พิมพ์คำขอเป็นประโยคภาษาไทย AI จะเลือกใบแจ้งหนี้ตัวอย่าง (ข้อมูลสมมติ) "
        "จากเลขที่ใบแจ้งหนี้ ชื่อผู้ขาย หรือเลข PO ในประโยค แล้วกฎ Python เป็นผู้ตัดสินผลตรวจ "
        f"ตัวอย่าง 1 (ไป exception_memo, ON HOLD): {SAMPLE_INPUT} "
        f"ตัวอย่าง 2 (ไป approved_memo, APPROVED): {APPROVED_INPUT}"
    )


QUESTION_HELP = (
    "พิมพ์คำถามภาษาไทย Triage จะเลือกส่งต่อให้ผู้เชี่ยวชาญ (โมเดลเป็นผู้เลือก อาจต่างกันในแต่ละครั้ง) ตัวอย่าง: "
    + " | ".join(f"{agent}: {question}" for agent, question in SAMPLE_QUESTIONS)
)
REPLY_FIELD = {
    "title": "คำตอบของผู้ตรวจทาน",
    "description": REPLY_HELP + " (ตัวอย่าง: revise เพิ่มคำอธิบายเรื่องราคา)",
    "default": "continue",
}


SPECIALISTS = {
    "PolicyAgent": "นโยบายและการเปลี่ยนบัญชีธนาคาร",
    "VerifierAgent": "ผลตรวจใบแจ้งหนี้ตามกฎ",
    "DataAgent": "ประวัติการจ่ายเงินและรายการเดินบัญชี",
}


def install_prefill() -> bool:
    """Make DevUI's input forms clear: field help with an example, and only the fields that matter.

    DevUI has no setting for these, but its forms are built from a JSON schema that it creates in
    generate_input_schema; the extra keys are added only for the start form (called from the server)
    and for the reviewer's reply (called from the executor). The start form deliberately has no
    default: DevUI runs a form whose fields all have defaults at once when "Run Workflow" is clicked,
    so the person would never see or edit the input. The reply is prefilled with "continue" to show
    the format. Returns False, and the forms stay as DevUI makes them, if the installed DevUI is
    organised differently.
    """
    try:
        from agent_framework_devui import _utils
    except ImportError:
        return False
    original = getattr(_utils, "generate_input_schema", None)
    if original is None or getattr(original, "_lab5_prefill", False):
        return original is not None

    def with_help(input_type):
        schema = original(input_type)
        caller = sys._getframe(1).f_globals.get("__name__", "")
        if caller.endswith("_executor") and schema.get("type") == "string":
            return {**schema, **REPLY_FIELD}
        if not caller.endswith("_server"):
            return schema
        if schema.get("type") == "string" and "description" not in schema:
            is_file = input_type is str
            return {
                **schema,
                "title": "คำขอตรวจใบแจ้งหนี้" if is_file else "คำถาม",
                "description": _start_help() if is_file else QUESTION_HELP,
            }
        properties = schema.get("properties")
        if schema.get("type") == "object" and isinstance(properties, dict) and {"role", "contents"} <= set(properties):
            return {
                **schema,
                "properties": {
                    "role": {**properties["role"], "default": "user", "description": "ใช้ user"},
                    "contents": {**properties["contents"], "title": "คำถาม", "description": QUESTION_HELP},
                },
                "required": ["role", "contents"],
            }
        return schema

    with_help._lab5_prefill = True
    _utils.generate_input_schema = with_help
    return True


def _agent_text(items) -> tuple[str, str]:
    """Return (author, text) from the agent responses or streamed updates in a list; text may be empty."""
    responses = [item for item in items if type(item).__name__ == "AgentResponse"]
    if responses:
        message = next((m for m in responses[-1].messages if m.author_name), None)
        return (message.author_name if message else ""), responses[-1].text.strip()
    updates = [item for item in items if type(item).__name__ == "AgentResponseUpdate"]
    author = next((update.author_name for update in updates if update.author_name), "")
    texts = [update.text for update in updates if update.text]
    if len(texts) > 1 and texts[-1].strip() == "".join(texts[:-1]).strip():
        texts.pop()  # the stream ends with one update that repeats the whole text
    return author or "", "".join(texts).strip()


def install_readable() -> bool:
    """Show the intermediate step data and the reviewer's request as short Thai fields, not nested JSON.

    Only the workshop's own dataclasses are replaced (matched by name); everything else uses DevUI's own
    serializer. For the handoff workflow it also shows who routed to whom on the cards and hides the
    cards of agents that only received the conversation without answering. Returns False if the
    installed DevUI is organised differently.
    """
    try:
        from agent_framework_devui._mapper import MessageMapper
    except ImportError:
        return False
    if getattr(MessageMapper._serialize_value, "_lab5_readable", False):
        return True
    value_original = MessageMapper._serialize_value
    request_original = MessageMapper._serialize_request_data
    convert_original = getattr(MessageMapper._convert_workflow_event, "_lab5_original", MessageMapper._convert_workflow_event)
    update_original = getattr(MessageMapper._convert_agent_update, "_lab5_original", MessageMapper._convert_agent_update)
    routes: dict[str, str] = {}  # source agent -> target agent, from the latest handoff

    def route_text(source: str, target: str) -> str:
        return f"{source} → {target} ({SPECIALISTS.get(target, 'ผู้ชำนาญการ')})"

    def summary(value):
        kind = type(value).__name__
        if kind == "VerifiedInvoice" and type(value).__module__.endswith("07_graph_workflow"):
            return step_summary(value.filename, value.verification)
        if kind == "ReviewRequest" and type(value).__module__.endswith("08_human_review"):
            return {
                **step_summary(value.filename, value.verification),
                "บันทึกจาก AI (ฉบับร่าง)": value.memo,
                "แก้ไขแล้ว": f"{value.revisions} จาก {MAX_REVISIONS} ครั้ง",
                "ตอบได้ด้วย": REPLY_HELP,
            }
        if isinstance(value, list) and any(type(item).__name__ in ("AgentResponse", "AgentResponseUpdate") for item in value):
            author, text = _agent_text(value)
            target = routes.pop(author, None)
            if target:
                return {"เลือกส่งต่อ": route_text(author, target), "หมายเหตุ": "การเลือกผู้เชี่ยวชาญมาจากโมเดล อาจต่างกันในแต่ละครั้ง"}
            return {"ตอบโดย": author or "เอเจนต์", "คำตอบ": text}
        return None

    def serialize_value(self, value):
        return summary(value) or value_original(self, value)

    def serialize_request(self, request_data):
        return summary(request_data) or request_original(self, request_data)

    async def convert(self, event, context):
        """Name the handoff route readably and hide cards of agents only given the conversation (should_respond=False)."""
        if getattr(event, "type", None) == "handoff_sent" and type(event.data).__name__ == "HandoffSentEvent":
            routes[event.data.source] = event.data.target
            text = f"ส่งต่อคำถาม: {route_text(event.data.source, event.data.target)}"
            events = list(await convert_original(self, event, context))
            for item in events:
                if isinstance(getattr(item, "data", None), dict):
                    item.data["data"] = text
            # The Triage card has no streamed text of its own, so give it the route as its output.
            from agent_framework import AgentResponseUpdate, Content

            context["current_executor_id"] = event.data.source
            context["current_workflow_event_type"] = "output"
            try:
                update = AgentResponseUpdate(contents=[Content.from_text(text)], role="assistant", author_name=event.data.source)
                events += list(await update_original(self, update, context))
            finally:
                context.pop("current_workflow_event_type", None)
            return events
        quiet = context.setdefault("lab5_quiet", {})
        executor_id = getattr(event, "executor_id", None)
        data = getattr(event, "data", None)
        kind = getattr(event, "type", None)
        if kind == "executor_invoked" and type(data).__name__ == "AgentExecutorRequest" and not data.should_respond:
            quiet[executor_id] = quiet.get(executor_id, 0) + 1
            return []
        if kind == "executor_completed" and quiet.get(executor_id):
            quiet[executor_id] -= 1
            return []
        return await convert_original(self, event, context)

    async def update(self, update_value, context):
        """Skip the last streamed update when it only repeats the text already streamed to the same card."""
        key = context.get(f"exec_item_{context.get('current_executor_id')}")
        seen = context.setdefault("lab5_text", {})
        text = getattr(update_value, "text", "") or ""
        if key and text:
            if seen.get(key) and text.strip() == seen[key].strip():
                return []
            seen[key] = seen.get(key, "") + text
        return await update_original(self, update_value, context)

    serialize_value._lab5_readable = True
    convert._lab5_original = convert_original
    update._lab5_original = update_original
    MessageMapper._convert_agent_update = update
    MessageMapper._serialize_value = serialize_value
    MessageMapper._serialize_request_data = serialize_request
    MessageMapper._convert_workflow_event = convert
    return True


def build_entities(names: tuple[str, ...] = CHOICES) -> list:
    """Build the selected workflows. Needs the Foundry values in .env (memo agent, specialists)."""
    entities = []
    if "graph" in names or "human" in names:
        client = make_client()
        agent = make_memo_agent(client)
        resolve = make_invoice_resolver(make_intake_agent(client))

        async def writer(filename, verification, feedback):
            return await draft_memo(agent, filename, verification, feedback)

    if "graph" in names:
        entities.append(importlib.import_module("src.scripts.07_graph_workflow").build_graph(writer, readable=True, resolve=resolve))
    if "human" in names:
        entities.append(importlib.import_module("src.scripts.08_human_review").build_review(writer, readable=True, resolve=resolve))
    if "handoff" in names:
        entities.append(importlib.import_module("src.scripts.09_multi_agent_handoff").build_handoff(single_answer=True))
    return entities


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("which", nargs="*", choices=(*CHOICES, "all"), default=["all"])
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--list", action="store_true", help="list the entities and stop")
    parser.add_argument("--open", action="store_true", help="open the browser")
    args = parser.parse_args(argv)
    names = CHOICES if "all" in args.which else tuple(dict.fromkeys(args.which))

    print("DevUI entities:")
    for name in names:
        print(f"  - {DESCRIPTIONS[name]}")
    print(f"Run forms explain the input, e.g. {SAMPLE_INPUT!r} or {APPROVED_INPUT!r} (graph, human) or a sample question (handoff); results are shown as Thai text.")
    if args.list:
        return 0

    try:
        from agent_framework.devui import serve
    except ImportError:
        print(
            "agent-framework-devui is not installed. Install it with uv into this environment:\n"
            "  uv pip install --python \"$(which python)\" -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    try:
        entities = build_entities(names)
    except ValueError as error:
        print(f"{error}", file=sys.stderr)
        return 1
    if not (install_prefill() and install_readable()):
        print("Note: this DevUI version is not supported for prefilled inputs and readable steps; DevUI shows its defaults.")
    token = os.getenv("DEVUI_AUTH_TOKEN", "").strip() or secrets.token_urlsafe(32)
    print(f"\nDevUI: http://{HOST}:{args.port}")
    print(f"DevUI token (paste into the UI if it asks; do not share): {token}\n")
    serve(entities=entities, host=HOST, port=args.port, auto_open=args.open, auth_token=token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
