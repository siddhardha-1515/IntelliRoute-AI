
import json
import time
import httpx

from backend.agents.tools import (
    calculate,
    get_recent_requests,
    get_request_statistics,
    web_search,
)

from backend.app.logger import log_tool_execution


# ==========================================
# AVAILABLE AI AGENT TOOLS
# ==========================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Perform accurate mathematical calculations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Mathematical expression."
                    }
                },
                "required": ["expression"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_requests",
            "description": "Retrieve recent IntelliRoute AI API requests.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent requests."
                    }
                },
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_request_statistics",
            "description": "Retrieve API usage statistics.",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the internet for current information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query."
                    }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    }
]


# ==========================================
# TOOL EXECUTION
# ==========================================

def execute_tool(tool_name, arguments):

    if tool_name == "calculate":
        return calculate(**arguments)

    elif tool_name == "get_recent_requests":
        return get_recent_requests(**arguments)

    elif tool_name == "get_request_statistics":
        return get_request_statistics()

    elif tool_name == "web_search":
        return web_search(**arguments)

    return {
        "error": f"Unknown tool: {tool_name}"
    }


# ==========================================
# AI AGENT
# ==========================================

async def run_agent(
    prompt,
    model,
    api_key,
    api_url,
    enable_tools=True
):

    system_prompt = """
You are IntelliRoute AI, an intelligent AI assistant.

Answer questions clearly and accurately.

TOOL RULES:

1. For mathematical calculations, ALWAYS use calculate.
2. For IntelliRoute request history, use get_recent_requests.
3. For IntelliRoute usage statistics, use get_request_statistics.
4. Use web_search for current information when required.
5. Do not invent tool results.
6. Do not claim a tool was used unless it was actually executed.
7. Explain results clearly.
8. Answer ordinary questions directly without unnecessary tools.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    headers = {
        "Content-Type": "application/json"
    }

    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 4000
    }

    if enable_tools:
        payload["tools"] = TOOLS
        payload["tool_choice"] = "auto"

    total_usage = {
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0
    }

    tools_used = []

    async with httpx.AsyncClient(timeout=120.0) as client:

        for _ in range(5):

            response = await client.post(
                api_url,
                headers=headers,
                json=payload
            )

            response.raise_for_status()

            data = response.json()

            usage = data.get("usage", {})

            total_usage["prompt_tokens"] += usage.get(
                "prompt_tokens", 0
            )

            total_usage["completion_tokens"] += usage.get(
                "completion_tokens", 0
            )

            total_usage["total_tokens"] += usage.get(
                "total_tokens", 0
            )

            message = data["choices"][0]["message"]

            tool_calls = message.get("tool_calls", [])

            if not tool_calls:

                return {
                    "response": message.get("content") or "",
                    "model": model,
                    "usage": total_usage,
                    "tools_used": tools_used
                }

            messages.append(message)

            for tool_call in tool_calls:

                function = tool_call["function"]

                tool_name = function["name"]

                arguments = json.loads(
                    function.get("arguments", "{}")
                )

                start_time = time.perf_counter()

                try:

                    result = execute_tool(
                        tool_name,
                        arguments
                    )

                    latency = time.perf_counter() - start_time

                    log_tool_execution(
                        tool_name=tool_name,
                        status="success",
                        latency_seconds=latency
                    )

                    tools_used.append(tool_name)

                except Exception as error:

                    latency = time.perf_counter() - start_time

                    log_tool_execution(
                        tool_name=tool_name,
                        status="failed",
                        latency_seconds=latency,
                        error=str(error)
                    )

                    result = {
                        "error": str(error)
                    }

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(
                        result,
                        default=str
                    )
                })

            payload["messages"] = messages

    raise RuntimeError(
        "Agent reached the maximum number of tool-calling rounds."
    )
