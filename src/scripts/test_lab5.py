"""Offline regression tests for the prepared Lab 5 workflows."""

import importlib
import io
import os
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from agent_framework.openai import OpenAIChatClient

from src.scripts.lab5_common import (
    InvoicePick, draft_memo, flow_text, make_invoice_resolver, offline_client, offline_memo_writer, readable_output, readable_review, step_summary,
    verify_sample,
)

graph = importlib.import_module("src.scripts.07_graph_workflow")
human = importlib.import_module("src.scripts.08_human_review")
handoff = importlib.import_module("src.scripts.09_multi_agent_handoff")
publish = importlib.import_module("src.scripts.10_publish_policy_agent")
visualize = importlib.import_module("src.scripts.11_visualize_workflows")
devui = importlib.import_module("src.scripts.12_devui")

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


class FlowTests(unittest.IsolatedAsyncioTestCase):
    def test_graph_flow_shows_conditional_edges_in_every_format(self):
        workflow = graph.build_graph(offline_memo_writer)
        mermaid = flow_text(workflow, "mermaid")
        self.assertIn("verify -. conditional .-> approved_memo;", mermaid)
        drawing = flow_text(workflow, "ascii")
        for name in ("verify", "approved_memo", "exception_memo"):
            self.assertIn(f"│ {name}", drawing)
        self.assertEqual(drawing.count("▼"), 2)
        self.assertIn("┄", drawing)
        self.assertIn("digraph", flow_text(workflow, "dot"))
        for bad in ("none", "svg"):
            with self.subTest(fmt=bad), self.assertRaises(ValueError):
                flow_text(workflow, bad)

    def test_handoff_flow_lists_the_specialists_without_credentials(self):
        drawing = flow_text(handoff.build_handoff(offline_client()), "ascii")
        for name in ("TriageAgent", "PolicyAgent", "VerifierAgent", "DataAgent"):
            self.assertIn(name, drawing)
        self.assertEqual(drawing.count("▼"), 3)
        self.assertIn("DataAgent ──▶ TriageAgent", drawing)

    async def test_flow_only_prints_the_flow_and_never_runs_or_calls_azure(self):
        for module, argument in ((graph, TTS), (human, TTS), (handoff, "คำถาม")):
            with self.subTest(module=module.__name__), patch.object(
                module, "make_memo_agent", side_effect=AssertionError("Azure used"), create=True
            ), redirect_stdout(io.StringIO()) as output:
                await module.main(argument, "ascii", True)
            self.assertIn("workflow flow (ascii", output.getvalue())
            self.assertNotIn("[verify] INV", output.getvalue())

    async def test_memo_agent_waiting_for_tool_approval_is_a_clear_error(self):
        agent = MagicMock()
        agent.run = AsyncMock(return_value=SimpleNamespace(text="", user_input_requests=[object()]))
        with self.assertRaisesRegex(RuntimeError, "approval"):
            await draft_memo(agent, SOS, verify_sample(SOS))

    async def test_flow_is_printed_before_a_real_run(self):
        async def fake_draft(_agent, filename, verification, feedback):
            return await fake_memo(filename, verification, feedback)

        with patch.object(graph, "make_memo_agent", return_value=object()), patch.object(
            graph, "draft_memo", new=fake_draft
        ), redirect_stdout(io.StringIO()) as output:
            await graph.main(SOS, "ascii", False)
        printed = output.getvalue()
        self.assertLess(printed.index("▼"), printed.index("[verify] INV"))
        self.assertIn('"outcome": "APPROVED"', printed)


class IntakeTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def agent_picking(filename):
        agent = MagicMock()
        agent.run = AsyncMock(return_value=SimpleNamespace(value=InvoicePick(filename=filename)))
        return agent

    async def test_exact_file_name_skips_the_model(self):
        agent = self.agent_picking(SOS)
        self.assertEqual(await make_invoice_resolver(agent)(f" {TTS} "), TTS)
        agent.run.assert_not_called()

    async def test_sentence_is_resolved_by_the_model_but_only_to_a_known_sample(self):
        sentence = "ช่วยตรวจใบแจ้งหนี้ของไทยเทคโซลูชันส์หน่อย"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(await make_invoice_resolver(self.agent_picking(TTS))(sentence), TTS)
        for bad in (None, "../data/secret.pdf", "INV-NOPE.pdf"):
            with self.subTest(pick=bad), self.assertRaisesRegex(ValueError, "ไม่พบใบแจ้งหนี้"):
                await make_invoice_resolver(self.agent_picking(bad))(sentence)

    async def test_workflows_run_the_rules_on_the_resolved_file_not_the_sentence(self):
        async def resolve(_request):
            return TTS

        with redirect_stdout(io.StringIO()):
            output = (await graph.build_graph(fake_memo, resolve=resolve).run("ตรวจใบแจ้งหนี้ไทยเทค")).get_outputs()[0]
            events = await human.build_review(fake_memo, resolve=resolve).run("ตรวจใบแจ้งหนี้ไทยเทค")
        self.assertEqual(output["verification"]["outcome"], "ON HOLD")
        self.assertEqual(events.get_request_info_events()[0].data.filename, TTS)


class HandoffReadableTests(unittest.IsolatedAsyncioTestCase):
    async def test_routing_is_named_and_cards_of_silent_agents_are_hidden(self):
        from agent_framework import WorkflowEvent
        from agent_framework._types import AgentResponseUpdate
        from agent_framework_devui._mapper import MessageMapper
        from agent_framework_orchestrations import HandoffSentEvent
        from agent_framework_orchestrations._orchestration_request_info import AgentExecutorRequest

        names = ("_serialize_value", "_serialize_request_data", "_convert_workflow_event", "_convert_agent_update")
        saved = [getattr(MessageMapper, name) for name in names]
        self.addCleanup(lambda: [setattr(MessageMapper, n, f) for n, f in zip(names, saved)])
        self.assertTrue(devui.install_readable())
        mapper, context = MessageMapper(), {"sequence_counter": 0, "item_id": "item", "response_id": "resp"}
        quiet = WorkflowEvent.executor_invoked("PolicyAgent", AgentExecutorRequest(messages=[], should_respond=False))
        self.assertEqual(await mapper._convert_workflow_event(quiet, context), [])
        self.assertEqual(await mapper._convert_workflow_event(WorkflowEvent.executor_completed("PolicyAgent", None), context), [])
        real = WorkflowEvent.executor_invoked("DataAgent", AgentExecutorRequest(messages=[], should_respond=True))
        self.assertEqual(len(await mapper._convert_workflow_event(real, context)), 1)

        sent = WorkflowEvent("handoff_sent", data=HandoffSentEvent("TriageAgent", "DataAgent"))
        context["exec_item_TriageAgent"] = "exec_TriageAgent_1"
        shown = await mapper._convert_workflow_event(sent, context)
        self.assertIn("TriageAgent → DataAgent", shown[0].data["data"])
        self.assertIn("TriageAgent → DataAgent", "".join(getattr(e, "delta", "") for e in shown))  # Triage card text

        from agent_framework import Content
        context.update({"current_executor_id": "DataAgent", "exec_item_DataAgent": "exec_DataAgent_1"})

        def update(text):
            return AgentResponseUpdate(contents=[Content.from_text(text)], role="assistant", author_name="DataAgent")

        deltas = []
        for text in ("คำตอบ", " ครบ", "คำตอบ ครบ"):  # the last one repeats the whole text
            deltas += [e.delta for e in await mapper._convert_agent_update(update(text), context) if hasattr(e, "delta")]
        self.assertEqual("".join(deltas), "คำตอบ ครบ")
        updates = [AgentResponseUpdate(contents=[], role="assistant", author_name="TriageAgent")]
        self.assertIn("TriageAgent → DataAgent", mapper._serialize_value(updates)["เลือกส่งต่อ"])

    async def test_devui_handoff_ends_after_the_specialist_answers_without_a_pause(self):
        from types import SimpleNamespace as NS

        def msg(role, author, text):
            return NS(role=role, author_name=author, text=text)

        done = handoff.answered_by_specialist
        self.assertFalse(done([]))
        self.assertFalse(done([msg("user", None, "q"), msg("assistant", "TriageAgent", "")]))
        self.assertFalse(done([msg("assistant", "DataAgent", "  ")]))
        self.assertTrue(done([msg("user", None, "q"), msg("assistant", "PolicyAgent", "คำตอบ")]))
        # An answer to an earlier question must not end the run for the next question.
        self.assertFalse(done([msg("user", None, "q1"), msg("assistant", "PolicyAgent", "a1"), msg("user", None, "q2")]))

    def test_devui_handoff_forgets_the_previous_question_before_a_new_one(self):
        from agent_framework import Workflow

        with patch.object(Workflow, "run", return_value="ran") as run:
            workflow = handoff.build_handoff(offline_client(), single_answer=True)
        agents = [e for e in workflow.executors.values() if hasattr(e, "_full_conversation")]
        self.assertEqual(len(agents), 4)

        def remember():
            for executor in agents:
                executor._full_conversation = ["old"]
                executor._cache.append("old")

        remember()
        workflow.run("คำถามใหม่")
        self.assertTrue(all(not e._full_conversation and not e._cache for e in agents))
        remember()
        workflow.run(responses={"id": "answer"})  # answering a pending request keeps the conversation
        self.assertTrue(all(e._full_conversation == ["old"] for e in agents))
        self.assertEqual(run.call_count, 2)


class ReadableTests(unittest.IsolatedAsyncioTestCase):
    def test_text_keeps_the_rules_outcome_and_lists_the_exceptions(self):
        verification = verify_sample(TTS)
        text = readable_output({"verification": verification, "memo": "ฉบับร่าง"})
        self.assertIn("ผลตรวจจากกฎ (verify_invoice): ON HOLD", text)
        self.assertIn("[HOLD] unit_price", text)
        self.assertIn("ฉบับร่าง", text)
        self.assertNotIn("{", text)
        self.assertIn("(cancelled)", readable_output({"status": "cancelled", "verification": verification}))
        self.assertIn("revise <ข้อความ>", readable_review(TTS, verification, "ฉบับร่าง", 1))
        summary = step_summary(TTS, verification)
        self.assertEqual(summary["ผลตรวจจากกฎ (verify_invoice)"], "ON HOLD")
        self.assertTrue(all(isinstance(value, str) for value in summary.values()))

    def test_unknown_file_error_lists_the_valid_names(self):
        with self.assertRaisesRegex(ValueError, TTS):
            verify_sample("INV-X.pdf")

    async def test_graph_readable_mode_outputs_text_and_default_stays_a_dict(self):
        text = (await graph.build_graph(fake_memo, readable=True).run(TTS)).get_outputs()[0]
        self.assertIsInstance(text, str)
        self.assertIn("ON HOLD", text)
        with patch("builtins.print"):
            self.assertIsInstance((await graph.build_graph(fake_memo).run(TTS)).get_outputs()[0], dict)

    async def test_review_readable_mode_shows_the_draft_before_pausing(self):
        workflow = human.build_review(fake_memo, readable=True)
        events = await workflow.run(TTS)
        shown = [event.data for event in events if event.type == "data"]
        self.assertEqual(len(shown), 1)
        self.assertIn("ระบบหยุดรอผู้ตรวจทาน", shown[0])
        request = events.get_request_info_events()[0]
        self.assertIsInstance(request.data, human.ReviewRequest)
        output = (await workflow.run(responses={request.request_id: "cancel"})).get_outputs()[0]
        self.assertIn("ผู้ตรวจทานยกเลิก (cancelled)", output)
        plain = await human.build_review(fake_memo).run(TTS)
        self.assertEqual([event for event in plain if event.type == "data"], [])


class DevUiTests(unittest.TestCase):
    def test_forms_explain_the_input_and_the_reviewer_reply(self):
        from agent_framework_devui import _utils

        original = _utils.generate_input_schema
        self.addCleanup(setattr, _utils, "generate_input_schema", original)
        devui.install_prefill()
        scope = {"__name__": "agent_framework_devui._server", "schema": _utils.generate_input_schema}
        exec("def info(kind):\n    return schema(kind)", scope)
        start = scope["info"](str)
        self.assertIn(devui.SAMPLE_INPUT, start["description"])
        self.assertIn(devui.APPROVED_INPUT, start["description"])
        self.assertNotIn("default", start)  # a default would make DevUI run the form without showing it
        scope["__name__"] = "agent_framework_devui._executor"
        reply = eval("schema(str)", {"__name__": "agent_framework_devui._executor", "schema": _utils.generate_input_schema})
        self.assertIn("revise <ข้อความ>", reply["description"])
        self.assertEqual(reply["default"], "continue")

    def test_readable_serializer_replaces_only_the_two_workshop_dataclasses(self):
        from agent_framework_devui._mapper import MessageMapper

        value_original, request_original = MessageMapper._serialize_value, MessageMapper._serialize_request_data
        self.addCleanup(setattr, MessageMapper, "_serialize_value", value_original)
        self.addCleanup(setattr, MessageMapper, "_serialize_request_data", request_original)
        self.assertTrue(devui.install_readable())
        self.assertTrue(devui.install_readable())  # idempotent
        mapper = MessageMapper()
        verified = graph.VerifiedInvoice(TTS, verify_sample(TTS))
        self.assertEqual(mapper._serialize_value([verified])[0]["ผลตรวจจากกฎ (verify_invoice)"], "ON HOLD")
        review = human.ReviewRequest(TTS, verify_sample(TTS), "ฉบับร่าง", 1)
        data = mapper._serialize_request_data(review)
        self.assertEqual((data["บันทึกจาก AI (ฉบับร่าง)"], data["แก้ไขแล้ว"]), ("ฉบับร่าง", "1 จาก 2 ครั้ง"))
        self.assertEqual(mapper._serialize_value({"a": [1, "x"]}), {"a": [1, "x"]})


    def test_list_shows_all_three_entities_without_azure_or_a_server(self):
        with patch.object(devui, "build_entities", side_effect=AssertionError("built")), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(devui.main(["--list"]), 0)
        for name in ("ap_graph", "ap_human_review", "ap_handoff"):
            self.assertIn(name, output.getvalue())

    def test_entities_are_the_prepared_workflows_with_readable_names(self):
        client = OpenAIChatClient(model="test", azure_endpoint="https://example.openai.azure.com", api_key="test")
        with patch.object(devui, "make_memo_agent", return_value=object()), \
                patch.object(handoff, "make_client", return_value=client):
            built = devui.build_entities()
        self.assertEqual([workflow.name for workflow in built], ["ap_graph", "ap_human_review", "ap_handoff"])
        with patch.object(devui, "make_memo_agent", return_value=object()):
            self.assertEqual(len(devui.build_entities(("graph",))), 1)
            self.assertTrue(devui.build_entities(("graph",))[0].get_start_executor())

    def test_start_form_is_explained_but_not_prefilled_and_reply_shows_the_format(self):
        from agent_framework_devui import _utils

        original = _utils.generate_input_schema
        self.addCleanup(setattr, _utils, "generate_input_schema", original)
        self.assertTrue(devui.install_prefill())
        self.assertTrue(devui.install_prefill())  # idempotent
        server_globals = {"__name__": "agent_framework_devui._server", "schema": _utils.generate_input_schema}
        exec("def info(kind):\n    return schema(kind)", server_globals)
        start = server_globals["info"](str)
        self.assertNotIn("default", start)
        self.assertIn(devui.SAMPLE_INPUT, start["description"])
        message = server_globals["info"](_utils.Message) if hasattr(_utils, "Message") else None
        if message:
            self.assertNotIn("default", message["properties"]["contents"])
            self.assertIn(devui.SAMPLE_QUESTION, message["properties"]["contents"]["description"])
        # Outside the server and executor modules the schema is left as DevUI makes it.
        self.assertNotIn("default", _utils.generate_input_schema(str))

    def test_serves_on_localhost_only_and_explains_a_missing_package(self):
        served = MagicMock()
        fake = SimpleNamespace(serve=served)
        with patch.object(devui, "build_entities", return_value=["workflow"]), \
                patch.dict("sys.modules", {"agent_framework.devui": fake}), \
                patch.dict(os.environ, {"DEVUI_AUTH_TOKEN": ""}), redirect_stdout(io.StringIO()) as output:
            self.assertEqual(devui.main(["graph", "--port", "9001"]), 0)
        kwargs = served.call_args.kwargs
        self.assertEqual((kwargs["host"], kwargs["port"], kwargs["entities"]), ("127.0.0.1", 9001, ["workflow"]))
        self.assertGreaterEqual(len(kwargs["auth_token"]), 32)
        self.assertIn(kwargs["auth_token"], output.getvalue())
        with patch.object(devui, "build_entities", return_value=[]), \
                patch.dict("sys.modules", {"agent_framework.devui": fake}), \
                patch.dict(os.environ, {"DEVUI_AUTH_TOKEN": "my-own-token"}), redirect_stdout(io.StringIO()):
            devui.main(["graph"])
        self.assertEqual(served.call_args.kwargs["auth_token"], "my-own-token")
        with patch.dict("sys.modules", {"agent_framework.devui": None}), \
                redirect_stdout(io.StringIO()), patch("sys.stderr", new_callable=io.StringIO) as error:
            self.assertEqual(devui.main(["graph"]), 1)
        self.assertIn("uv pip install", error.getvalue())


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.project = MagicMock()
        self.client = self.project.get_openai_client.return_value.__enter__.return_value
        self.client.vector_stores.retrieve.return_value = SimpleNamespace(
            status="completed", file_counts=SimpleNamespace(total=2, completed=2)
        )
        self.policy = importlib.import_module("src.scripts.03_vector_search")
        self.environment = patch.dict(os.environ, {
            "AP_AGENT_SUFFIX": "learner-12",
            "FOUNDRY_PROJECT_ENDPOINT": "https://example.services.ai.azure.com/api/projects/test",
            "FOUNDRY_DEPLOYMENT_CHAT": "different-model",
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def run_publish(self):
        with patch("azure.identity.DefaultAzureCredential"), \
                patch("azure.ai.projects.AIProjectClient") as project_class, \
                patch("builtins.print"):
            project_class.return_value.__enter__.return_value = self.project
            publish.main()

    def test_pins_model_and_attaches_retained_policy_store(self):
        for created in (True, False):
            with self.subTest(created=created), patch.object(
                self.policy, "ensure_policy_vector_store",
                return_value=("store", created, ["file-1", "file-2"] if created else []),
            ) as ensure:
                self.run_publish()
                ensure.assert_called_once_with(self.client)
                definition = self.project.agents.create_version.call_args.kwargs["definition"]
                self.assertEqual(definition.model, "gpt-6-luna")
                self.assertEqual(definition.tools[0].type, "file_search")
                self.assertEqual(definition.tools[0].vector_store_ids, ["store"])
                self.client.vector_stores.delete.assert_not_called()
                self.client.files.delete.assert_not_called()

    def test_republishing_creates_versions_under_the_same_agent_name(self):
        self.project.agents.create_version.side_effect = [
            SimpleNamespace(name="APPolicyAgent-learner-12", version=str(version))
            for version in (1, 2)
        ]
        with patch.object(
            self.policy, "ensure_policy_vector_store", return_value=("store", False, []),
        ):
            self.run_publish()
            self.run_publish()
        self.assertEqual(self.project.agents.create_version.call_count, 2)
        for call in self.project.agents.create_version.call_args_list:
            self.assertEqual(call.kwargs["agent_name"], "APPolicyAgent-learner-12")
            self.assertEqual(call.kwargs["definition"].model, "gpt-6-luna")
            self.assertEqual(call.kwargs["definition"].tools[0].vector_store_ids, ["store"])
        self.project.agents.get.assert_not_called()

    def test_publish_failure_cleans_up_only_new_resources(self):
        self.project.agents.create_version.side_effect = RuntimeError("deployment unavailable")
        for created in (True, False):
            self.client.reset_mock()
            with self.subTest(created=created), patch.object(
                self.policy, "ensure_policy_vector_store",
                return_value=("store", created, ["file-1"] if created else []),
            ), self.assertRaisesRegex(RuntimeError, "deployment unavailable"):
                self.run_publish()
            if created:
                self.client.vector_stores.delete.assert_called_once_with("store")
                self.client.files.delete.assert_called_once_with("file-1")
            else:
                self.client.vector_stores.delete.assert_not_called()
                self.client.files.delete.assert_not_called()

    def test_incomplete_index_is_not_published(self):
        for status, total, completed in (
            ("in_progress", 2, 1), ("completed", 2, 1), ("completed", 0, 0),
        ):
            self.client.vector_stores.retrieve.return_value = SimpleNamespace(
                status=status, file_counts=SimpleNamespace(total=total, completed=completed)
            )
            with self.subTest(status=status, total=total, completed=completed), patch.object(
                self.policy, "ensure_policy_vector_store", return_value=("store", False, []),
            ), self.assertRaisesRegex(RuntimeError, "not fully indexed"):
                self.run_publish()
        self.project.agents.create_version.assert_not_called()
        self.client.vector_stores.delete.assert_not_called()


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
