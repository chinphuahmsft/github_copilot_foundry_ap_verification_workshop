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

from src.scripts.lab5_common import make_memo_agent, draft_memo

HOST = "127.0.0.1"
DEFAULT_PORT = 8080
CHOICES = ("graph", "human", "handoff")
DESCRIPTIONS = {
    "graph": "ap_graph: the rules outcome picks the memo branch. Input: an invoice file name.",
    "human": "ap_human_review: pauses for continue / revise <text> / cancel. Input: an invoice file name.",
    "handoff": "ap_handoff: Triage hands off to Policy, Verifier or Data specialists. Input: a question.",
}
SAMPLE_INPUT = "INV-TTS-2026-118.pdf"
SAMPLE_QUESTION = "ใบแจ้งหนี้ขอเปลี่ยนบัญชีธนาคาร ต้องตรวจอะไร?"


def install_prefill() -> bool:
    """Prefill the DevUI run form: a file name for the graph and review workflows, a question for handoff.

    DevUI has no setting for example inputs, but its form uses a "default" in the input schema. The default is
    added only when DevUI builds the start-input schema of a workflow (not the reviewer's reply field).
    Returns False, and prefill stays off, if the installed DevUI is organised differently.
    """
    try:
        from agent_framework_devui import _utils
    except ImportError:
        return False
    original = getattr(_utils, "generate_input_schema", None)
    if original is None or getattr(original, "_lab5_prefill", False):
        return original is not None

    def with_default(input_type):
        schema = original(input_type)
        caller = sys._getframe(1).f_globals.get("__name__", "")
        if not caller.endswith("_server"):
            return schema
        if schema.get("type") == "string" and "default" not in schema:
            return {**schema, "default": SAMPLE_INPUT if input_type is str else SAMPLE_QUESTION}
        properties = schema.get("properties")
        if schema.get("type") == "object" and isinstance(properties, dict) and {"role", "contents"} <= set(properties):
            defaults = {"role": "user", "contents": SAMPLE_QUESTION}
            properties = {
                key: {**value, "default": defaults[key]} if key in defaults else value
                for key, value in properties.items()
            }
            return {**schema, "properties": properties}
        return schema

    with_default._lab5_prefill = True
    _utils.generate_input_schema = with_default
    return True


def build_entities(names: tuple[str, ...] = CHOICES) -> list:
    """Build the selected workflows. Needs the Foundry values in .env (memo agent, specialists)."""
    entities = []
    if "graph" in names or "human" in names:
        agent = make_memo_agent()

        async def writer(filename, verification, feedback):
            return await draft_memo(agent, filename, verification, feedback)

    if "graph" in names:
        entities.append(importlib.import_module("src.scripts.07_graph_workflow").build_graph(writer))
    if "human" in names:
        entities.append(importlib.import_module("src.scripts.08_human_review").build_review(writer))
    if "handoff" in names:
        entities.append(importlib.import_module("src.scripts.09_multi_agent_handoff").build_handoff())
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
    print(f"Run forms are prefilled with {SAMPLE_INPUT} (graph, human) or a sample question (handoff).")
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
    if not install_prefill():
        print("Note: this DevUI version is not supported for prefilled inputs; type the input yourself.")
    token = os.getenv("DEVUI_AUTH_TOKEN", "").strip() or secrets.token_urlsafe(32)
    print(f"\nDevUI: http://{HOST}:{args.port}")
    print(f"DevUI token (paste into the UI if it asks; do not share): {token}\n")
    serve(entities=entities, host=HOST, port=args.port, auto_open=args.open, auth_token=token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
