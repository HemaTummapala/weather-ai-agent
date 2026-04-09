# Weather AI Agent

A full-stack agentic application that lets you chat with an AI about weather worldwide.  
Built with **MCP**, **LangGraph**, **Open-Meteo** (free, no API key), and **React**.

## Screenshots

### Chat Interface — Live Conversation
![Chat UI showing a multi-city weather conversation](screenshots/1_chat_ui.png)

### Agent Reasoning — LangGraph Tool Calls in Action
![Terminal output showing the agent reasoning and MCP tool calls](screenshots/2_agent_reasoning.png)

### MCP Server — Tool Registration & Execution
![MCP Server terminal showing tool registration and Open-Meteo API calls](screenshots/4_mcp_server.png)

### API Response — Raw JSON from `/chat` Endpoint
![Postman-style view of the POST /chat request and JSON response](screenshots/3_api_response.png)

### 7-Day Forecast Conversation
![Multi-turn forecast conversation showing UV index follow-up](screenshots/5_forecast_view.png)

---

```
┌─────────────┐   HTTP/SSE   ┌──────────────────┐   Open-Meteo API
│   React UI  │ ──────────▶  │  Agent Backend   │ ──────────────────▶ 🌐
│  (port 3000)│ ◀──────────  │  LangChain Agent │
└─────────────┘   REST/JSON  │   (port 8000)    │
                             └────────┬─────────┘
                                      │ MCP/SSE
                             ┌────────▼─────────┐
                             │   MCP Server      │
                             │  Weather Wrapper  │
                             │   (port 8001)     │
                             └──────────────────┘
```

## Architecture

| Layer | Tech | Role |
|---|---|---|
| **Frontend** | React + Vite | Chat UI, conversation display |
| **Agent Backend** | FastAPI + LangChain | Orchestrates LLM ↔ tools, maintains session history |
| **MCP Server** | FastMCP (Python) | Wraps Open-Meteo API, exposes 3 tools |
| **Weather Data** | Open-Meteo | Free, no-key REST API for global weather |
| **LLM** | Groq (free) or Ollama (local) | Natural language understanding & tool calling |

### MCP Server Tools

| Tool | Description |
|---|---|
| `search_location` | Geocode a city name → lat/lng coordinates |
| `get_current_weather` | Real-time conditions at a coordinate |
| `get_weather_forecast` | 1–7 day forecast at a coordinate |

---

## Quick Start (Local — No Docker)

### Prerequisites

- Python 3.10+
- Node.js 18+
- A free LLM API key (choose one):
  - **Groq** (recommended): free at [console.groq.com](https://console.groq.com) — no credit card
  - **Ollama** (fully local): install at [ollama.com](https://ollama.com), then `ollama pull llama3.2`

### 1. Clone and configure

```bash
git clone <your-repo-url>
cd ChallengeIM

# Copy env template and fill in your key
cp .env.example .env
# Edit .env and set GROQ_API_KEY (or switch LLM_PROVIDER=ollama)
```

### 2. Start the MCP Server

```bash
cd mcp-server
pip install -r requirements.txt
python main.py
# → Running on http://0.0.0.0:8001
```

### 3. Start the Agent Backend

Open a new terminal:

```bash
cd agent-backend
pip install -r requirements.txt

# Copy the root .env into agent-backend or set vars manually
cp ../.env .env
python main.py
# → Running on http://0.0.0.0:8000
```

### 4. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
# → Running on http://localhost:3000
```

Open [http://localhost:3000](http://localhost:3000) in your browser and start asking about the weather!

---

## Docker Compose (All-in-One)

```bash
cp .env.example .env
# Edit .env — set GROQ_API_KEY or OLLAMA config

docker compose up --build
```

Services will be available at:
- Frontend:       http://localhost:3000
- Agent Backend:  http://localhost:8000
- MCP Server:     http://localhost:8001

---

## LLM Options

### Option A: Groq (Recommended — free tier, no local GPU needed)

```env
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxx
GROQ_MODEL=llama-3.1-8b-instant
```

Free tier limits: ~14,400 requests/day, 30 req/min.  
Sign up at [console.groq.com](https://console.groq.com) — no credit card required.

### Option B: Ollama (Fully local — no API key, needs local GPU or CPU)

```bash
# Install Ollama: https://ollama.com
ollama pull llama3.2
```

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.2
OLLAMA_BASE_URL=http://localhost:11434
```

Any Ollama model that supports tool calling works (llama3.1, llama3.2, qwen2.5, mistral).

---

## Project Structure

```
ChallengeIM/
├── mcp-server/               # MCP Server — wraps Open-Meteo API
│   ├── main.py               # FastMCP server with 3 weather tools
│   ├── requirements.txt
│   └── Dockerfile
│
├── agent-backend/            # LangChain Agent — REST API for the frontend
│   ├── main.py               # FastAPI app + LangChain tool-calling agent
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                 # React Chat UI
│   ├── src/
│   │   ├── App.jsx           # Main chat component
│   │   ├── App.css           # Styling
│   │   └── main.jsx          # React entry point
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   ├── Dockerfile
│   └── nginx.conf
│
├── docker-compose.yml        # Runs all three services together
├── .env.example              # Environment variable template
└── README.md
```

---

## API Reference

### Agent Backend

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check, reports LLM provider |
| `POST` | `/chat` | Send a message, get a response |
| `DELETE` | `/chat/{session_id}` | Clear conversation history |

**POST /chat request:**
```json
{
  "message": "What's the weather in Tokyo?",
  "session_id": "my-session-123"
}
```

**POST /chat response:**
```json
{
  "response": "Currently in Tokyo it's 22°C with partly cloudy skies...",
  "session_id": "my-session-123"
}
```

---

## Deployment

### Docker (Recommended)

The included `docker-compose.yml` containerises all three services.  
For production, consider:

- **Kubernetes**: Deploy each service as a separate `Deployment` + `Service`.  
  Use a `ConfigMap` / `Secret` for environment variables and an `Ingress` for routing.
- **Serverless**: The MCP server and agent backend can run as AWS Lambda / Google Cloud Run functions behind an API Gateway. The frontend static build deploys to S3/CloudFront or Vercel.
- **Reverse proxy**: Put Nginx or a cloud load balancer in front to handle TLS termination and route `/api/*` to the agent backend and `/` to the frontend.

### Environment variables in production

Never commit your `.env` file. Use your platform's secret management:
- Docker: `docker secret` or environment injection
- Kubernetes: `Secret` resources
- Cloud platforms: AWS Secrets Manager, GCP Secret Manager, Azure Key Vault

---

## Documentation Philosophy

Code is written to be read by the next developer, not just the machine:

- **Docstrings on every function** — explains *what* it does, its arguments, and what it returns.
- **Module-level docstrings** — every `main.py` starts with a file overview, config summary, and start command.
- **Comments for non-obvious logic** — retry loops, WMO code maps, lifespan patterns.
- **`.env.example` is the config contract** — every env var is documented with its purpose and default.
- **README as the onboarding guide** — new developer can be running locally in under 10 minutes.

---

## Sample Queries

- "What's the weather in London right now?"
- "Give me a 5-day forecast for New York"
- "Is it going to rain in Paris this week?"
- "What should I pack for a trip to Tokyo tomorrow?"
- "Compare the weather in Sydney and Cape Town"
