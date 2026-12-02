"""Lab 5: deterministic graph routing with a Foundry-backed memo agent."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Never

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent_framework import WorkflowBuilder, WorkflowContext, executor

from src.scripts.lab5_common import (
    InvoiceResolver, add_flow_args, draft_memo, make_memo_agent, offline_memo_writer, print_flow, readable_output, verify_sample,
)


@dataclass
class VerifiedInvoice:
    filename: str
    verification: dict[str, Any]


MemoWriter = Callable[[str, dict[str, Any], str], Awaitable[str]]


def build_graph(write_memo: MemoWriter, readable: bool = False, resolve: InvoiceResolver | None = None):
    """readable=True yields plain Thai text instead of a dict (for DevUI); the data is the same.

    With resolve, the start input may be a sentence: the resolver (an AI intake agent) picks the sample
    file; the rules outcome still comes only from verify_sample."""
    show = readable_output if readable else (lambda output: output)

    @executor(id="verify")
    async def verify(request: str, ctx: WorkflowContext[VerifiedInvoice]) -> None:
        filename = await resolve(request) if resolve else request
        result = verify_sample(filename)
        print(f"[verify] {filename}: {result['outcome']}")
        await ctx.send_message(VerifiedInvoice(filename, result))

    @executor(id="approved_memo")
    async def approved(item: VerifiedInvoice, ctx: WorkflowContext[Never, dict]) -> None:
        print("[graph] APPROVED -> approved_memo")
        memo = await write_memo(item.filename, item.verification, "")
        await ctx.yield_output(show({"verification": item.verification, "memo": memo}))

    @executor(id="exception_memo")
    async def exception(item: VerifiedInvoice, ctx: WorkflowContext[Never, dict]) -> None:
        print("[graph] ON HOLD / REJECTED -> exception_memo")
        memo = await write_memo(item.filename, item.verification, "")
        await ctx.yield_output(show({"verification": item.verification, "memo": memo}))

    return (
        WorkflowBuilder(name="ap_graph", description="Rules outcome routes to a memo step", start_executor=verify)
        .add_edge(verify, approved, condition=lambda item: item.verification["outcome"] == "APPROVED")
        .add_edge(verify, exception, condition=lambda item: item.verification["outcome"] in {"ON HOLD", "REJECTED"})
        .build()
    )


async def main(filename: str, flow: str = "ascii", flow_only: bool = False) -> None:
    if flow_only:
        print_flow(build_graph(offline_memo_writer), flow)
        return
    agent = make_memo_agent()

    async def writer(name: str, verification: dict[str, Any], feedback: str) -> str:
        return await draft_memo(agent, name, verification, feedback)

    workflow = build_graph(writer)
    print_flow(workflow, flow)
    events = await workflow.run(filename)
    outputs = events.get_outputs()
    if len(outputs) != 1:
        raise RuntimeError(f"Expected one graph output, received {len(outputs)}")
    print(json.dumps(outputs[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("filename", nargs="?", default="INV-TTS-2026-118.pdf")
    add_flow_args(parser)
    args = parser.parse_args()
    asyncio.run(main(args.filename, args.flow, args.flow_only))
