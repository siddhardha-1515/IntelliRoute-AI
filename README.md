# IntelliRoute AI 🚀

### Intelligent AI Gateway with Automatic Model Routing, Agentic Tools & LLMOps Monitoring

IntelliRoute AI is an intelligent AI gateway that automatically routes user prompts to suitable language models based on prompt complexity. It combines local and cloud LLM providers, agentic tool execution, response caching, request logging, and an interactive LLMOps dashboard.

## ✨ Key Features

- Intelligent model routing between fast and strong models.
- Multi-provider support using Ollama and Groq.
- AI agent tools: calculator, request statistics, recent requests, and web search.
- Provider fallback handling.
- Response caching.
- SQLite request and tool execution logging.
- LLMOps monitoring dashboard.
- AI answer quality evaluation.
- Fast-versus-strong model comparison.
- Agent execution monitoring.

## 🏗️ Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Dashboard / API Client]
    B --> C[FastAPI Backend]
    C --> D[Intelligent Routing Engine]
    D --> E[Fast Model - Ollama]
    D --> F[Strong Model - Groq]
    E --> G[AI Agent]
    F --> G
    G --> H[Tool Execution]
    H --> I[Calculator]
    H --> J[Request Statistics]
    H --> K[Tavily Web Search]
    C --> L[Response Cache]
    C --> M[SQLite Database]
    G --> N[Tool Execution Logs]
    N --> M
    M --> O[LLMOps Dashboard]
```

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.11 |
| Backend | FastAPI |
| API server | Uvicorn |
| Dashboard | Streamlit |
| Local LLM | Ollama |
| Cloud LLM | Groq |
| Database | SQLite |
| Validation | Pydantic |
| HTTP requests | HTTPX |
| Web search | Tavily |
| Configuration | Python dotenv |

## 📂 Project Structure

```text
IntelliRoute-AI/
│
├── backend/
│   ├── agents/
│   │   ├── agent.py
│   │   └── tools.py
│   ├── app/
│   │   └── logger.py
│   ├── llm/
│   │   └── provider.py
│   ├── evaluations/
│   │   ├── evaluation_results.json
│   │   ├── quality_results.json
│   │   └── model_comparison_results.json
│   └── main.py
│
├── dashboard/
│   └── app.py
├── README.md
├── .env.example
├── .gitignore
└── requirements.txt
```

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/siddhardha-1515/IntelliRoute-AI.git
cd IntelliRoute-AI
```

### 2. Create a virtual environment

```powershell
py -3.11 -m venv venv
```

### 3. Activate the environment

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install fastapi uvicorn python-dotenv sqlalchemy pydantic httpx streamlit
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
OLLAMA_MODEL=llama3.2:3b
```

Never upload your real `.env` file or API keys to GitHub.

### 6. Set up Ollama

```powershell
ollama pull llama3.2:3b
```

## ▶️ Running the Application

### Start FastAPI

```powershell
python -m uvicorn backend.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

Health check: http://127.0.0.1:8000/health

### Start Streamlit

Open a second terminal:

```powershell
.\venv\Scripts\Activate.ps1
python -m streamlit run dashboard\app.py
```

Dashboard: http://localhost:8501

## 🔌 API Usage

Endpoint: `POST /chat`

Example request:

```json
{
  "prompt": "Calculate 98765 * 4321 using your calculator tool."
}
```

The response includes the generated answer, selected model, provider, routing decision, latency, token usage, estimated cost, cache status, and tools used.

## 📊 LLMOps Monitoring

The dashboard monitors:

- Total API requests
- Average response latency
- Token usage
- Fast and strong model routing
- Fallback count
- Cache entries and cache hits
- Estimated model costs
- AI answer quality
- Model comparison
- Agent tool execution success and failure
- Tool execution latency

## 🧪 Evaluation

The project includes:

1. Routing accuracy evaluation.
2. AI answer quality evaluation.
3. Fast-versus-strong model comparison.
4. Agent tool execution monitoring.

Evaluation results are stored in JSON files.

## 🎯 Learning Outcomes

- REST API development with FastAPI.
- Multi-provider LLM integration.
- Automatic model routing.
- Agentic AI and tool execution.
- Response caching.
- SQLite database logging.
- LLMOps monitoring.
- AI quality evaluation.
- Interactive dashboard development.

## 🔮 Future Improvements

- Docker deployment.
- Authentication and authorization.
- Semantic caching.
- Advanced model routing.
- Distributed tracing.
- Cloud deployment.
- Automated testing.

## 👨‍💻 Author

**IntelliRoute AI — AI Engineering Project**

GitHub: https://github.com/siddhardha-1515/IntelliRoute-AI

*Built to explore intelligent LLM routing, agentic AI, and LLMOps monitoring.*