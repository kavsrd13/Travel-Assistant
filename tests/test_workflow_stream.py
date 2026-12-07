import os
import tempfile
import unittest
from enum import Enum
from types import SimpleNamespace
from unittest.mock import patch

from agent_framework import AgentResponse, AgentResponseUpdate, Content, Message

from async_helpers import drain
from telemetry_store import get_events, start_run
from workflow_stream import stream_agent_messages


def update(executor, message_id, text):
    return SimpleNamespace(
        type="intermediate", executor_id=executor,
        data=AgentResponseUpdate(contents=[Content.from_text(text)], role="assistant", message_id=message_id),
    )


class FakeStream:
    def __init__(self, events, final_outputs=()):
        self.events = events
        self.final_outputs = list(final_outputs)

    async def __aiter__(self):
        for event in self.events:
            yield event

    async def get_final_response(self):
        return SimpleNamespace(get_outputs=lambda: self.final_outputs)


class FakeWorkflow:
    def __init__(self, stream):
        self.stream = stream

    def run(self, task, stream=True):
        return self.stream


class WorkflowStreamTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = patch.dict(
            os.environ,
            {"TELEMETRY_DB_PATH": os.path.join(self.temp_dir.name, "telemetry.db"), "ENABLE_SENSITIVE_DATA": "true"},
            clear=False,
        )
        self.env.start()
        self.run_id = start_run("", "m")

    def tearDown(self):
        self.env.stop()
        self.temp_dir.cleanup()

    def test_streamed_chunks_are_joined_into_one_message_per_agent_turn(self):
        events = [
            update("FlightAgent", "m1", "Found "),
            update("FlightAgent", "m1", "3 flights"),
            update("HotelAgent", "m2", "Two hotels"),
            SimpleNamespace(type="output", executor_id="orchestrator", data=AgentResponse(messages=[Message("assistant", ["Final plan"])])),
        ]
        messages = drain(stream_agent_messages(FakeWorkflow(FakeStream(events)), "task", self.run_id))

        self.assertEqual(
            messages,
            [("FlightAgent", "Found 3 flights"), ("HotelAgent", "Two hotels"), ("MagenticManager", "Final plan")],
        )
        stored = [(e["agent_name"], e["output_text"]) for e in get_events(run_id=self.run_id)]
        self.assertEqual(stored, messages)

    def test_final_answer_falls_back_to_the_final_response(self):
        stream = FakeStream([update("FlightAgent", "m1", "Done")], final_outputs=[AgentResponse(messages=[Message("assistant", ["Summary"])])])
        messages = drain(stream_agent_messages(FakeWorkflow(stream), "task", self.run_id))
        self.assertEqual(messages[-1], ("MagenticManager", "Summary"))

    def test_orchestrator_events_are_recorded(self):
        class Kind(Enum):
            PLAN_CREATED = "plan_created"

        data = SimpleNamespace(event_type=Kind.PLAN_CREATED, content=Message("assistant", ["The plan"]))
        events = [SimpleNamespace(type="magentic_orchestrator", data=data)]
        drain(stream_agent_messages(FakeWorkflow(FakeStream(events)), "task", self.run_id))

        event = get_events(run_id=self.run_id)[0]
        self.assertEqual(event["event_type"], "orchestrator")
        self.assertIn("plan_created", event["details_json"])
        self.assertIn("The plan", event["details_json"])


if __name__ == "__main__":
    unittest.main()
