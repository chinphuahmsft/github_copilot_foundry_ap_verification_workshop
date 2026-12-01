"""Offline regression tests for the prepared Lab 5 workflows."""

import importlib
import unittest
from unittest.mock import patch

from agent_framework.openai import OpenAIChatClient

from src.scripts.lab5_common import verify_sample

graph = importlib.import_module("src.scripts.07_graph_workflow")
human = importlib.import_module("src.scripts.08_human_review")
handoff = importlib.import_module("src.scripts.09_multi_agent_handoff")
publish = importlib.import_module("src.scripts.10_publish_policy_agent")
visualize = importlib.import_module("src.scripts.11_visualize_workflows")

SOS = "INV-SOS-2026-0415.pdf"
TTS = "INV-TTS-2026-118.pdf"


async def fake_memo(filename, verification, feedback):
    return f"{filename}: {verification['outcome']} {feedback}"


class FixtureTests(unittest.TestCase):
    def test_participant_agent_name_validation(self):
        self.assertEqual(publish.agent_name("learner-12"), "APPolicyAgent-learner-12")
        for suffix in ("", "user/name", "-user", "user--2", "x" * 41):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                publish.agent_name(suffix)

    def test_visualizations_use_the_workflow_executors(self):
        diagrams = visualize.workflow_digraphs()
        self.assertIn("verify", diagrams["graph"])
        self.assertIn("human_review", diagrams["human-review"])
        self.assertIn("TriageAgent", diagrams["handoff"])

    def test_exact_names_only(self):
        self.assertEqual(verify_sample(TTS)["outcome"], "ON HOLD")
        for name in ("unknown.pdf", "../" + TTS, "/tmp/" + TTS, "x\\" + TTS):
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify_sample(name)

    def test_handoff_construction(self):
        client = OpenAIChatClient(
            model="test", azure_endpoint="https://example.openai.azure.com", api_key="test"
        )
        self.assertIsNotNone(handoff.build_handoff(client))


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_graph_routes_and_preserves_rules_result(self):
        for name, outcome, branch in (
            (SOS, "APPROVED", "[graph] APPROVED -> approved_memo"),
            (TTS, "ON HOLD", "[graph] ON HOLD / REJECTED -> exception_memo"),
        ):
            with self.subTest(name=name):
                expected = verify_sample(name)
                with patch("builtins.print") as output:
                    result = await graph.build_graph(fake_memo).run(name)
                output.assert_any_call(branch)
                outputs = result.get_outputs()
                self.assertEqual(len(outputs), 1)
                self.assertEqual(outputs[0]["verification"], expected)
                self.assertEqual(outputs[0]["verification"]["outcome"], outcome)

    async def test_graph_routes_rejected_to_exception(self):
        result = {"outcome": "REJECTED", "checks": []}
        with patch.object(graph, "verify_sample", return_value=result), patch("builtins.print") as output:
            events = await graph.build_graph(fake_memo).run(TTS)
        output.assert_any_call("[graph] ON HOLD / REJECTED -> exception_memo")
        self.assertEqual(events.get_outputs()[0]["verification"], result)

    async def test_human_pause_invalid_revision_and_continue(self):
        workflow = human.build_review(fake_memo)
        events = await workflow.run(TTS)
        self.assertEqual(events.get_outputs(), [])
        request = events.get_request_info_events()[0]
        original = request.data.verification
        events = await workflow.run(responses={request.request_id: "invalid"})
        request = events.get_request_info_events()[0]
        events = await workflow.run(responses={request.request_id: "revise เพิ่มคำอธิบาย"})
        request = events.get_request_info_events()[0]
        self.assertIn("เพิ่มคำอธิบาย", request.data.memo)
        events = await workflow.run(responses={request.request_id: "continue"})
        output = events.get_outputs()[0]
        self.assertEqual(output["status"], "completed")
        self.assertEqual(output["verification"], original)
        self.assertEqual(original["outcome"], "ON HOLD")

    async def test_cancel_and_revision_limit(self):
        workflow = human.build_review(fake_memo)
        events = await workflow.run(TTS)
        request = events.get_request_info_events()[0]
        events = await workflow.run(responses={request.request_id: "cancel"})
        output = events.get_outputs()[0]
        self.assertEqual(output["status"], "cancelled")
        self.assertNotIn("memo", output)

        workflow = human.build_review(fake_memo)
        events = await workflow.run(TTS)
        for response in ("revise first", "revise second", "revise third"):
            request = events.get_request_info_events()[0]
            events = await workflow.run(responses={request.request_id: response})
        output = events.get_outputs()[0]
        self.assertEqual(output["status"], "manual_follow_up")
        self.assertEqual(output["verification"]["outcome"], "ON HOLD")
        self.assertNotIn("memo", output)


if __name__ == "__main__":
    unittest.main()
