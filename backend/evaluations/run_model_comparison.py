
import os
import json
import time
import asyncio
from pathlib import Path
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

from backend.evaluations.quality_evaluator import evaluate_answer

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

FAST_MODEL = "openai/gpt-oss-20b"
STRONG_MODEL = "openai/gpt-oss-120b"

# Rates configured in IntelliRoute AI, USD per million tokens.
MODEL_PRICING = {
    FAST_MODEL: {"input": 0.075, "output": 0.30},
    STRONG_MODEL: {"input": 0.15, "output": 0.60}
}

RESULTS_FILE = Path(__file__).with_name(
    "model_comparison_results.json"
)

TEST_PROMPTS = [
    "Explain cloud computing in simple words with three examples.",
    (
        "Design a scalable architecture for an online banking system. "
        "Explain the database design, security, load balancing, "
        "failure handling and scalability."
    )
]


async def call_model(client, model, prompt):

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2,
        "max_tokens": 1200
    }

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    start_time = time.perf_counter()

    response = await client.post(
        GROQ_API_URL,
        headers=headers,
        json=payload
    )

    latency = time.perf_counter() - start_time

    response.raise_for_status()

    result = response.json()

    choices = result.get("choices", [])

    if not choices:
        raise ValueError(f"No response returned by {model}")

    answer = choices[0]["message"]["content"]

    usage = result.get("usage", {})

    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    total_tokens = usage.get(
        "total_tokens",
        prompt_tokens + completion_tokens
    )

    rates = MODEL_PRICING[model]

    estimated_cost = (
        prompt_tokens * rates["input"]
        + completion_tokens * rates["output"]
    ) / 1_000_000

    return {
        "model": model,
        "answer": answer,
        "latency_seconds": round(latency, 3),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": round(estimated_cost, 10)
    }


async def main():

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. Check your .env file."
        )

    print("\nINTELLIROUTE AI - MODEL COMPARISON")
    print("=" * 60)

    comparison_results = []

    async with httpx.AsyncClient(timeout=120.0) as client:

        for index, prompt in enumerate(TEST_PROMPTS, start=1):

            print(f"\nTEST {index}")
            print("-" * 60)
            print("Prompt:", prompt)

            test_record = {
                "test_number": index,
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "prompt": prompt,
                "models": {}
            }

            for model in [FAST_MODEL, STRONG_MODEL]:

                print(f"\nRunning model: {model}")

                try:
                    result = await call_model(
                        client,
                        model,
                        prompt
                    )

                    print("Evaluating answer quality...")

                    quality = await evaluate_answer(
                        prompt,
                        result["answer"]
                    )

                    result["quality"] = quality

                    test_record["models"][model] = result

                    print(
                        "Latency:",
                        result["latency_seconds"],
                        "seconds"
                    )

                    print(
                        "Tokens:",
                        result["total_tokens"]
                    )

                    print(
                        "Estimated cost:",
                        f"${result['estimated_cost_usd']:.8f}"
                    )

                    print(
                        "Quality score:",
                        quality["overall_score"],
                        "/ 10"
                    )

                except Exception as error:

                    print(f"ERROR for {model}: {error}")

                    test_record["models"][model] = {
                        "error": str(error)
                    }

            comparison_results.append(test_record)

    if RESULTS_FILE.exists():

        with open(
            RESULTS_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            history = json.load(file)

        if not isinstance(history, list):
            history = []

    else:
        history = []

    history.extend(comparison_results)

    with open(
        RESULTS_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(history, file, indent=4)

    print("\n" + "=" * 60)
    print("MODEL COMPARISON SUMMARY")
    print("=" * 60)

    for record in comparison_results:

        print(f"\nTest {record['test_number']}")

        for model, result in record["models"].items():

            if "error" in result:
                print(model, "FAILED:", result["error"])
                continue

            print("\nModel:", model)
            print(
                "Latency:",
                result["latency_seconds"],
                "seconds"
            )
            print(
                "Tokens:",
                result["total_tokens"]
            )
            print(
                "Cost:",
                f"${result['estimated_cost_usd']:.8f}"
            )
            print(
                "Quality:",
                result["quality"]["overall_score"],
                "/ 10"
            )

    print("\nResults saved successfully!")
    print("File:", RESULTS_FILE)


if __name__ == "__main__":
    asyncio.run(main())
