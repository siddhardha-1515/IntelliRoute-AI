
import json
from pathlib import Path

from backend.router.decision import choose_model


TEST_CASES = [
    ("Simple AI prompt", "What is artificial intelligence?", "fast"),
    ("Simple cloud prompt", "Explain cloud computing simply.", "fast"),
    ("Distributed banking system", "Design a distributed banking system.", "strong"),
    ("Database architecture", "Analyze database architecture.", "strong"),
    ("Machine learning algorithm", "Write code for a machine learning algorithm.", "strong"),
    ("System architecture comparison", "Compare system architectures step by step.", "strong"),
    ("Empty prompt", "", "fast"),
    ("Long prompt", "hello " * 120, "strong"),
    ("Case-insensitive keyword", "Please DEBUG this application.", "strong"),
]


def run_evaluation():

    results = []
    passed = 0
    failed = 0

    print("\nINTELLIROUTE AI - ROUTING EVALUATION")
    print("=" * 55)

    for index, (test_name, prompt, expected_route) in enumerate(
        TEST_CASES, start=1
    ):

        routing = choose_model(prompt)
        actual_route = routing["route"]

        success = actual_route == expected_route
        status = "PASS" if success else "FAIL"

        if success:
            passed += 1
        else:
            failed += 1

        results.append({
            "test": test_name,
            "expected": expected_route,
            "actual": actual_route,
            "status": status
        })

        print(f"\nTest {index}: {status}")
        print(f"Name:     {test_name}")
        print(f"Expected: {expected_route}")
        print(f"Actual:   {actual_route}")
        print(f"Model:    {routing['model']}")

    total = len(TEST_CASES)

    accuracy = (
        (passed / total) * 100
        if total > 0
        else 0
    )

    report = {
        "total_tests": total,
        "passed": passed,
        "failed": failed,
        "accuracy": round(accuracy, 2),
        "results": results
    }

    # Automatically save the evaluation report
    report_path = Path(__file__).resolve().parent / "evaluation_results.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 55)
    print(f"Total tests: {total}")
    print(f"Passed:      {passed}")
    print(f"Failed:      {failed}")
    print(f"Pass rate:   {accuracy:.2f}%")
    print("=" * 55)

    print(f"\nEvaluation report saved to: {report_path}")


if __name__ == "__main__":
    run_evaluation()
