
import os
import time
import httpx
from dotenv import load_dotenv

from backend.router.decision import (
    choose_model,
    FAST_MODEL,
    STRONG_MODEL
)

from backend.app.logger import initialize_database, log_request

from backend.app.cache import (
    get_cached_response,
    save_cached_response,
    record_cache_hit
)

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


# Groq pricing in USD per 1 million tokens
MODEL_PRICING = {
    FAST_MODEL: {
        "input": 0.075,
        "output": 0.30
    },
    STRONG_MODEL: {
        "input": 0.15,
        "output": 0.60
    }
}


def calculate_cost(model, usage):

    pricing = MODEL_PRICING.get(model)

    if pricing is None:
        return 0.0

    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)

    input_cost = (
        input_tokens * pricing["input"] / 1_000_000
    )

    output_cost = (
        output_tokens * pricing["output"] / 1_000_000
    )

    return round(input_cost + output_cost, 10)


async def call_model(prompt: str, model: str):

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 500
    }

    async with httpx.AsyncClient(timeout=60.0) as client:

        response = await client.post(
            GROQ_API_URL,
            headers=headers,
            json=payload
        )

        response.raise_for_status()

        return response.json()


async def generate_response(prompt: str):

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. Check your .env file."
        )

    initialize_database()

    # 1. Check response cache
    try:

        cached_result = get_cached_response(prompt)

        if cached_result is not None:

            cached_result["cache_hit"] = True

            try:
                record_cache_hit()
            except Exception as error:
                print(f"Cache statistics warning: {error}")

            return cached_result

    except Exception as error:
        print(f"Cache read warning: {error}")

    # 2. Select model
    routing = choose_model(prompt)

    selected_model = routing["model"]

    start_time = time.perf_counter()

    # 3. Call selected model with fallback
    try:

        result = await call_model(prompt, selected_model)

        fallback_used = False
        actual_model = selected_model

    except (httpx.HTTPStatusError, httpx.RequestError) as first_error:

        fallback_model = (
            FAST_MODEL
            if selected_model == STRONG_MODEL
            else STRONG_MODEL
        )

        try:

            result = await call_model(prompt, fallback_model)

            fallback_used = True
            actual_model = fallback_model

        except (httpx.HTTPStatusError, httpx.RequestError):
            raise first_error

    latency = time.perf_counter() - start_time

    usage = result.get("usage", {})

    # 4. Calculate estimated API cost
    cost_usd = calculate_cost(actual_model, usage)

    # 5. Prepare response
    response_data = {
        "response": result["choices"][0]["message"]["content"],
        "model": result.get("model", actual_model),
        "requested_model": selected_model,
        "route": routing["route"],
        "routing_reason": routing["reason"],
        "fallback_used": fallback_used,
        "cache_hit": False,
        "latency_seconds": round(latency, 3),
        "usage": usage,
        "estimated_cost_usd": cost_usd
    }

    # 6. Save request metrics
    try:

        log_request(
            model=actual_model,
            route=routing["route"],
            fallback_used=fallback_used,
            usage=usage,
            latency_seconds=latency,
            cost_usd=cost_usd
        )

    except Exception as error:
        print(f"Logging warning: {error}")

    # 7. Save response in cache
    try:
        save_cached_response(prompt, response_data)

    except Exception as error:
        print(f"Cache write warning: {error}")

    return response_data
