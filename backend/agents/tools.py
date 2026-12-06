
import ast
import operator
import os
import sqlite3
import httpx

from backend.app.logger import DB_PATH


# ==========================================
# 1. CALCULATOR TOOL
# ==========================================

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculate(expression: str):
    if len(expression) > 100:
        raise ValueError("Expression is too long.")

    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value

        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left = evaluate(node.left)
            right = evaluate(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent is too large.")

            result = OPERATORS[type(node.op)](left, right)

            if abs(result) > 1e100:
                raise ValueError("Result is too large.")

            return result

        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))

        raise ValueError("Unsupported mathematical expression.")

    try:
        tree = ast.parse(expression, mode="eval")
        result = evaluate(tree.body)

        return {
            "expression": expression,
            "result": result
        }

    except (SyntaxError, ZeroDivisionError, OverflowError) as error:
        raise ValueError(f"Invalid calculation: {error}") from error


# ==========================================
# 2. RECENT API REQUESTS TOOL
# ==========================================

def get_recent_requests(limit: int = 5):
    limit = max(1, min(int(limit), 10))

    with sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True
    ) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT
                timestamp,
                model,
                route,
                fallback_used,
                total_tokens,
                latency_seconds,
                cost_usd
            FROM request_logs
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# 3. REQUEST STATISTICS TOOL
# ==========================================

def get_request_statistics():
    with sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True
    ) as connection:

        row = connection.execute("""
            SELECT
                COUNT(*) AS total_requests,
                COALESCE(AVG(latency_seconds), 0) AS average_latency,
                COALESCE(SUM(total_tokens), 0) AS total_tokens,
                COALESCE(SUM(fallback_used), 0) AS fallback_count,
                COALESCE(SUM(cost_usd), 0) AS total_cost
            FROM request_logs
        """).fetchone()

        return {
            "total_requests": row[0],
            "average_latency": round(row[1], 3),
            "total_tokens": row[2],
            "fallback_count": row[3],
            "total_cost_usd": round(row[4], 10)
        }


# ==========================================
# 4. TAVILY WEB SEARCH TOOL
# ==========================================

def web_search(query: str):
    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        raise ValueError("TAVILY_API_KEY is missing from .env")

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if len(query) > 500:
        raise ValueError("Search query is too long.")

    response = httpx.post(
        "https://api.tavily.com/search",
        json={
            "api_key": api_key,
            "query": query.strip(),
            "search_depth": "basic",
            "max_results": 5,
            "include_answer": True
        },
        timeout=30.0
    )

    response.raise_for_status()

    data = response.json()

    return {
        "query": query,
        "answer": data.get("answer", ""),
        "results": [
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", "")
            }
            for item in data.get("results", [])
        ]
    }
