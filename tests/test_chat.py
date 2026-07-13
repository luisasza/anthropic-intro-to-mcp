import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace

from core.chat import Chat
from core.cli import CliApp


class FakeClaudeService:
    def __init__(self):
        self.model = "claude-test-model"
        self.messages = []

    def chat(self, messages, tools=None):
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text="done")],
            usage=SimpleNamespace(input_tokens=12, output_tokens=5),
        )

    def add_assistant_message(self, messages, message):
        self.messages.append(("assistant", message))

    def add_user_message(self, messages, message):
        self.messages.append(("user", message))

    def text_from_message(self, message):
        return "done"


class ChatModelTrackingTests(unittest.TestCase):
    def test_token_usage_history_includes_model(self):
        chat = Chat(claude_service=FakeClaudeService(), clients={})

        # Avoid executing any real async logic beyond the method being tested.
        import asyncio

        async def run_chat():
            return await chat.run("hello")

        asyncio.run(run_chat())

        self.assertEqual(chat.token_usage_history[0]["model"], "claude-test-model")

    def test_cli_prints_model_for_every_response(self):
        class FakeAgent:
            def __init__(self):
                self.token_usage_history = [
                    {
                        "query_id": 1,
                        "query": "hello",
                        "input_tokens": 10,
                        "output_tokens": 2,
                        "model": "claude-test-model",
                    }
                ]
                self.total_input_tokens = 10
                self.total_output_tokens = 2

        app = CliApp(agent=FakeAgent())
        output = io.StringIO()

        with redirect_stdout(output):
            app._display_response_metadata()

        self.assertIn("Model: claude-test-model", output.getvalue())


if __name__ == "__main__":
    unittest.main()
