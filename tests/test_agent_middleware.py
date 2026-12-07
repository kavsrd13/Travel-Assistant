import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from agent_framework import ChatResponse, Content, Message

from agent_middleware import TokenUsageMiddleware, ToolAuditMiddleware
from async_helpers import run_immediately
from telemetry_store import get_events, start_run


async def _noop():
    return None


class AgentMiddlewareTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(
            os.environ,
            {"TELEMETRY_DB_PATH": os.path.join(self.temp_dir.name, "telemetry.db"), "ENABLE_SENSITIVE_DATA": "true"},
            clear=False,
        )
        self.env.start()
        self.run_id = start_run("", "test-deployment")

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def tool_context(self, result):
        return SimpleNamespace(
            arguments={"location": "Bali"},
            function=SimpleNamespace(name="search_tripadvisor", description="Find attractions."),
            result=result,
        )

    def test_tool_middleware_records_arguments_result_and_latency(self):
        context = self.tool_context({"results": [{"title": "Temple"}], "result_count": 1})
        middleware = ToolAuditMiddleware(run_id=self.run_id, agent_name="TripAdvisorAgent")
        run_immediately(middleware.process(context, _noop))

        event = get_events(run_id=self.run_id)[0]
        self.assertEqual((event["event_type"], event["status"]), ("tool_call", "completed"))
        self.assertEqual(json.loads(event["arguments_json"]), {"location": "Bali"})
        self.assertEqual(json.loads(event["result_json"])["result_count"], 1)
        self.assertEqual(json.loads(event["details_json"])["description"], "Find attractions.")
        self.assertGreaterEqual(event["duration_ms"], 0)

    def test_tool_returned_error_is_recorded_as_failure(self):
        context = self.tool_context([{"error": "SerpAPI timed out"}])
        middleware = ToolAuditMiddleware(run_id=self.run_id, agent_name="TripAdvisorAgent")
        run_immediately(middleware.process(context, _noop))

        event = get_events(run_id=self.run_id)[0]
        self.assertEqual((event["status"], event["error_type"]), ("failed", "ToolReportedError"))
        self.assertIn("timed out", json.loads(event["details_json"])["error_message"])

    def test_tool_exception_is_recorded_and_reraised(self):
        async def boom():
            raise ValueError("bad input")

        middleware = ToolAuditMiddleware(run_id=self.run_id, agent_name="FlightAgent")
        with self.assertRaises(ValueError):
            run_immediately(middleware.process(self.tool_context(None), boom))
        event = get_events(run_id=self.run_id)[0]
        self.assertEqual((event["status"], event["error_type"]), ("failed", "ValueError"))

    def chat_response(self):
        return ChatResponse(
            messages=[
                Message(
                    "assistant",
                    [Content.from_text("Checking flights"), Content.from_function_call(call_id="c1", name="search_flights", arguments={"q": "DEL"})],
                )
            ],
            model="gpt-4.1",
            finish_reason="tool_calls",
            usage_details={"input_token_count": 17, "output_token_count": 9, "total_token_count": 26, "cache_read_input_token_count": 4},
        )

    def chat_context(self, **overrides):
        values = {"messages": [Message("user", ["Plan a trip"])], "result": self.chat_response(), "stream": False, "stream_result_transforms": []}
        return SimpleNamespace(**{**values, **overrides})

    def test_model_middleware_reads_dict_usage_from_real_chat_response(self):
        middleware = TokenUsageMiddleware(run_id=self.run_id, agent_name="FlightAgent")
        run_immediately(middleware.process(self.chat_context(), _noop))

        event = get_events(run_id=self.run_id)[0]
        self.assertEqual((event["input_tokens"], event["output_tokens"], event["total_tokens"]), (17, 9, 26))
        self.assertEqual(event["cached_tokens"], 4)
        self.assertEqual((event["model"], event["finish_reason"]), ("gpt-4.1", "tool_calls"))
        self.assertEqual(event["output_text"], "Checking flights")
        self.assertEqual(json.loads(event["requested_tools_json"])[0]["name"], "search_flights")
        self.assertEqual(json.loads(event["input_json"])[0]["parts"][0]["text"], "Plan a trip")

    def test_streamed_model_call_is_recorded_when_the_stream_finishes(self):
        context = self.chat_context(stream=True, result=object())
        middleware = TokenUsageMiddleware(run_id=self.run_id, agent_name="FlightAgent")
        run_immediately(middleware.process(context, _noop))
        self.assertEqual(get_events(run_id=self.run_id), [])

        (hook,) = context.stream_result_transforms
        response = self.chat_response()
        self.assertIs(hook(response), response)
        self.assertEqual(get_events(run_id=self.run_id)[0]["total_tokens"], 26)

    def test_telemetry_failure_does_not_break_the_run(self):
        middleware = TokenUsageMiddleware(run_id=self.run_id, agent_name="FlightAgent")
        with patch("agent_middleware.record_event", side_effect=RuntimeError("disk full")):
            with self.assertLogs("agent_middleware", level="ERROR"):
                run_immediately(middleware.process(self.chat_context(), _noop))


if __name__ == "__main__":
    unittest.main()
