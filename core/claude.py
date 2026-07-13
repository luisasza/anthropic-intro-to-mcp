from typing import Any, cast
from anthropic import Anthropic
from anthropic.types import (
    Message,
    MessageParam,
    ThinkingConfigParam,
    ToolResultBlockParam,
)


class Claude:
    def __init__(self, model: str):
        self.client = Anthropic()
        self.model = model

    def add_user_message(
        self,
        messages: list[MessageParam],
        message: Message | str | dict[str, Any] | list[ToolResultBlockParam],
    ) -> None:
        user_message = cast(
            MessageParam,
            {
                "role": "user",
                "content": message.content
                if isinstance(message, Message)
                else message,
            },
        )
        messages.append(user_message)

    def add_assistant_message(
        self,
        messages: list[MessageParam],
        message: Message | str | dict[str, Any],
    ) -> None:
        assistant_message = cast(
            MessageParam,
            {
                "role": "assistant",
                "content": message.content
                if isinstance(message, Message)
                else message,
            },
        )
        messages.append(assistant_message)

    def text_from_message(self, message: Message) -> str:
        return "\n".join(
            [block.text for block in message.content if block.type == "text"]
        )

    def chat(
        self,
        messages: list[MessageParam],
        system: str | None = None,
        temperature: float = 1.0,
        stop_sequences: list[str] | None = None,
        tools: list[Any] | None = None,
        thinking: bool = False,
        thinking_budget: int = 1024,
    ) -> Message:
        if thinking:
            thinking_payload: ThinkingConfigParam = {
                "type": "enabled",
                "budget_tokens": thinking_budget,
            }
        else:
            thinking_payload = {
                "type": "disabled",
            }

        message = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            messages=messages,
            temperature=temperature,
            stop_sequences=stop_sequences or [],
            system=system or "",
            tools=tools or [],
            thinking=thinking_payload,
        )
        return message
