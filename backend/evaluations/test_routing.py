import pytest
from backend.router.decision import choose_model, FAST_MODEL, STRONG_MODEL


@pytest.mark.parametrize(
    "prompt, expected_route, expected_model",
    [
        ("What is artificial intelligence?", "fast", FAST_MODEL),
        ("Explain cloud computing simply.", "fast", FAST_MODEL),
        ("Design a system for distributed banking.", "strong", STRONG_MODEL),
        ("Analyze this database architecture.", "strong", STRONG_MODEL),
        ("Write code for a machine learning algorithm.", "strong", STRONG_MODEL),
        ("Compare two system architectures step by step.", "strong", STRONG_MODEL),
    ]
)
def test_model_routing(prompt, expected_route, expected_model):
    result = choose_model(prompt)

    assert result["route"] == expected_route
    assert result["model"] == expected_model

def test_empty_prompt_routes_fast():
    result = choose_model("")
    assert result["route"] == "fast"


def test_long_prompt_routes_strong():
    prompt = "hello " * 120
    result = choose_model(prompt)
    assert result["route"] == "strong"


def test_case_insensitive_keyword():
    result = choose_model("Please DEBUG this application")
    assert result["route"] == "strong"
