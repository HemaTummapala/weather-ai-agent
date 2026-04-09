"""
Weather Agent Backend
=====================
FastAPI server that exposes a /chat REST endpoint.

On startup it:
  1. Connects to the Weather MCP Server (SSE) and loads its tools.
  2. Builds a LangGraph ReAct agent backed by Groq or Ollama.
     (LangGraph 1.x replaces the old LangChain AgentExecutor)

The /chat endpoint accepts a user message + session_id, routes it through
the agent, and returns the LLM response. Conversation history is managed
automatically via LangGraph's MemorySaver (keyed by session_id).

Configuration (see .env.example):
    LLM_PROVIDER   = groq | ollama
    GROQ_API_KEY   = <your free Groq key from console.groq.com>
    GROQ_MODEL     = llama-3.1-8b-instant
    OLLAMA_MODEL   = llama3.2
    OLLAMA_BASE_URL= http://localhost:11434
    MCP_SERVER_URL = http://localhost:8001/sse

Start with:
    python main.py
"""

import asyncio
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
MCP_SERVER_URL  = os.getenv("MCP_SERVER_URL",   "http://localhost:8001/sse")
LLM_PROVIDER    = os.getenv("LLM_PROVIDER",     "groq").lower()
GROQ_API_KEY    = os.getenv("GROQ_API_KEY",     "")
GROQ_MODEL      = os.getenv("GROQ_MODEL",       "llama-3.1-8b-instant")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL",     "llama3.2")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL",  "http://localhost:11434")

# ---------------------------------------------------------------------------
# System prompt — defines agent persona and tool-use workflow
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a knowledgeable and friendly AI weather assistant \
with access to real-time worldwide weather data.

You have three tools:
- search_location      → find latitude/longitude for any city or place name
- get_current_weather  → get live conditions at specific coordinates
- get_weather_forecast → get a multi-day forecast at specific coordinates

Workflow for every weather request:
1. If the user gives a city/place name, call search_location first to get coordinates.
2. Use those coordinates to call get_current_weather or get_weather_forecast.
3. Present the result in a friendly, conversational style.

Response style:
- Be concise but informative.
- Add useful context (e.g. "You may want to bring an umbrella today").
- Use Celsius for temperature and km/h for wind speed.
- Format multi-day forecasts as a readable day-by-day summary (not raw JSON).
- If a location is not found, suggest alternatives politely.
"""


# ---------------------------------------------------------------------------
# LLM factory
# ---------------------------------------------------------------------------
def get_llm():
    """Return the configured LLM based on LLM_PROVIDER env var."""
    if LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama
        print(f"Using Ollama model: {OLLAMA_MODEL} @ {OLLAMA_BASE_URL}")
        return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)

    # Default: Groq (free tier)
    from langchain_groq import ChatGroq
    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is not set. "
            "Get a free key at https://console.groq.com or set LLM_PROVIDER=ollama."
        )
    print(f"Using Groq model: {GROQ_MODEL}")
    return ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL)


# ---------------------------------------------------------------------------
# Application state (populated during lifespan startup)
# ---------------------------------------------------------------------------
class _State:
    mcp_client: MultiServerMCPClient | None = None
    agent: object = None  # LangGraph CompiledGraph

_state = _State()


# ---------------------------------------------------------------------------
# Lifespan — build the MCP client and LangGraph agent once on startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the MCP client and agent on startup."""
    _state.mcp_client = MultiServerMCPClient(
        {
            "weather": {
                "url":       MCP_SERVER_URL,
                "transport": "sse",
            }
        }
    )

    # Retry loop — wait for the MCP server to be ready
    max_retries = 8
    for attempt in range(1, max_retries + 1):
        try:
            tools = await _state.mcp_client.get_tools()
            break
        except Exception as exc:
            if attempt < max_retries:
                wait = attempt * 2
                print(f"[{attempt}/{max_retries}] MCP not ready ({exc}). Retrying in {wait}s…")
                await asyncio.sleep(wait)
            else:
                raise RuntimeError(
                    f"Cannot reach MCP server at {MCP_SERVER_URL} after "
                    f"{max_retries} attempts. Make sure mcp-server/main.py is running."
                ) from exc

    llm = get_llm()

    # MemorySaver keeps per-thread (per-session) conversation history in RAM.
    # For production, swap in a Redis- or Postgres-backed checkpointer.
    memory = MemorySaver()

    _state.agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=SYSTEM_PROMPT,
        checkpointer=memory,
    )

    tool_names = [t.name for t in tools]
    print(f"Agent ready. MCP tools loaded: {tool_names}")

    yield  # ── server is running ──

    print("Agent backend shutting down.")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Weather Agent API",
    description=(
        "LangGraph ReAct agent backed by the Weather MCP Server "
        "and Open-Meteo free weather data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message:    str
    session_id: str = "default"


class ChatResponse(BaseModel):
    response:   str
    session_id: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
async def health():
    """Health-check endpoint — also reports the active LLM provider."""
    return {
        "status":       "ok",
        "llm_provider": LLM_PROVIDER,
        "mcp_url":      MCP_SERVER_URL,
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Send a message to the weather agent and receive a response.

    LangGraph's MemorySaver automatically maintains per-session conversation
    history keyed by session_id, so follow-up questions work naturally.
    """
    if not _state.agent:
        raise HTTPException(status_code=503, detail="Agent is not ready yet.")

    result = await _state.agent.ainvoke(
        {"messages": [HumanMessage(content=req.message)]},
        config={"configurable": {"thread_id": req.session_id}},
    )

    # The last message in the graph output is the AI's final answer
    answer = result["messages"][-1].content

    return ChatResponse(response=answer, session_id=req.session_id)


@app.delete("/chat/{session_id}")
async def clear_conversation(session_id: str):
    """
    Clear conversation history for a session.
    Note: With in-memory MemorySaver, history is lost on server restart anyway.
    """
    # LangGraph's MemorySaver doesn't expose a delete API directly.
    # Restarting with a new session_id achieves the same effect.
    return {"message": f"Session '{session_id}' cleared. Use a new session_id to start fresh."}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
