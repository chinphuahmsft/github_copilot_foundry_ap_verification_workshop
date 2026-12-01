"""Lab 5: pause an Agent Framework workflow for human memo review."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Awaitable, Callable, Never

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent_framework import Executor, WorkflowBuilder, WorkflowContext, handler, response_handler

from src.scripts.lab5_common import draft_memo, make_memo_agent, verify_sample


@dataclass
class ReviewRequest:
    filename: str
    verification: dict[str, Any]
    memo: str
    revisions: int = 0


MemoWriter = Callable[[str, dict[str, Any], str], Awaitable[str]]


class HumanReview(Executor):
    def __init__(self, write_memo: MemoWriter) -> None:
        super().__init__(id="human_review")
        self.write_memo = write_memo

    @handler
    async def start(self, filename: str, ctx: WorkflowContext[Never, dict]) -> None:
        verification = verify_sample(filename)
        memo = await self.write_memo(filename, verification, "")
        request = ReviewRequest(filename, verification, memo)
        await ctx.request_info(request_data=request, response_type=str)

    @response_handler
    async def respond(self, request: ReviewRequest, response: str, ctx: WorkflowContext[Never, dict]) -> None:
        action, _, note = response.strip().partition(" ")
        if action == "continue":
            await ctx.yield_output({"status": "completed", "verification": request.verification, "memo": request.memo})
        elif action == "cancel":
            await ctx.yield_output({"status": "cancelled", "verification": request.verification})
        elif action == "revise" and note.strip() and request.revisions < 2:
            memo = await self.write_memo(request.filename, request.verification, note.strip())
            await ctx.request_info(
                request_data=ReviewRequest(request.filename, request.verification, memo, request.revisions + 1),
                response_type=str,
            )
        elif action == "revise" and request.revisions >= 2:
            await ctx.yield_output({"status": "manual_follow_up", "verification": request.verification})
        else:
            print("คำตอบไม่ถูกต้อง: ใช้ continue, cancel หรือ revise ตามด้วยข้อความ")
            await ctx.request_info(request_data=request, response_type=str)


def build_review(write_memo: MemoWriter):
    return WorkflowBuilder(start_executor=HumanReview(write_memo)).build()


async def main(filename: str) -> None:
    agent = make_memo_agent()

    async def writer(name: str, verification: dict[str, Any], feedback: str) -> str:
        return await draft_memo(agent, name, verification, feedback)

    workflow = build_review(writer)
    events = await workflow.run(filename)
    while requests := events.get_request_info_events():
        if len(requests) != 1 or not isinstance(requests[0].data, ReviewRequest):
            raise RuntimeError("Unexpected human review request")
        request = requests[0]
        print(f"\n[PAUSED: {request.request_id}] {request.data.verification['outcome']}\n{request.data.memo}")
        try:
            response = input("continue / revise <ข้อความ> / cancel: ").strip()
        except EOFError:
            print("\nยกเลิก: ไม่มีคำตอบจากผู้ตรวจทาน")
            return
        events = await workflow.run(responses={request.request_id: response})
    outputs = events.get_outputs()
    if len(outputs) != 1:
        raise RuntimeError(f"Expected one review output, received {len(outputs)}")
    print(json.dumps(outputs[0], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("filename", nargs="?", default="INV-TTS-2026-118.pdf")
    asyncio.run(main(parser.parse_args().filename))
