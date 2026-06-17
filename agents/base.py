"""Base agent class with Gemini integration and tool support."""

from __future__ import annotations

import json
import os
from typing import Any, Callable, Coroutine

from google import genai
from google.genai import types
from rich.console import Console

console = Console()

# Type alias for async tool functions
ToolFn = Callable[..., Coroutine[Any, Any, str]]


class BaseAgent:
    """Foundation for all research agents.

    Provides:
    - Gemini client management
    - Tool registration and calling
    - Structured JSON output parsing
    - Verbose logging
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        model: str | None = None,
        tools: list[ToolFn] | None = None,
        temperature: float = 0.4,
        verbose: bool = False,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-2.5-pro")
        self.temperature = temperature
        self.verbose = verbose

        self._tools: dict[str, ToolFn] = {}
        self._tool_schemas: list[dict[str, Any]] = []
        self._client: genai.Client | None = None

        if tools:
            for t in tools:
                self.register_tool(t)

    # ------------------------------------------------------------------
    # Client
    # ------------------------------------------------------------------

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            api_key = os.environ.get("GOOGLE_API_KEY", "")
            if not api_key:
                raise RuntimeError("GOOGLE_API_KEY is not set.")
            self._client = genai.Client(api_key=api_key)
        return self._client

    # ------------------------------------------------------------------
    # Tool registration
    # ------------------------------------------------------------------

    def register_tool(
        self,
        func: ToolFn,
        *,
        name: str | None = None,
        description: str = "",
        parameters: dict[str, Any] | None = None,
    ) -> None:
        """Register an async function as a callable tool."""
        tool_name = name or func.__name__
        self._tools[tool_name] = func

        # Build a minimal function-declaration dict for Gemini
        schema = parameters or {}
        if not schema and hasattr(func, "__annotations__"):
            # Auto-build from type hints (best-effort)
            props: dict[str, Any] = {}
            required: list[str] = []
            for param_name, param_type in func.__annotations__.items():
                if param_name == "return":
                    continue
                json_type = "string"  # default
                if param_type is int:
                    json_type = "integer"
                elif param_type is float:
                    json_type = "number"
                elif param_type is bool:
                    json_type = "boolean"
                props[param_name] = {"type": json_type}
                required.append(param_name)
            schema = {
                "type": "object",
                "properties": props,
                "required": required,
            }

        self._tool_schemas.append({
            "name": tool_name,
            "description": description
            or (func.__doc__ or "").strip().split("\n")[0],
            "parameters": schema,
        })

    # ------------------------------------------------------------------
    # LLM call
    # ------------------------------------------------------------------

    async def generate(
        self,
        prompt: str,
        *,
        response_mime_type: str | None = None,
        max_output_tokens: int = 65536,
    ) -> str:
        """Send a prompt to Gemini and return the text response.

        Handles tool-use loops automatically.
        """
        config = types.GenerateContentConfig(
            temperature=self.temperature,
            system_instruction=self.system_prompt,
            max_output_tokens=max_output_tokens,
        )

        if response_mime_type:
            config.response_mime_type = response_mime_type

        if self._tool_schemas:
            config.tools = [
                types.Tool(
                    function_declarations=[
                        types.FunctionDeclaration(**schema)
                        for schema in self._tool_schemas
                    ]
                )
            ]

        contents = [types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)],
        )]

        # Tool-use loop — keep calling tools until the model produces text
        for _ in range(10):  # safety limit
            resp = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=config,
            )

            if not resp.candidates:
                return ""

            candidate = resp.candidates[0]
            parts = candidate.content.parts if candidate.content else []

            # Collect any function calls
            function_calls = [
                p.function_call for p in parts if p.function_call
            ]

            if not function_calls:
                # No tool calls — return the text
                text_parts = [p.text for p in parts if p.text]
                return "\n".join(text_parts)

            # Execute tool calls and feed results back
            tool_parts: list[types.Part] = []
            for fc in function_calls:
                if self.verbose:
                    console.print(
                        f"  [dim]🔧 {self.name} calls tool: "
                        f"{fc.name}({dict(fc.args)})[/dim]"
                    )
                result = await self._call_tool(fc.name, dict(fc.args))
                tool_parts.append(
                    types.Part.from_function_response(
                        name=fc.name,
                        response={"result": result},
                    )
                )

            # Append model + tool response to conversation
            contents.append(candidate.content)
            contents.append(types.Content(role="user", parts=tool_parts))

        return "(Tool loop exceeded safety limit)"

    # ------------------------------------------------------------------
    # Tool execution
    # ------------------------------------------------------------------

    async def _call_tool(self, name: str, args: dict[str, Any]) -> str:
        func = self._tools.get(name)
        if func is None:
            return f"Error: unknown tool '{name}'"
        try:
            return await func(**args)
        except Exception as exc:
            return f"Error calling {name}: {exc}"

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def log(self, message: str) -> None:
        if self.verbose:
            console.print(f"[bold cyan][{self.name}][/bold cyan] {message}")
