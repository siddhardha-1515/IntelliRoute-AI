
import os
import time
import httpx

from dotenv import load_dotenv

from backend.router.decision import (
    choose_model,
    FAST_MODEL,
    STRONG_MODEL
)

from backend.app.logger import (
    initialize_database,
    log_request
)

from backend.app.cache import (
    get_cached_response,
    save_cached_response,
    record_cache_hit
)

from backend.agents.agent import run_agent


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_API_URL = (
    "https://api.groq.com/openai/v1/chat/completions"
)

OLLAMA_API_URL = (
    "http://localhost:11434/v1/chat/completions"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:3b"
)


# --------------------------------------------------
# MODEL PRICING
# --------------------------------------------------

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


# --------------------------------------------------
# COST CALCULATION
# --------------------------------------------------

def calculate_cost(model, usage):

    pricing = MODEL_PRICING.get(model)

    if pricing is None:
        return 0.0

    input_tokens = usage.get(
        "prompt_tokens", 0
    )

    output_tokens = usage.get(
        "completion_tokens", 0
    )

    input_cost = (
        input_tokens * pricing["input"] / 1_000_000
    )

    output_cost = (
        output_tokens * pricing["output"] / 1_000_000
    )

    return round(
        input_cost + output_cost,
        10
    )


# --------------------------------------------------
# PROVIDER SELECTION
# --------------------------------------------------

async def call_model(
    prompt,
    model,
    provider
):

    if provider == "ollama":

        api_url = OLLAMA_API_URL
        api_key = "ollama"
        selected_model = OLLAMA_MODEL

    elif provider == "groq":

        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is missing from .env"
            )

        api_url = GROQ_API_URL
        api_key = GROQ_API_KEY
        selected_model = model

    else:

        raise ValueError(
            f"Unknown AI provider: {provider}"
        )

    # Calculator and database tools enabled for both providers.
    # Web search enabled only for Groq.

    return await run_agent(
        prompt=prompt,
        model=selected_model,
        api_key=api_key,
        api_url=api_url,
        enable_tools=True
    )


# --------------------------------------------------
# MAIN RESPONSE GENERATOR
# --------------------------------------------------

async def generate_response(prompt):

    initialize_database()

    # Check response cache.
    try:

        cached_result = get_cached_response(prompt)

        if cached_result is not None:

            cached_result["cache_hit"] = True

            try:
                record_cache_hit()
            except Exception as error:
                print(
                    f"Cache statistics warning: {error}"
                )

            return cached_result

    except Exception as error:

        print(
            f"Cache read warning: {error}"
        )

    # Select model route.
    routing = choose_model(prompt)

    if routing["route"] == "fast":

        selected_provider = "ollama"
        primary_model = OLLAMA_MODEL

    else:

        selected_provider = "groq"
        primary_model = STRONG_MODEL

    start_time = time.perf_counter()

    fallback_used = False
    actual_provider = selected_provider

    # Primary request.
    try:

        result = await call_model(
            prompt,
            primary_model,
            selected_provider
        )

        actual_model = result.get(
            "model",
            primary_model
        )

    except (
        httpx.HTTPError,
        ValueError,
        RuntimeError
    ) as first_error:

        print(
            f"{selected_provider} failed: {first_error}"
        )

        fallback_used = True

        if selected_provider == "ollama":

            actual_provider = "groq"
            fallback_model = FAST_MODEL

        else:

            actual_provider = "ollama"
            fallback_model = OLLAMA_MODEL

        try:

            result = await call_model(
                prompt,
                fallback_model,
                actual_provider
            )

            actual_model = result.get(
                "model",
                fallback_model
            )

        except Exception:
            raise first_error

    # Calculate latency.
    latency = (
        time.perf_counter() - start_time
    )

    usage = result.get(
        "usage",
        {}
    )

    answer = result.get(
        "response",
        ""
    )

    if not answer:
        raise RuntimeError(
            "AI provider returned an empty response."
        )

    cost_usd = calculate_cost(
        actual_model,
        usage
    )

    response_data = {
        "response": answer,
        "model": actual_model,
        "provider": actual_provider,
        "requested_model": primary_model,
        "requested_provider": selected_provider,
        "route": routing["route"],
        "routing_reason": routing["reason"],
        "fallback_used": fallback_used,
        "cache_hit": False,
        "latency_seconds": round(latency, 3),
        "usage": usage,
        "estimated_cost_usd": cost_usd,
        "tools_used": result.get(
            "tools_used",
            []
        )
    }

    # Database logging.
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

        print(
            f"Logging warning: {error}"
        )

    # Response caching.
    try:

        save_cached_response(
            prompt,
            response_data
        )

    except Exception as error:

        print(
            f"Cache write warning: {error}"
        )

    return response_data
