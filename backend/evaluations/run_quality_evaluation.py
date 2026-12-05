
import asyncio
import json
from pathlib import Path
from datetime import datetime, timezone

from backend.evaluations.quality_evaluator import evaluate_answer


RESULTS_FILE = Path(__file__).with_name("quality_results.json")


async def main():

    question = "What is cloud computing?"

    answer = """
    Cloud computing is the delivery of computing services
    such as servers, storage, databases and software
    over the internet. It allows users to access resources
    without owning physical infrastructure.
    """

    print("\nINTELLIROUTE AI - ANSWER QUALITY EVALUATION")
    print("=" * 50)

    evaluation = await evaluate_answer(question, answer)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "answer": answer,
        **evaluation
    }

    if RESULTS_FILE.exists():
        with open(RESULTS_FILE, "r", encoding="utf-8") as file:
            history = json.load(file)
    else:
        history = []

    history.append(record)

    with open(RESULTS_FILE, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=4)

    print(json.dumps(evaluation, indent=4))

    print("\nEvaluation saved successfully!")
    print(f"Total evaluations: {len(history)}")
    print(f"Saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
