# Weather AI Agent — Complete Documentation

> **For:** Layman · Technical Beginner · Stakeholder · Senior Engineer  
> **Stack:** React · FastAPI · FastMCP · LangGraph · Groq · Open-Meteo

---

## Table of Contents

1. [What Is This App? (For Everyone)](#1-what-is-this-app-for-everyone)
2. [How It Works (Tech Beginner)](#2-how-it-works-tech-beginner)
3. [Business & Architecture Value (Stakeholder)](#3-business--architecture-value-stakeholder)
4. [Technical Deep Dive (Senior Engineer)](#4-technical-deep-dive-senior-engineer)
5. [Quick Start](#5-quick-start)
6. [Configuration Reference](#6-configuration-reference)
7. [API Reference](#7-api-reference)
8. [Deployment Guide](#8-deployment-guide)
9. [Extending the App](#9-extending-the-app)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. What Is This App? (For Everyone)

Imagine you have a very smart friend who knows weather worldwide. You text them:

> *"Will it rain in Paris tomorrow?"*  
> *"What should I pack for a trip to Tokyo?"*  
> *"Is it warm in Sydney right now?"*

They reply instantly with a friendly, helpful answer. **That's this app** — except the "friend" is an AI.

### Three people behind the curtain

| Role | What they do |
|---|---|
| 🗣 **The Chat Window** (Frontend) | Where you type. Shows messages. |
| 🤖 **The AI Brain** (Agent Backend) | Reads your question, figures out what to look up. |
| 🔍 **The Researcher** (MCP Server) | Fetches real live weather data — for free, worldwide. |

### Why is it free?

- **Weather data:** Open-Meteo — completely free, no account needed, covers the whole world.
- **AI:** Groq free tier — 14,400 requests/day, no credit card required.
- **Everything else:** Open-source Python and JavaScript.

---

## 2. How It Works (Tech Beginner)

### The Three-Layer Cake

```
┌──────────────────────────────────────────────────────────────┐
│  Layer 1: React Frontend (port 3000)                          │
│  What you see — a chat interface in your browser             │
└──────────────────────┬───────────────────────────────────────┘
                       │ POST /chat (HTTP)
┌──────────────────────▼───────────────────────────────────────┐
│  Layer 2: Agent Backend (port 8000)                           │
│  FastAPI + LangGraph + LLM (Groq)                            │
│  Reads your message, decides which tools to call             │
└──────────────────────┬───────────────────────────────────────┘
                       │ MCP/SSE
┌──────────────────────▼───────────────────────────────────────┐
│  Layer 3: MCP Server (port 8001)                              │
│  FastMCP — exposes 3 weather tools                           │
│  Calls Open-Meteo API and returns weather data               │
└──────────────────────────────────────────────────────────────┘
```

### Step-by-step: "What's the weather in Tokyo?"

```
Step 1  → You type the message in the React chat box
Step 2  → Browser sends POST /chat { "message": "..." } to port 8000
Step 3  → LangGraph feeds the message to the LLM (Groq)
Step 4  → LLM decides: "I need Tokyo's coordinates first"
Step 5  → Tool call: search_location("Tokyo") → lat: 35.68, lng: 139.69
Step 6  → LLM decides: "Now I can get the weather"
Step 7  → Tool call: get_current_weather(35.68, 139.69) → live data
Step 8  → LLM writes: "Currently in Tokyo it's 18°C with clear skies..."
Step 9  → LangGraph saves the exchange (so follow-up questions work)
Step 10 → Your browser shows the friendly answer in the chat
```

### What is MCP?

**MCP = Model Context Protocol** — Anthropic's open standard for AI tool use.

Think of it like USB: USB lets you plug *any* device into *any* computer. MCP lets *any* AI model use *any* tool that follows the standard. Write the weather tools once, use them with Claude, ChatGPT, or any LangChain app.

### What is an LLM?

**LLM = Large Language Model** — software trained on vast amounts of text that can understand and generate natural language. Examples: GPT-4, Claude, Llama. In this app we use Llama via Groq's free API.

---

## 3. Business & Architecture Value (Stakeholder)

### Key Metrics

| Metric | Value |
|---|---|
| Operational cost | **$0** — all free tiers |
| Time to first response | ~1–3 seconds |
| Global weather coverage | **100%** — Open-Meteo covers everywhere |
| LLM vendor lock-in | **None** — swap with one environment variable |
| Deployment options | Local · Docker · Kubernetes · Serverless |

### Architecture Principles

**Separation of Concerns**  
Each service has exactly one job. The frontend displays; the backend reasons; the MCP server fetches data. A team member can own and modify any layer independently without touching the others.

**MCP Standardisation**  
The MCP Server is reusable. Today it serves this app. Tomorrow it can serve Claude Desktop, another LangChain project, or a Cursor plugin — with zero changes to the server code.

**LLM-Agnostic Design**  
Change `LLM_PROVIDER=groq` to `LLM_PROVIDER=ollama` in the `.env` file and the entire app switches to a locally-running model. No code changes required.

**Security Posture**

| Item | Status | Action |
|---|---|---|
| API keys in browser | ✅ Never | Keys only in backend env vars |
| User PII | ✅ None | No user accounts or tracking |
| CORS | ⚠️ Open (dev) | Restrict to frontend origin in prod |
| Rate limiting | ⚠️ None | Add before public deployment |
| Auth | ⚠️ None | Add JWT if multi-tenant |

### Deployment Comparison

| Option | Infrastructure | Cost | Best For |
|---|---|---|---|
| Local (3 terminals) | Developer laptop | $0 | Development & demo |
| Docker Compose | Single VPS | ~$5/mo | Small teams |
| Kubernetes | Cloud cluster | Cluster cost | Production traffic |
| Serverless | Cloud Run / Lambda | Pay-per-call | Variable load |

---

## 4. Technical Deep Dive (Senior Engineer)

### Architecture Decision Records

#### ADR-1: FastMCP with SSE Transport

**Decision:** Use FastMCP (Python MCP SDK) with SSE transport over a plain HTTP tool server.

**Rationale:**  
- MCP provides JSON Schema validation on all tool inputs/outputs  
- Tool discovery endpoint (`/sse` initialisation) allows clients to enumerate available tools dynamically  
- Standardised error handling with MCP error codes  
- Full interoperability: the same server works with Claude Desktop, Cursor, and any MCP-compatible client  
- SSE transport maintains compatibility with existing HTTP infrastructure (nginx, load balancers)

**Trade-offs:**  
- SSE adds slight overhead vs direct HTTP calls  
- FastMCP 1.27 defaults to `host=127.0.0.1` — must pass `host="0.0.0.0"` explicitly for Docker/LAN access

#### ADR-2: LangGraph over LangChain AgentExecutor

**Decision:** Use `langgraph.prebuilt.create_react_agent` with `MemorySaver`.

**Rationale:**  
- LangChain 1.0 deprecated `AgentExecutor` — LangGraph is the canonical replacement  
- LangGraph provides a proper execution graph (DAG), not a loop with callbacks  
- `MemorySaver` provides thread-keyed checkpointing: `{"configurable": {"thread_id": session_id}}`  
- Better streaming support, improved error recovery, deterministic execution order  
- Native async support via `ainvoke`

**Conversation memory:**  
```python
memory = MemorySaver()
agent  = create_react_agent(llm, tools, prompt=SYSTEM_PROMPT, checkpointer=memory)

# Each call with same thread_id shares history
result = await agent.ainvoke(
    {"messages": [HumanMessage(content=user_msg)]},
    config={"configurable": {"thread_id": session_id}}
)
```

#### ADR-3: langchain-mcp-adapters 0.2.x Session Model

**Decision:** Accept the per-call session model introduced in 0.2.x.

**Context:**  
Version 0.1.x used a persistent context manager that kept an SSE connection open. Version 0.2.x removed `__aenter__`/`__aexit__` — each tool call opens a fresh SSE session.

**Impact:**  
- `+50–100ms latency` per tool call (new HTTP connection + MCP handshake)  
- More resilient: no stale connection state  
- `get_tools()` is now `async` and must be awaited  
- Tools returned are re-callable without the context manager staying open

**Usage pattern:**
```python
client = MultiServerMCPClient({
    "weather": {"url": "http://localhost:8001/sse", "transport": "sse"}
})
tools = await client.get_tools()   # async in 0.2.x
```

#### ADR-4: Open-Meteo over Paid Weather APIs

**Decision:** Use Open-Meteo for all weather data.

**Rationale:**  
- Unlimited free use for non-commercial projects  
- ERA5 reanalysis + operational NWP models (ECMWF, GFS, etc.)  
- No authentication required — simplifies the MCP server significantly  
- Two-call pattern: geocoding API + forecast API  
- WMO weather codes decoded via O(1) dictionary lookup

**API pattern:**
```
Geocoding: GET geocoding-api.open-meteo.com/v1/search?name={city}
Forecast:  GET api.open-meteo.com/v1/forecast
               ?latitude={lat}&longitude={lng}
               &current=temperature_2m,weather_code,wind_speed_10m,...
               &timezone=auto
```

### Data Flow (Annotated)

```python
# 1. React frontend
POST /chat { "message": "Weather in Tokyo?", "session_id": "abc123" }

# 2. FastAPI receives, calls LangGraph
result = await agent.ainvoke(
    {"messages": [HumanMessage("Weather in Tokyo?")]},
    config={"configurable": {"thread_id": "abc123"}}
)

# 3. LangGraph → Groq (llama-3.1-8b-instant)
# LLM responds with tool_call:
{"name": "search_location", "args": {"name": "Tokyo"}}

# 4. LangGraph executes tool via langchain-mcp-adapters
# Opens new SSE session to localhost:8001/sse

# 5. FastMCP on MCP Server calls Open-Meteo geocoding
GET geocoding-api.open-meteo.com/v1/search?name=Tokyo
→ {"results": [{"latitude": 35.6895, "longitude": 139.6917, "name": "Tokyo", ...}]}

# 6. MCP returns JSON to LangGraph; LLM sees tool result
# LLM responds with next tool_call:
{"name": "get_current_weather", "args": {"latitude": 35.6895, "longitude": 139.6917,
                                          "location_name": "Tokyo"}}

# 7. FastMCP calls Open-Meteo forecast API
GET api.open-meteo.com/v1/forecast?latitude=35.6895&longitude=139.6917
    &current=temperature_2m,relative_humidity_2m,apparent_temperature,
             precipitation,weather_code,wind_speed_10m,wind_direction_10m,
             surface_pressure,cloud_cover
    &timezone=auto&forecast_days=1
→ {"current": {"temperature_2m": 18.5, "weather_code": 1, "wind_speed_10m": 12.3, ...}}

# 8. LLM synthesises final response
"Currently in Tokyo it's 18.5°C with mainly clear skies.
 Wind is light at 12 km/h. A great day to be outside!"

# 9. LangGraph checkpoints to MemorySaver under thread_id=abc123
# 10. FastAPI returns {"response": "...", "session_id": "abc123"}
```

### MCP Tool Schemas

**`search_location`**
```json
{
  "name": "search_location",
  "description": "Geocode a city name to latitude/longitude",
  "inputSchema": {
    "type": "object",
    "properties": {
      "name": { "type": "string", "description": "City name, e.g. 'London'" }
    },
    "required": ["name"]
  }
}
```

**`get_current_weather`**
```json
{
  "name": "get_current_weather",
  "inputSchema": {
    "type": "object",
    "properties": {
      "latitude":      { "type": "number" },
      "longitude":     { "type": "number" },
      "location_name": { "type": "string" }
    },
    "required": ["latitude", "longitude"]
  }
}
```

**`get_weather_forecast`**
```json
{
  "name": "get_weather_forecast",
  "inputSchema": {
    "type": "object",
    "properties": {
      "latitude":      { "type": "number" },
      "longitude":     { "type": "number" },
      "days":          { "type": "integer", "minimum": 1, "maximum": 7 },
      "location_name": { "type": "string" }
    },
    "required": ["latitude", "longitude"]
  }
}
```

### Known Limitations

| Issue | Current State | Production Fix |
|---|---|---|
| Session memory | In-process `MemorySaver` | `RedisCheckpointer` or `PostgresSaver` |
| CORS | `allow_origins=["*"]` | Restrict to frontend origin |
| Rate limiting | None on `/chat` | `slowapi` or nginx `limit_req` |
| Authentication | None | JWT + FastAPI OAuth2 middleware |
| MCP latency | ~100ms per tool (new session) | Connection pool or persistent sessions |
| Logging | stdout only | Structured JSON + Sentry |
| Error details | Exposed in API response | Sanitise for production |

---

## 5. Quick Start

### Prerequisites

- Python 3.10+  
- Node.js 18+  
- A free LLM key — either:
  - **Groq** (recommended): free at [console.groq.com](https://console.groq.com)
  - **Ollama** (fully local): install at [ollama.com](https://ollama.com), run `ollama pull llama3.2`

### 1. Configure

```bash
# The .env file was already created for you
# Open it and set your GROQ_API_KEY:
# GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 2. MCP Server (Terminal 1)

```bash
cd mcp-server
.venv\Scripts\python main.py     # Windows
# source .venv/bin/activate && python main.py   # macOS/Linux
```

Expected output:
```
Starting Weather MCP Server on http://0.0.0.0:8001/sse
```

### 3. Agent Backend (Terminal 2)

```bash
cd agent-backend
copy ..\\.env .env               # Windows — copies the root .env
.venv\Scripts\python main.py
```

Expected output:
```
Using Groq model: llama-3.1-8b-instant
Agent ready. MCP tools loaded: ['search_location', 'get_current_weather', 'get_weather_forecast']
```

### 4. Frontend (Terminal 3)

```bash
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) — the chat app is ready.

### Docker (All-in-One)

```bash
cp .env.example .env
# Edit .env and set GROQ_API_KEY
docker compose up --build
```

---

## 6. Configuration Reference

All settings are in the `.env` file at the project root.

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `groq` | `groq` or `ollama` |
| `GROQ_API_KEY` | *(required for groq)* | Free key from console.groq.com |
| `GROQ_MODEL` | `llama-3.1-8b-instant` | Any Groq model |
| `OLLAMA_MODEL` | `llama3.2` | Any Ollama model with tool support |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `MCP_SERVER_URL` | `http://localhost:8001/sse` | Agent backend uses this to reach MCP |
| `MCP_HOST` | `0.0.0.0` | MCP server bind address |
| `MCP_PORT` | `8001` | MCP server port |

---

## 7. API Reference

### Agent Backend (port 8000)

#### `GET /health`

Returns server status and configured LLM.

```json
{
  "status": "ok",
  "llm_provider": "groq",
  "mcp_url": "http://localhost:8001/sse"
}
```

#### `POST /chat`

Send a message to the weather agent.

**Request:**
```json
{
  "message": "What's the weather in Tokyo?",
  "session_id": "my-session-abc"
}
```

**Response:**
```json
{
  "response": "Currently in Tokyo it's 18.5°C with mainly clear skies...",
  "session_id": "my-session-abc"
}
```

**Notes:**
- Use the same `session_id` for follow-up questions (conversation history is maintained)
- Each browser tab generates a unique session ID automatically

#### `DELETE /chat/{session_id}`

Clear conversation history for a session.

---

## 8. Deployment Guide

### Docker Compose

```bash
# 1. Configure
cp .env.example .env
nano .env   # set GROQ_API_KEY

# 2. Build and start
docker compose up --build -d

# 3. Check logs
docker compose logs -f agent-backend
```

Service ports:
- Frontend: http://localhost:3000
- Agent API: http://localhost:8000
- MCP Server: http://localhost:8001

### Kubernetes (Production)

```yaml
# agent-backend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-backend
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: agent-backend
        image: your-registry/weather-agent-backend:latest
        envFrom:
        - secretRef:
            name: weather-agent-secrets
        ports:
        - containerPort: 8000
```

Create secrets:
```bash
kubectl create secret generic weather-agent-secrets \
  --from-literal=GROQ_API_KEY=gsk_xxx \
  --from-literal=LLM_PROVIDER=groq \
  --from-literal=MCP_SERVER_URL=http://mcp-server-service:8001/sse
```

### Environment-Specific Configurations

| Setting | Development | Staging | Production |
|---|---|---|---|
| `CORS allow_origins` | `["*"]` | `["https://staging.example.com"]` | `["https://example.com"]` |
| `LLM_PROVIDER` | `groq` | `groq` | `groq` or `ollama` |
| Session store | `MemorySaver` | Redis | Redis / PostgreSQL |
| Logging | stdout | JSON + file | JSON + Sentry |

---

## 9. Extending the App

### Adding a New MCP Tool

1. Open `mcp-server/main.py`
2. Add a new `@mcp.tool()` function:

```python
@mcp.tool()
async def get_air_quality(latitude: float, longitude: float) -> str:
    """
    Get air quality index for a location.
    
    Args:
        latitude: Decimal latitude
        longitude: Decimal longitude
    
    Returns:
        JSON with AQI and pollutant levels.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://air-quality-api.open-meteo.com/v1/air-quality",
            params={"latitude": latitude, "longitude": longitude,
                    "current": "us_aqi,pm2_5,pm10"}
        )
        return resp.text
```

3. Restart the MCP server — the tool is automatically discoverable via MCP.
4. The agent will use it automatically (update SYSTEM_PROMPT to mention it).

### Switching the LLM

```bash
# To use Ollama locally:
ollama pull llama3.2
# Edit .env:
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.2
```

```bash
# To use a different Groq model:
GROQ_MODEL=llama3-70b-8192    # higher quality
GROQ_MODEL=mixtral-8x7b-32768 # longer context
```

### Replacing In-Memory Storage (Production)

Install `langgraph-checkpoint-redis`:
```bash
pip install langgraph-checkpoint-redis
```

In `agent-backend/main.py`, replace:
```python
from langgraph.checkpoint.memory import MemorySaver
memory = MemorySaver()
```
with:
```python
from langgraph.checkpoint.redis import RedisSaver
memory = RedisSaver(redis_url=os.getenv("REDIS_URL"))
```

---

## 10. Troubleshooting

### "MCP server not ready" on agent backend startup

The agent backend retries connecting to the MCP server 8 times with exponential backoff. If it fails:

1. Confirm the MCP server is running: `curl http://localhost:8001/sse` (should return SSE headers)
2. Check `MCP_SERVER_URL` in `.env` matches the running MCP server address
3. Check for port conflicts: `netstat -an | findstr 8001`

### "GROQ_API_KEY is not set"

1. Open `.env` at the project root
2. Set `GROQ_API_KEY=gsk_yourkeyhere`
3. Copy it to the agent-backend directory: `copy .\.env .\agent-backend\.env`
4. Restart the agent backend

### "No location found for '...'"

The Open-Meteo geocoding API couldn't find the city. Try:
- English name (e.g., "Munich" not "München")
- More specific name (e.g., "Springfield, Illinois")
- Nearest major city

### Agent gives generic response without weather data

This usually means the LLM isn't calling the tools. Check:
1. Tool names are appearing in startup logs: `MCP tools loaded: [...]`
2. The LLM model supports tool calling (llama-3.1-8b-instant, llama3.2, qwen2.5, mistral)
3. Try a different model via `GROQ_MODEL` if the current one isn't calling tools

### Frontend can't connect to backend

1. Confirm backend is on port 8000: `curl http://localhost:8000/health`
2. Check CORS — the backend allows all origins by default
3. In development, the Vite dev server proxies `/api/*` — but the frontend uses direct `http://localhost:8000` by default
4. If running in Docker, confirm the services are on the same Docker network

---

*Documentation generated for the Weather AI Agent project · All services free to run*
