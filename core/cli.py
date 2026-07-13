from typing import Any, List, Optional
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.key_processor import KeyPressEvent
from prompt_toolkit.styles import Style
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.auto_suggest import AutoSuggest, Suggestion
from prompt_toolkit.document import Document
from prompt_toolkit.buffer import Buffer

from mcp.types import Prompt
from core.cli_chat import CliChat


class CommandAutoSuggest(AutoSuggest):
    def __init__(self, prompts: List[Prompt]):
        self.prompts: List[Prompt] = prompts
        self.prompt_dict: dict[str, Prompt] = {prompt.name: prompt for prompt in prompts}

    def get_suggestion(
        self, buffer: Buffer, document: Document
    ) -> Optional[Suggestion]:
        text = document.text

        if not text.startswith("/"):
            return None

        parts = text[1:].split()

        if len(parts) == 1:
            cmd = parts[0]

            if cmd in self.prompt_dict:
                prompt = self.prompt_dict[cmd]
                if prompt.arguments and len(prompt.arguments) > 0:
                    arg = prompt.arguments[0]
                    arg_name = getattr(arg, "name", None)
                    if isinstance(arg_name, str):
                        return Suggestion(f" {arg_name}")

        return None


class UnifiedCompleter(Completer):
    def __init__(self):
        self.prompts: List[Prompt] = []
        self.prompt_dict: dict[str, Prompt] = {}
        self.resources: List[Any] = []

    def update_prompts(self, prompts: List[Prompt]):
        self.prompts = prompts
        self.prompt_dict = {prompt.name: prompt for prompt in prompts}

    def update_resources(self, resources: List[Any]):
        self.resources = resources

    def get_completions(self, document: Document, complete_event: Any) -> Any:
        text = document.text
        text_before_cursor = document.text_before_cursor

        if "@" in text_before_cursor:
            last_at_pos = text_before_cursor.rfind("@")
            prefix = text_before_cursor[last_at_pos + 1 :]

            for resource_id in self.resources:
                if resource_id.lower().startswith(prefix.lower()):
                    yield Completion(
                        resource_id,
                        start_position=-len(prefix),
                        display=resource_id,
                        display_meta="Resource",
                    )
            return

        if text.startswith("/"):
            parts = text[1:].split()

            if len(parts) <= 1 and not text.endswith(" "):
                cmd_prefix = parts[0] if parts else ""

                for prompt in self.prompts:
                    if prompt.name.startswith(cmd_prefix):
                        yield Completion(
                            prompt.name,
                            start_position=-len(cmd_prefix),
                            display=f"/{prompt.name}",
                            display_meta=prompt.description or "",
                        )
                return

            if len(parts) == 1 and text.endswith(" "):
                cmd = parts[0]

                if cmd in self.prompt_dict:
                    for id in self.resources:
                        yield Completion(
                            id,
                            start_position=0,
                            display=id,
                        )
                return

            if len(parts) >= 2:
                doc_prefix = parts[-1]

                for resource in self.resources:
                    if "id" in resource and resource["id"].lower().startswith(
                        doc_prefix.lower()
                    ):
                        yield Completion(
                            resource["id"],
                            start_position=-len(doc_prefix),
                            display=resource["id"],
                        )
                return


class CliApp:
    def __init__(self, agent: CliChat):
        self.agent = agent
        self.resources = []
        self.prompts = []

        self.completer = UnifiedCompleter()

        self.command_autosuggester = CommandAutoSuggest([])

        self.kb = KeyBindings()

        @self.kb.add("/")
        def _(event: KeyPressEvent):
            buffer = event.app.current_buffer
            if buffer.document.is_cursor_at_the_end and not buffer.text:
                buffer.insert_text("/")
                buffer.start_completion(select_first=False)
            else:
                buffer.insert_text("/")

        @self.kb.add("@")
        def _(event: KeyPressEvent):
            buffer = event.app.current_buffer
            buffer.insert_text("@")
            if buffer.document.is_cursor_at_the_end:
                buffer.start_completion(select_first=False)

        @self.kb.add(" ")
        def _(event: KeyPressEvent):
            buffer = event.app.current_buffer
            text = buffer.text

            buffer.insert_text(" ")

            if text.startswith("/"):
                parts = text[1:].split()

                if len(parts) == 1:
                    buffer.start_completion(select_first=False)
                elif len(parts) == 2:
                    arg = parts[1]
                    if (
                        "doc" in arg.lower()
                        or "file" in arg.lower()
                        or "id" in arg.lower()
                    ):
                        buffer.start_completion(select_first=False)

        self.history = InMemoryHistory()
        self.session: PromptSession[str] = PromptSession(
            completer=self.completer,
            history=self.history,
            key_bindings=self.kb,
            style=Style.from_dict(
                {
                    "prompt": "#aaaaaa",
                    "completion-menu.completion": "bg:#222222 #ffffff",
                    "completion-menu.completion.current": "bg:#444444 #ffffff",
                }
            ),
            complete_while_typing=True,
            complete_in_thread=True,
            auto_suggest=self.command_autosuggester,
            bottom_toolbar=self._bottom_toolbar,
        )

    async def initialize(self):
        await self.refresh_resources()
        await self.refresh_prompts()

    def _print_welcome_message(self) -> None:
        print("Welcome to MCP Chat!")
        print("Type /clear to clear conversation history while keeping token totals.")
        print("Type /reset to clear both conversation history and cumulative token totals.")
        print("Token usage is shown after every response.")
        print("Use @<doc_id> to attach document context and /<command> to invoke prompt commands.")

    def _bottom_toolbar(self) -> str:
        return "Commands: /clear /reset | Use @<doc_id> to attach document context | Token summary shown after every response"

    def _display_token_counts(self) -> None:
        if not self.agent.token_usage_history:
            return

        last_query_id = self.agent.token_usage_history[-1]["query_id"]
        query_entries = [
            entry
            for entry in self.agent.token_usage_history
            if entry["query_id"] == last_query_id
        ]

        query_input_tokens = sum(entry.get("input_tokens", 0) for entry in query_entries)
        query_output_tokens = sum(entry.get("output_tokens", 0) for entry in query_entries)

        model_name = query_entries[-1].get("model") if query_entries else None

        print("\nToken usage summary:")
        print("  Current query:")
        print(f"    Input tokens: {query_input_tokens}")
        print(f"    Output tokens: {query_output_tokens}")
        if model_name:
            print(f"    Model: {model_name}")
        print("  Cumulative totals:")
        print(f"    Input tokens: {self.agent.total_input_tokens}")
        print(f"    Output tokens: {self.agent.total_output_tokens}")

    def _display_response_metadata(self) -> None:
        if not self.agent.token_usage_history:
            return

        latest_entry = self.agent.token_usage_history[-1]
        model_name = latest_entry.get("model")
        if model_name:
            print(f"\nModel: {model_name}")

        self._display_token_counts()

    async def refresh_resources(self):
        try:
            self.resources = await self.agent.list_docs_ids()
            self.completer.update_resources(self.resources)
        except Exception as e:
            print(f"Error refreshing resources: {e}")

    async def refresh_prompts(self):
        try:
            self.prompts = await self.agent.list_prompts()
            self.completer.update_prompts(self.prompts)
            self.command_autosuggester = CommandAutoSuggest(self.prompts)
            self.session.auto_suggest = self.command_autosuggester
        except Exception as e:
            print(f"Error refreshing prompts: {e}")

    async def _handle_special_command(self, user_input: str) -> bool:
        normalized = user_input.strip().lower()
        if normalized in {"/clear", "clear"}:
            self.agent.clear_session(preserve_tokens=True)
            print("\nSession cleared. Conversation history removed, token totals preserved.")
            return True
        if normalized in {"/reset", "reset", "/clear --full", "/reset --full"}:
            self.agent.clear_session(preserve_tokens=False)
            print("\nSession and token history cleared.")
            return True
        return False

    async def run(self):
        self._print_welcome_message()
        while True:
            try:
                user_input: str = await self.session.prompt_async("MCP> ")
                if not user_input.strip():
                    continue

                if await self._handle_special_command(user_input):
                    continue

                response = await self.agent.run(user_input)
                print(f"\nResponse:\n{response}")
                self._display_response_metadata()
            except KeyboardInterrupt:
                break
