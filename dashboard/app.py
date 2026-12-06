
import streamlit as st
import sqlite3
import json
from pathlib import Path

# ==========================================
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="IntelliRoute AI",
    page_icon="🚀",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "intelliroute.db"
EVALUATIONS_DIR = BASE_DIR / "backend" / "evaluations"

ROUTING_RESULTS_FILE = EVALUATIONS_DIR / "evaluation_results.json"
QUALITY_RESULTS_FILE = EVALUATIONS_DIR / "quality_results.json"
COMPARISON_FILE = EVALUATIONS_DIR / "model_comparison_results.json"

FAST_MODEL = "openai/gpt-oss-20b"
STRONG_MODEL = "openai/gpt-oss-120b"


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

def get_database_data():

    if not DB_PATH.exists():
        return [], 0, 0

    try:
        with sqlite3.connect(DB_PATH) as connection:

            connection.row_factory = sqlite3.Row
            cursor = connection.cursor()

            cursor.execute(
                "SELECT * FROM request_logs ORDER BY id DESC"
            )

            requests = [
                dict(row) for row in cursor.fetchall()
            ]

            cache_entries = 0
            cache_hits = 0

            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table'
                AND name='response_cache'
            """)

            if cursor.fetchone():
                cursor.execute(
                    "SELECT COUNT(*) FROM response_cache"
                )
                cache_entries = cursor.fetchone()[0]

            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table'
                AND name='cache_stats'
            """)

            if cursor.fetchone():
                cursor.execute(
                    "SELECT total_hits FROM cache_stats WHERE id=1"
                )

                result = cursor.fetchone()

                if result:
                    cache_hits = result[0]

            return requests, cache_entries, cache_hits

    except sqlite3.Error as error:
        st.error(f"Database error: {error}")
        return [], 0, 0


def get_tool_execution_data():

    if not DB_PATH.exists():
        return []

    try:
        with sqlite3.connect(DB_PATH) as connection:

            connection.row_factory = sqlite3.Row
            cursor = connection.cursor()

            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table'
                AND name='tool_execution_logs'
            """)

            if not cursor.fetchone():
                return []

            cursor.execute("""
                SELECT *
                FROM tool_execution_logs
                ORDER BY id DESC
            """)

            return [
                dict(row) for row in cursor.fetchall()
            ]

    except sqlite3.Error as error:
        st.error(f"Tool execution database error: {error}")
        return []


def load_json_file(file_path):

    if not file_path.exists():
        return None

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)

    except (json.JSONDecodeError, OSError) as error:
        st.warning(f"Could not read {file_path.name}: {error}")
        return None


def average(values):
    return sum(values) / len(values) if values else None


def find_test_list(data):

    if isinstance(data, list):
        return data

    if isinstance(data, dict):

        for key in [
            "results",
            "test_results",
            "tests",
            "evaluations"
        ]:

            if isinstance(data.get(key), list):
                return data[key]

    return []


# ==========================================
# HEADER
# ==========================================

st.title("🚀 IntelliRoute AI")

st.subheader("LLMOps Monitoring Dashboard")

st.write(
    "Monitor API performance, model routing, caching, "
    "LLM costs, evaluation results, agent executions "
    "and model quality."
)

st.divider()


# ==========================================
# LOAD DATABASE
# ==========================================

requests, cache_entries, cache_hits = get_database_data()

tool_executions = get_tool_execution_data()

total_requests = len(requests)

total_tokens = sum(
    row.get("total_tokens") or 0
    for row in requests
)

total_latency = sum(
    row.get("latency_seconds") or 0
    for row in requests
)

average_latency = (
    total_latency / total_requests
    if total_requests else 0
)

fast_requests = sum(
    1 for row in requests
    if row.get("route") == "fast"
)

strong_requests = sum(
    1 for row in requests
    if row.get("route") == "strong"
)

fallback_count = sum(
    row.get("fallback_used") or 0
    for row in requests
)

total_cost = sum(
    row.get("cost_usd") or 0
    for row in requests
)

requests_with_cost = sum(
    1 for row in requests
    if (row.get("cost_usd") or 0) > 0
)

average_cost = (
    total_cost / requests_with_cost
    if requests_with_cost else 0
)


# ==========================================
# 1. API PERFORMANCE
# ==========================================

st.header("📊 API Performance")

col1, col2, col3 = st.columns(3)

col1.metric("Total Requests", total_requests)

col2.metric(
    "Average Latency",
    f"{average_latency:.2f} sec"
)

col3.metric("Total Tokens", f"{total_tokens:,}")

col4, col5, col6 = st.columns(3)

col4.metric("Fast Route", fast_requests)
col5.metric("Strong Route", strong_requests)
col6.metric("Fallback Count", fallback_count)


# ==========================================
# 2. MODEL ROUTING
# ==========================================

st.divider()

st.header("🔀 Model Routing")

route_col1, route_col2 = st.columns(2)

route_col1.metric("Fast model requests", fast_requests)
route_col2.metric("Strong model requests", strong_requests)

if total_requests:

    st.write("**Routing Distribution**")

    routing_col1, routing_col2 = st.columns(2)

    routing_col1.metric(
        "Fast Route Share",
        f"{fast_requests / total_requests * 100:.1f}%"
    )

    routing_col2.metric(
        "Strong Route Share",
        f"{strong_requests / total_requests * 100:.1f}%"
    )

else:
    st.info("No routing data available yet.")


# ==========================================
# 3. RESPONSE CACHE
# ==========================================

st.divider()

st.header("⚡ Response Cache")

cache_col1, cache_col2 = st.columns(2)

cache_col1.metric("Stored Cache Entries", cache_entries)
cache_col2.metric("Total Cache Hits", cache_hits)


# ==========================================
# 4. LLM COST TRACKING
# ==========================================

st.divider()

st.header("💰 LLM Cost Tracking")

cost_col1, cost_col2, cost_col3 = st.columns(3)

cost_col1.metric(
    "Total Estimated Cost",
    f"${total_cost:.8f}"
)

cost_col2.metric(
    "Average Cost / Request",
    f"${average_cost:.8f}"
)

cost_col3.metric(
    "Requests with Cost Data",
    requests_with_cost
)

st.caption(
    "Costs are estimates based on configured model token rates. "
    "Historical requests recorded before cost tracking may show $0."
)

st.subheader("Individual Request Costs")

if requests:

    for row in requests:

        request_id = row.get("id", "Unknown")
        cost = row.get("cost_usd") or 0

        with st.expander(
            f"Request #{request_id} - ${cost:.8f}"
        ):

            st.write("**Model:**", row.get("model", "Unknown"))

            st.write(
                "Prompt tokens:",
                row.get("prompt_tokens", 0)
            )

            st.write(
                "Completion tokens:",
                row.get("completion_tokens", 0)
            )

            st.write(
                "Total tokens:",
                row.get("total_tokens", 0)
            )

            st.write(f"Estimated cost: ${cost:.8f}")

else:
    st.info("No request cost records available.")


# ==========================================
# 5. RECENT API REQUESTS
# ==========================================

st.divider()

st.header("📝 Recent API Requests")

if requests:

    for row in requests[:10]:

        request_id = row.get("id", "Unknown")
        route = row.get("route", "Unknown")
        model = row.get("model", "Unknown")

        with st.expander(
            f"Request #{request_id} - {route}"
        ):

            st.write("**Model:**", model)

            st.write(
                "Latency:",
                f"{row.get('latency_seconds') or 0:.3f} sec"
            )

            st.write(
                "Tokens:",
                row.get("total_tokens", 0)
            )

            st.write(
                "Fallback used:",
                bool(row.get("fallback_used", 0))
            )

            st.write(
                "Estimated cost:",
                f"${(row.get('cost_usd') or 0):.8f}"
            )

else:
    st.info("No API requests recorded yet.")


# ==========================================
# 6. ROUTING EVALUATION REPORT
# ==========================================

st.divider()

st.header("🧪 Agent Evaluation Report")

routing_data = load_json_file(ROUTING_RESULTS_FILE)

if routing_data is not None:

    test_results = find_test_list(routing_data)

    if test_results:

        total_tests = len(test_results)
        passed = 0

        for item in test_results:

            status = str(
                item.get(
                    "status",
                    item.get("result", "")
                )
            ).upper()

            if (
                status in ["PASS", "PASSED", "TRUE"]
                or item.get("passed") is True
            ):
                passed += 1

        failed = total_tests - passed

        accuracy = (
            passed / total_tests * 100
            if total_tests else 0
        )

        eval_col1, eval_col2, eval_col3, eval_col4 = (
            st.columns(4)
        )

        eval_col1.metric("Total Tests", total_tests)
        eval_col2.metric("Passed", passed)
        eval_col3.metric("Failed", failed)

        eval_col4.metric(
            "Routing Accuracy",
            f"{accuracy:.2f}%"
        )

        st.subheader("Evaluation Test Results")

        for index, item in enumerate(test_results, start=1):

            status = str(
                item.get(
                    "status",
                    item.get("result", "UNKNOWN")
                )
            ).upper()

            if item.get("passed") is True:
                status = "PASS"

            name = item.get(
                "name",
                item.get("test_name", f"Test {index}")
            )

            expected = item.get(
                "expected",
                item.get("expected_route", "Not available")
            )

            actual = item.get(
                "actual",
                item.get("actual_route", "Not available")
            )

            with st.expander(
                f"Test {index} - {status}"
            ):

                st.write("**Test Name:**", name)
                st.write("**Expected Route:**", expected)
                st.write("**Actual Route:**", actual)
                st.write("**Status:**", status)

    else:
        st.info("No evaluation test results available.")

else:
    st.info(
        "No routing evaluation results found. "
        "Run the routing evaluation first."
    )


# ==========================================
# 7. AI ANSWER QUALITY EVALUATION
# ==========================================

st.divider()

st.header("🧠 AI Answer Quality Evaluation")

quality_history = load_json_file(QUALITY_RESULTS_FILE)

if isinstance(quality_history, list) and quality_history:

    valid_history = [

        item for item in quality_history

        if all(

            isinstance(item.get(field), (int, float))

            and not isinstance(item.get(field), bool)

            and 0 <= item[field] <= 10

            for field in [
                "relevance",
                "completeness",
                "clarity",
                "overall_score"
            ]
        )
    ]

    if valid_history:

        total_evaluations = len(valid_history)

        avg_relevance = average([
            item["relevance"]
            for item in valid_history
        ])

        avg_completeness = average([
            item["completeness"]
            for item in valid_history
        ])

        avg_clarity = average([
            item["clarity"]
            for item in valid_history
        ])

        avg_overall = average([
            item["overall_score"]
            for item in valid_history
        ])

        st.subheader("📊 Answer Quality Metrics")

        quality_col1, quality_col2, quality_col3, quality_col4 = (
            st.columns(4)
        )

        quality_col1.metric(
            "Overall Quality",
            f"{avg_overall:.2f}/10"
        )

        quality_col2.metric(
            "Relevance",
            f"{avg_relevance:.2f}/10"
        )

        quality_col3.metric(
            "Completeness",
            f"{avg_completeness:.2f}/10"
        )

        quality_col4.metric(
            "Clarity",
            f"{avg_clarity:.2f}/10"
        )

        st.metric(
            "Total Answer Evaluations",
            total_evaluations
        )

        st.subheader("📝 Evaluation History")

        for index, item in enumerate(
            reversed(valid_history),
            start=1
        ):

            evaluation_number = (
                total_evaluations - index + 1
            )

            with st.expander(
                f"Evaluation #{evaluation_number} "
                f"- Score: {item['overall_score']}/10"
            ):

                st.write("**Question:**")
                st.write(item.get("question", "Not available"))

                st.write("**AI Answer:**")
                st.write(item.get("answer", "Not available"))

                st.write("**Judge Feedback:**")
                st.write(item.get("feedback", "Not available"))

                st.write(
                    f"Relevance: {item['relevance']}/10"
                )

                st.write(
                    f"Completeness: {item['completeness']}/10"
                )

                st.write(
                    f"Clarity: {item['clarity']}/10"
                )

                st.caption(
                    f"Timestamp: "
                    f"{item.get('timestamp', 'Not available')}"
                )

    else:
        st.info("No valid answer evaluations found.")

else:
    st.info(
        "No quality evaluation results found. "
        "Run the AI Judge evaluation first."
    )


# ==========================================
# 8. FAST VS STRONG MODEL COMPARISON
# ==========================================

st.divider()

st.header("⚖️ Fast vs Strong Model Comparison")

comparison_history = load_json_file(COMPARISON_FILE)

if isinstance(comparison_history, list) and comparison_history:

    model_data = {
        FAST_MODEL: [],
        STRONG_MODEL: []
    }

    for test in comparison_history:

        models = test.get("models", {})

        for model_name in model_data:

            result = models.get(model_name, {})

            if (
                isinstance(result, dict)
                and "error" not in result
                and isinstance(result.get("quality"), dict)
            ):
                model_data[model_name].append(result)

    fast_results = model_data[FAST_MODEL]
    strong_results = model_data[STRONG_MODEL]

    fast_latency = average([
        item.get("latency_seconds", 0)
        for item in fast_results
    ])

    strong_latency = average([
        item.get("latency_seconds", 0)
        for item in strong_results
    ])

    fast_quality = average([
        item["quality"].get("overall_score", 0)
        for item in fast_results
    ])

    strong_quality = average([
        item["quality"].get("overall_score", 0)
        for item in strong_results
    ])

    fast_cost = average([
        item.get("estimated_cost_usd", 0)
        for item in fast_results
    ])

    strong_cost = average([
        item.get("estimated_cost_usd", 0)
        for item in strong_results
    ])

    fast_tokens = average([
        item.get("total_tokens", 0)
        for item in fast_results
    ])

    strong_tokens = average([
        item.get("total_tokens", 0)
        for item in strong_results
    ])

    st.subheader("📊 Model Performance Comparison")

    comparison_col1, comparison_col2 = st.columns(2)

    with comparison_col1:

        st.markdown("### ⚡ Fast Model")

        st.caption(FAST_MODEL)

        st.metric(
            "Average Latency",
            f"{fast_latency:.3f} sec"
            if fast_latency is not None else "N/A"
        )

        st.metric(
            "Average Quality",
            f"{fast_quality:.2f}/10"
            if fast_quality is not None else "N/A"
        )

        st.metric(
            "Average Cost",
            f"${fast_cost:.8f}"
            if fast_cost is not None else "N/A"
        )

        st.metric(
            "Average Tokens",
            f"{fast_tokens:.0f}"
            if fast_tokens is not None else "N/A"
        )

        st.metric("Successful Tests", len(fast_results))

    with comparison_col2:

        st.markdown("### 🧠 Strong Model")

        st.caption(STRONG_MODEL)

        st.metric(
            "Average Latency",
            f"{strong_latency:.3f} sec"
            if strong_latency is not None else "N/A"
        )

        st.metric(
            "Average Quality",
            f"{strong_quality:.2f}/10"
            if strong_quality is not None else "N/A"
        )

        st.metric(
            "Average Cost",
            f"${strong_cost:.8f}"
            if strong_cost is not None else "N/A"
        )

        st.metric(
            "Average Tokens",
            f"{strong_tokens:.0f}"
            if strong_tokens is not None else "N/A"
        )

        st.metric("Successful Tests", len(strong_results))

    st.subheader("🏆 Comparison Insights")

    if fast_quality is not None and strong_quality is not None:

        st.write(
            f"**Quality difference:** "
            f"{strong_quality - fast_quality:+.2f} points "
            "(Strong minus Fast)"
        )

    if fast_latency is not None and strong_latency is not None:

        st.write(
            f"**Latency difference:** "
            f"{strong_latency - fast_latency:+.3f} seconds "
            "(Strong minus Fast)"
        )

    if fast_cost is not None and strong_cost is not None:

        st.write(
            f"**Cost difference:** "
            f"${strong_cost - fast_cost:.8f} per test on average "
            "(Strong minus Fast)"
        )

    st.subheader("📝 Individual Test Results")

    for test in reversed(comparison_history):

        test_number = test.get("test_number", "Unknown")

        with st.expander(
            f"Comparison Test #{test_number}"
        ):

            st.write("**Prompt:**")
            st.write(test.get("prompt", "Not available"))

            for model_name in [FAST_MODEL, STRONG_MODEL]:

                result = test.get(
                    "models", {}
                ).get(model_name, {})

                st.markdown(f"**{model_name}**")

                if not result:
                    st.warning("No result available.")
                    continue

                if "error" in result:
                    st.error(result["error"])
                    continue

                st.write(
                    "Latency:",
                    f"{result.get('latency_seconds', 0):.3f} sec"
                )

                st.write(
                    "Tokens:",
                    result.get("total_tokens", 0)
                )

                st.write(
                    "Estimated Cost:",
                    f"${result.get('estimated_cost_usd', 0):.8f}"
                )

                quality = result.get("quality", {})

                st.write(
                    "Quality:",
                    f"{quality.get('overall_score', 0):.2f}/10"
                )

                st.write(
                    "Judge Feedback:",
                    quality.get("feedback", "Not available")
                )

                st.divider()

else:
    st.info(
        "No model comparison results found. "
        "Run the model comparison evaluation first."
    )


# ==========================================
# 9. AGENT EXECUTION MONITORING
# ==========================================

st.divider()

st.header("🤖 Agent Execution Monitoring")

st.write(
    "Monitor AI agent tool calls, execution status, "
    "errors and execution time."
)

if tool_executions:

    total_tool_executions = len(tool_executions)

    successful_executions = sum(
        1 for item in tool_executions
        if item.get("status") == "success"
    )

    failed_executions = sum(
        1 for item in tool_executions
        if item.get("status") == "failed"
    )

    average_tool_latency = average([
        item.get("latency_seconds") or 0
        for item in tool_executions
    ])

    success_rate = (
        successful_executions / total_tool_executions * 100
    )

    # Summary metrics

    st.subheader("📊 Agent Execution Statistics")

    agent_col1, agent_col2, agent_col3, agent_col4 = (
        st.columns(4)
    )

    agent_col1.metric(
        "Total Tool Executions",
        total_tool_executions
    )

    agent_col2.metric(
        "Successful Executions",
        successful_executions
    )

    agent_col3.metric(
        "Failed Executions",
        failed_executions
    )

    agent_col4.metric(
        "Success Rate",
        f"{success_rate:.1f}%"
    )

    st.metric(
        "Average Tool Execution Time",
        f"{average_tool_latency:.6f} sec"
        if average_tool_latency is not None else "N/A"
    )

    # Tool usage summary

    st.subheader("🛠️ Tool Usage Summary")

    tool_counts = {}

    for item in tool_executions:

        tool_name = item.get("tool_name", "Unknown")

        tool_counts[tool_name] = (
            tool_counts.get(tool_name, 0) + 1
        )

    if tool_counts:

        for tool_name, count in sorted(
            tool_counts.items(),
            key=lambda item: item[1],
            reverse=True
        ):

            st.write(f"**{tool_name}:** {count} executions")

    # Recent executions

    st.subheader("📝 Recent Agent Tool Executions")

    for item in tool_executions[:20]:

        execution_id = item.get("id", "Unknown")
        tool_name = item.get("tool_name", "Unknown")
        status = item.get("status", "Unknown")
        latency = item.get("latency_seconds") or 0
        timestamp = item.get("timestamp", "Not available")
        error = item.get("error")

        if status == "success":
            status_icon = "✅"
        else:
            status_icon = "❌"

        with st.expander(
            f"{status_icon} {tool_name} - {status.upper()} "
            f"- {latency:.6f} sec"
        ):

            st.write("**Execution ID:**", execution_id)
            st.write("**Tool Name:**", tool_name)
            st.write("**Status:**", status.upper())

            st.write(
                "**Execution Time:**",
                f"{latency:.6f} seconds"
            )

            st.write("**Timestamp:**", timestamp)

            if error:
                st.error(f"Execution error: {error}")

else:

    st.info(
        "No agent tool executions recorded yet. "
        "Send a request that uses a tool, such as a calculation, "
        "to populate this section."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "IntelliRoute AI | LLMOps Monitoring Dashboard"
)
