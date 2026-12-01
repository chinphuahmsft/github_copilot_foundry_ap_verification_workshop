"""Export the actual Lab 5 Agent Framework workflow structures as SVG."""

from __future__ import annotations

import importlib
import subprocess
from pathlib import Path

from agent_framework import WorkflowViz
from agent_framework.openai import OpenAIChatClient

from src.scripts.common import ROOT


def workflow_digraphs() -> dict[str, str]:
    graph = importlib.import_module("src.scripts.07_graph_workflow")
    human = importlib.import_module("src.scripts.08_human_review")
    handoff = importlib.import_module("src.scripts.09_multi_agent_handoff")

    async def unused_writer(_filename, _verification, _feedback):
        raise RuntimeError("The visualization does not run the workflow")

    client = OpenAIChatClient(model="visualization", azure_endpoint="https://example.invalid", api_key="unused")
    workflows = {
        "graph": graph.build_graph(unused_writer),
        "human-review": human.build_review(unused_writer),
        "handoff": handoff.build_handoff(client),
    }
    return {name: WorkflowViz(workflow).to_digraph() for name, workflow in workflows.items()}


def main() -> None:
    directory = ROOT / "images"
    for name, digraph in workflow_digraphs().items():
        result = subprocess.run(
            ["dot", "-Tsvg"], input=digraph, text=True, capture_output=True, check=True
        )
        destination: Path = directory / f"lab5-{name}-workflow.svg"
        destination.write_text(result.stdout, encoding="utf-8")
        print(f"Generated {destination.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
