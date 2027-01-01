"""The agent loop shared by both pipelines (spec §7.4, §8, ADR-3).

Dispatch tool calls, accumulate a transcript, enforce the budget, decide
termination. Ingestion and recovery differ only in the prompt and the tool set —
this module contains **no** vault-specific or pipeline-specific logic.

The tool set is responsible for charging the budget on each ``dispatch``; the
loop only reads ``budget.exhausted`` to decide when to stop.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from ..errors import GroundtruthError, is_transient
from ..llm.client import ZERO_USAGE, LLMResponse, TokenUsage
from .budget import Budget


class AgentStatus(StrEnum):
    COMPLETED = "completed"
    EXHAUSTED = "exhausted"
    FAILED = "failed"


class ToolSet(Protocol):
    @property
    def schemas(self) -> list[dict[str, Any]]: ...

    def dispatch(self, name: str, arguments: dict[str, Any]) -> str: ...


class LLMLike(Protocol):
    def complete(
        self,
        role: str,
        messages: Sequence[Mapping[str, Any]],
        *,
        tools: Sequence[Mapping[str, Any]] | None = None,
    ) -> LLMResponse: ...


@dataclass(frozen=True)
class ToolInvocation:
    name: str
    arguments: dict[str, Any]
    result: str


@dataclass
class AgentOutcome:
    status: AgentStatus
    final_text: str | None = None
    transcript: list[ToolInvocation] = field(default_factory=list)
    messages: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    #: Token usage summed over every ``client.complete`` call this run made.
    usage: TokenUsage = ZERO_USAGE
    #: Number of ``client.complete`` calls this run made.
    turns: int = 0
    #: The tool set converged and the run ended on a final turn without tools (§7.4).
    converged: bool = False


def _initial_messages(system: str | Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    # A bare string is the whole instruction+content for the loop. Send it as a
    # `user` turn, not `system`: several chat templates (Qwen, some Llama/Mistral
    # builds) reject a messages array with no user message ("no user query found
    # in messages" -> HTTP 500), and the content is a task prompt anyway.
    if isinstance(system, str):
        return [{"role": "user", "content": system}]
    return [dict(message) for message in system]


def _assistant_message(response: LLMResponse) -> dict[str, Any]:
    message: dict[str, Any] = {"role": "assistant", "content": response.text}
    if response.tool_calls:
        message["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
            }
            for call in response.tool_calls
        ]
    return message


def run_agent(
    client: LLMLike,
    role: str,
    system: str | Sequence[Mapping[str, Any]],
    tools: ToolSet,
    budget: Budget,
    *,
    converged_prompt: str | None = None,
) -> AgentOutcome:
    """Run the agent loop until the model stops requesting tools or the budget is spent.

    With ``converged_prompt``, a tool set that reports ``converged`` (§7.4) ends the
    loop: the prompt is sent as a user turn with no tools offered, and that turn's
    text is the answer. Without it, convergence is ignored.
    """
    messages = _initial_messages(system)
    transcript: list[ToolInvocation] = []
    usage = ZERO_USAGE
    turns = 0
    # Safety net: the budget normally bounds this, but a tool set that never
    # charges must not spin forever.
    hard_cap = 2 * budget.limits.max_tool_calls + 10

    for _ in range(hard_cap):
        if budget.exhausted:
            return AgentOutcome(
                AgentStatus.EXHAUSTED, None, transcript, messages, usage=usage, turns=turns
            )

        try:
            turns += 1
            response = client.complete(role, messages, tools=tools.schemas)
        except GroundtruthError as exc:
            if is_transient(exc):
                # The model server is down or slow: let the caller's retry policy
                # decide (§12.2). Turning it into FAILED would make it terminal.
                raise
            return AgentOutcome(
                AgentStatus.FAILED,
                None,
                transcript,
                messages,
                error=str(exc),
                usage=usage,
                turns=turns,
            )

        usage = usage + response.usage
        messages.append(_assistant_message(response))

        if not response.tool_calls:
            return AgentOutcome(
                AgentStatus.COMPLETED, response.text, transcript, messages, usage=usage, turns=turns
            )

        for call in response.tool_calls:
            try:
                result = tools.dispatch(call.name, call.arguments)
            except Exception as exc:  # tool errors are reported to the model, not raised
                result = f"tool error: {exc}"
            transcript.append(ToolInvocation(call.name, call.arguments, result))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

        if converged_prompt is not None and getattr(tools, "converged", False):
            return _final_turn(client, role, messages, transcript, converged_prompt, usage, turns)

    return AgentOutcome(
        AgentStatus.FAILED,
        None,
        transcript,
        messages,
        error="agent loop did not converge",
        usage=usage,
        turns=turns,
    )


def _final_turn(
    client: LLMLike,
    role: str,
    messages: list[dict[str, Any]],
    transcript: list[ToolInvocation],
    prompt: str,
    usage: TokenUsage,
    turns: int,
) -> AgentOutcome:
    """Ask for the answer with no tools offered; any tool call it makes is not run."""
    messages.append({"role": "user", "content": prompt})
    try:
        turns += 1
        response = client.complete(role, messages, tools=None)
    except GroundtruthError as exc:
        if is_transient(exc):
            raise
        return AgentOutcome(
            AgentStatus.FAILED, None, transcript, messages, error=str(exc), usage=usage, turns=turns
        )
    usage = usage + response.usage
    messages.append({"role": "assistant", "content": response.text})
    if not (response.text or "").strip():
        return AgentOutcome(
            AgentStatus.FAILED,
            None,
            transcript,
            messages,
            error="the search converged but the final answer was empty",
            usage=usage,
            turns=turns,
            converged=True,
        )
    return AgentOutcome(
        AgentStatus.COMPLETED,
        response.text,
        transcript,
        messages,
        usage=usage,
        turns=turns,
        converged=True,
    )


__all__ = ["AgentOutcome", "AgentStatus", "ToolInvocation", "ToolSet", "run_agent"]
