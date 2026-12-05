COMPLEX_KEYWORDS = [
    "debug", "architecture", "algorithm", "optimize",
    "analyze", "analysis", "compare", "design a system",
    "write code", "programming", "database",
    "machine learning", "distributed", "step by step"
]


FAST_MODEL = "openai/gpt-oss-20b"
STRONG_MODEL = "openai/gpt-oss-120b"


def choose_model(prompt: str):
    """
    Select a model using simple prompt-complexity rules.
    This is a heuristic router, not an AI-based classifier.
    """

    normalized_prompt = prompt.lower()

    is_complex = (
        len(prompt) > 700
        or any(keyword in normalized_prompt for keyword in COMPLEX_KEYWORDS)
    )

    if is_complex:
        return {
            "model": STRONG_MODEL,
            "route": "strong",
            "reason": "Complexity keyword or long prompt detected"
        }

    return {
        "model": FAST_MODEL,
        "route": "fast",
        "reason": "Simple or short prompt detected"
    }
