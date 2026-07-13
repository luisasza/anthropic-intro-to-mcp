from typing import Any
from core.claude import Claude
from mcp_client import MCPClient
from core.tools import ToolManager
from anthropic.types import MessageParam


class Chat:
    def __init__(self, claude_service: Claude, clients: dict[str, MCPClient]):
        self.claude_service: Claude = claude_service
        self.clients: dict[str, MCPClient] = clients
        self.messages: list[MessageParam] = []
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.token_usage_history: list[dict[str, Any]] = []
        self.next_query_id = 1

    async def _process_query(self, query: str):
        self.messages.append({"role": "user", "content": query})

    async def run(
        self,
        query: str,
    ) -> str:
        final_text_response = ""
        query_id = self.next_query_id
        self.next_query_id += 1

        await self._process_query(query)

        while True:
            response = self.claude_service.chat(
                messages=self.messages,
                tools=await ToolManager.get_all_tools(self.clients),
            )

            # Track token usage from Claude's response
            if hasattr(response, "usage"):
                usage = response.usage
                self.total_input_tokens += getattr(usage, "input_tokens", 0) or 0
                self.total_output_tokens += getattr(usage, "output_tokens", 0) or 0
                self.token_usage_history.append(
                    {
                        "query_id": query_id,
                        "query": query,
                        "input_tokens": getattr(usage, "input_tokens", 0) or 0,
                        "output_tokens": getattr(usage, "output_tokens", 0) or 0,
                        "stop_reason": getattr(response, "stop_reason", None),
                        "model": getattr(self.claude_service, "model", None),
                    }
                )

            self.claude_service.add_assistant_message(self.messages, response)

            if response.stop_reason == "tool_use":
                print(self.claude_service.text_from_message(response))
                tool_result_parts = await ToolManager.execute_tool_requests(
                    self.clients, response
                )

                self.claude_service.add_user_message(
                    self.messages, tool_result_parts
                )
            else:
                final_text_response = self.claude_service.text_from_message(
                    response
                )
                break

        return final_text_response

    def clear_session(self, preserve_tokens: bool = True) -> None:
        self.messages = []
        if not preserve_tokens:
            self.total_input_tokens = 0
            self.total_output_tokens = 0
            self.token_usage_history = []
            self.next_query_id = 1
