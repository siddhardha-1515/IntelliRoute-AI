
import os
import json
import re

import httpx
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

JUDGE_MODEL = "openai/gpt-oss-20b"


async def evaluate_answer(prompt: str, answer: str):

    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Check your .env file.")

    evaluation_prompt = f"""
You are an impartial AI answer evaluator.

Evaluate the answer based on the user's question.

USER QUESTION:
{prompt}

AI ANSWER:
{answer}

Give each category a score from 0 to 10:

1. relevance
2. completeness
3. clarity

Return a JSON object with exactly these fields:
- relevance
- completeness
- clarity
- overall_score
- feedback

The overall_score must be the average of the three category scores.
Do not give scores above 10 or below 0.
"""

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": JUDGE_MODEL,
        "messages": [
            {
                "role": "user",
                "content": evaluation_prompt
            }
        ],
        "temperature": 0,
        "max_tokens": 1200,
        "reasoning_effort": "low",
        "response_format": {
            "type": "json_object"
        }
    }

    async with httpx.AsyncClient(timeout=60.0) as client:

        response = await client.post(
            GROQ_API_URL,
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        result = response.json()

    # Check API response structure
    choices = result.get("choices", [])

    if not choices:
        raise ValueError(
            f"AI Judge returned no choices. API response: {result}"
        )

    choice = choices[0]
    message = choice.get("message", {})
    judge_output = message.get("content")

    # Diagnostics if the model returns empty content
    if not judge_output or not judge_output.strip():

        print("\nDEBUG - AI JUDGE RESPONSE:")
        print("Finish reason:", choice.get("finish_reason"))
        print("Usage:", result.get("usage"))
        print("Message fields:", list(message.keys()))

        raise ValueError(
            "AI Judge returned empty content. "
            "Check the debug information above."
        )

    # Extract JSON
    cleaned_output = judge_output.strip()

    cleaned_output = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned_output,
        flags=re.IGNORECASE
    )

    cleaned_output = re.sub(
        r"\s*```$",
        "",
        cleaned_output
    )

    match = re.search(
        r"\{[\s\S]*\}",
        cleaned_output
    )

    if not match:
        raise ValueError(
            f"AI Judge did not return JSON. Response: {judge_output}"
        )

    try:
        evaluation = json.loads(match.group())
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON returned by AI Judge: {error}"
        ) from error

    # Validate scores
    score_fields = [
        "relevance",
        "completeness",
        "clarity"
    ]

    for field in score_fields:

        value = evaluation.get(field)

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not 0 <= value <= 10
        ):
            raise ValueError(f"Invalid score: {field}")

    if not isinstance(evaluation.get("feedback"), str):
        raise ValueError("Invalid evaluation feedback.")

    # Calculate overall score ourselves
    evaluation["overall_score"] = round(
        sum(evaluation[field] for field in score_fields) / 3,
        2
    )

    return evaluation
