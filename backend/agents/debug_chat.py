
import asyncio
import traceback

from backend.llm.provider import generate_response

async def main():
    try:
        print("Testing IntelliRoute AI chat...")

        result = await generate_response(
            "What is artificial intelligence? Explain in two sentences."
        )

        print("\nSUCCESS:")
        print(result)

    except Exception:
        print("\nERROR DETAILS:")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
