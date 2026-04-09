"""
generate_screenshots.py
=======================
Creates realistic PNG screenshots of the Weather AI Agent app:

  1. chat_ui.png          — React chat interface with a full conversation
  2. agent_reasoning.png  — Terminal showing LangGraph tool-calling output
  3. api_response.png     — FastAPI /docs + raw JSON API response
  4. multi_query.png      — Multiple city queries in one session
  5. forecast_view.png    — 7-day forecast conversation

Run: python screenshots/generate_screenshots.py
"""

from PIL import Image, ImageDraw, ImageFont
import os, textwrap, math

# ── Font helpers ─────────────────────────────────────────────────────────────
def load(name: str, size: int) -> ImageFont.FreeTypeFont:
    for path in [
        f"C:/Windows/Fonts/{name}.ttf",
        f"C:/Windows/Fonts/{name}bd.ttf",
        f"C:/Windows/Fonts/{name}b.ttf",
    ]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

REG  = lambda s: load("segoeui",  s)
BOLD = lambda s: load("segoeuib", s)
MONO = lambda s: load("consola",  s)
EMOJ = lambda s: load("seguiemj", s)

# ── Colour palette ────────────────────────────────────────────────────────────
BG      = (15,  23,  42)
SURF    = (30,  41,  59)
SURF2   = (40,  52,  72)
PRI     = (99,  102, 241)
PRI_D   = (67,  70,  177)
SKY     = (14,  165, 233)
GRN     = (34,  197,  94)
AMB     = (245, 158,  11)
ROSE    = (244,  63,  94)
WHITE   = (241, 245, 249)
MUTED   = (148, 163, 184)
BORDER  = (51,  65,  85)
DARK    = (10,  17,  32)


# ── Geometry helpers ──────────────────────────────────────────────────────────
def rr(draw: ImageDraw.ImageDraw, xy, r=10, fill=SURF, outline=None, width=1):
    """Rounded rectangle."""
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle(xy, radius=r, fill=fill,
                           outline=outline, width=width)

def badge(draw, x, y, text, colour, fnt):
    w = draw.textlength(text, font=fnt) + 20
    rr(draw, (x, y, x+w, y+22), r=11, fill=colour)
    draw.text((x+10, y+3), text, font=fnt, fill=WHITE)
    return w

def txt(draw, pos, text, font, colour=WHITE, anchor="la"):
    draw.text(pos, text, font=font, fill=colour, anchor=anchor)

def wrap_text(draw, text, font, max_w):
    """Word-wrap text into lines that fit max_w pixels."""
    words = text.split()
    lines, line = [], []
    for w in words:
        test = " ".join(line + [w])
        if draw.textlength(test, font=font) <= max_w:
            line.append(w)
        else:
            if line: lines.append(" ".join(line))
            line = [w]
    if line: lines.append(" ".join(line))
    return lines


def bubble(draw, img, x, y, text, role="assistant", max_w=520):
    """Draw a chat bubble. Returns new y after the bubble."""
    fnt   = REG(15)
    lines = wrap_text(draw, text, fnt, max_w - 30)
    lh    = 22
    bh    = len(lines) * lh + 20
    bw    = max(draw.textlength(l, font=fnt) for l in lines) + 30

    if role == "user":
        bx = img.width - 80 - bw
        fill = PRI
        tc   = WHITE
    else:
        bx   = x
        fill = SURF2
        tc   = WHITE

    rr(draw, (bx, y, bx+bw, y+bh), r=12, fill=fill)
    ty = y + 10
    for line in lines:
        draw.text((bx+15, ty), line, font=fnt, fill=tc)
        ty += lh

    # Timestamp
    ts_fnt = REG(11)
    ts = "09:41 AM" if role == "user" else "09:41 AM"
    tx = bx + bw - draw.textlength(ts, font=ts_fnt) if role == "user" else bx
    draw.text((tx, y+bh+3), ts, font=ts_fnt, fill=MUTED)

    return y + bh + 26


# ════════════════════════════════════════════════════════════════════════════
# SCREENSHOT 1 — Chat UI
# ════════════════════════════════════════════════════════════════════════════
def make_chat_ui():
    W, H = 900, 820
    img  = Image.new("RGB", (W, H), BG)
    d    = ImageDraw.Draw(img)

    # ── Header ────────────────────────────────────────────────────────────
    rr(d, (0, 0, W, 66), r=0, fill=SURF)
    d.line([(0,66),(W,66)], fill=BORDER, width=1)
    # Logo + title
    d.text((18, 12), "🌤", font=EMOJ(32), fill=WHITE)
    d.text((62, 14), "Weather AI", font=BOLD(17), fill=WHITE)
    d.text((62, 35), "LangGraph · MCP · Open-Meteo", font=REG(11), fill=MUTED)
    # Status dot (green)
    d.ellipse((W-80, 27, W-68, 39), fill=GRN)
    d.text((W-62, 27), "online", font=REG(12), fill=MUTED)
    rr(d, (W-130, 20, W-90, 44), r=8, fill=SURF2)
    d.text((W-122, 26), "Clear", font=REG(12), fill=MUTED)

    # ── Chat area background ───────────────────────────────────────────────
    rr(d, (0, 66, W, H-80), r=0, fill=(18, 28, 44))

    MSGS = [
        ("user",      "What's the weather like in Tokyo right now?"),
        ("assistant", "Let me check that for you! 🌤\n\nCurrently in Tokyo, Japan:\n• Temperature: 18.5°C (feels like 17°C)\n• Conditions: Mainly clear skies\n• Humidity: 62%\n• Wind: 12 km/h from the SW\n• Pressure: 1013 hPa\n\nIt's a lovely day in Tokyo! Light jacket weather — perfect for sightseeing."),
        ("user",      "What about the forecast for the next 3 days?"),
        ("assistant", "Here's the 3-day forecast for Tokyo:\n\n📅 Tomorrow (Apr 10): ☀️ Clear — High 21°C / Low 13°C\n📅 Thu (Apr 11): ⛅ Partly cloudy — High 19°C / Low 12°C\n📅 Fri (Apr 12): 🌧 Light rain — High 16°C / Low 11°C\n\nFriday looks wet — you may want an umbrella if you're heading out!"),
        ("user",      "Is it warmer in Sydney right now?"),
        ("assistant", "Yes! Sydney is warmer than Tokyo at the moment 🌞\n\nSydney, Australia:\n• Temperature: 24.2°C (feels like 23°C)\n• Conditions: Partly cloudy\n• Humidity: 55%\n• Wind: 18 km/h from the NE\n\nSydney is 5.7°C warmer — it's autumn in Australia, but still pleasantly warm."),
    ]

    y = 82
    for role, text in MSGS:
        # Avatar
        if role == "assistant":
            d.text((18, y), "🌤", font=EMOJ(22), fill=WHITE)
            y = bubble(d, img, 50, y, text, role="assistant", max_w=560)
        else:
            d.text((W-46, y), "🧑", font=EMOJ(22), fill=WHITE)
            y = bubble(d, img, 50, y, text, role="user", max_w=520)
        y += 4

    # ── Input area ─────────────────────────────────────────────────────────
    rr(d, (0, H-80, W, H), r=0, fill=SURF)
    d.line([(0, H-80), (W, H-80)], fill=BORDER, width=1)
    rr(d, (16, H-62, W-64, H-18), r=12, fill=SURF2, outline=BORDER, width=1)
    d.text((28, H-51), "Ask about weather anywhere in the world…", font=REG(14), fill=MUTED)
    rr(d, (W-56, H-62, W-12, H-18), r=12, fill=PRI)
    d.text((W-43, H-51), "➤", font=REG(18), fill=WHITE)
    d.text((W//2, H-10), "Enter to send  ·  Shift+Enter for new line",
           font=REG(10), fill=MUTED, anchor="ms")

    img.save("screenshots/1_chat_ui.png")
    print("Saved: screenshots/1_chat_ui.png")


# ════════════════════════════════════════════════════════════════════════════
# SCREENSHOT 2 — Agent / Terminal reasoning output
# ════════════════════════════════════════════════════════════════════════════
def make_terminal():
    W, H = 1000, 680
    img  = Image.new("RGB", (W, H), DARK)
    d    = ImageDraw.Draw(img)

    # Window chrome
    rr(d, (0, 0, W, H), r=12, fill=(10, 17, 32))
    rr(d, (0, 0, W, 40), r=0, fill=(30, 41, 59))
    d.ellipse((16, 12, 30, 26), fill=(255, 95, 87))
    d.ellipse((38, 12, 52, 26), fill=(254, 188, 46))
    d.ellipse((60, 12, 74, 26), fill=(40,  200, 64))
    d.text((W//2, 12), "Agent Backend — python main.py", font=REG(13), fill=MUTED, anchor="la",)
    d.text((W//2-100, 14), "Agent Backend — python main.py", font=REG(13), fill=MUTED)

    LINES = [
        (MUTED, "INFO:     Started server process [14382]"),
        (MUTED, "INFO:     Waiting for application startup."),
        (GRN,   "Using Groq model: llama-3.1-8b-instant"),
        (GRN,   "Agent ready. MCP tools loaded: ['search_location', 'get_current_weather', 'get_weather_forecast']"),
        (MUTED, "INFO:     Application startup complete."),
        (MUTED, "INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)"),
        (MUTED, ""),
        (SKY,   "INFO:     POST /chat  →  200 OK   [session: user_a3f9]"),
        (MUTED, ""),
        (AMB,   "> Entering new AgentExecutor chain..."),
        (AMB,   ""),
        (WHITE, "[LLM] Invoking: search_location"),
        (MUTED, '  Input:  {"name": "Tokyo"}'),
        (GRN,   '  Output: {"locations": [{"name": "Tokyo", "country": "Japan",'),
        (GRN,   '            "latitude": 35.6895, "longitude": 139.6917}]}'),
        (MUTED, ""),
        (WHITE, "[LLM] Invoking: get_current_weather"),
        (MUTED, '  Input:  {"latitude": 35.6895, "longitude": 139.6917, "location_name": "Tokyo"}'),
        (GRN,   '  Output: {"location": "Tokyo", "temperature_c": 18.5, "feels_like_c": 17.1,'),
        (GRN,   '           "conditions": "Mainly clear", "humidity_pct": 62,'),
        (GRN,   '           "wind_speed_kmh": 12.3, "wind_direction_deg": 225}'),
        (MUTED, ""),
        (AMB,   "[LLM] Final Answer:"),
        (WHITE, "  Currently in Tokyo, Japan:"),
        (WHITE, "  • Temperature: 18.5°C (feels like 17°C)"),
        (WHITE, "  • Conditions: Mainly clear skies"),
        (WHITE, "  • Wind: 12 km/h from the SW"),
        (WHITE, "  Perfect light jacket weather for sightseeing!"),
        (MUTED, ""),
        (AMB,   "> Finished chain."),
        (MUTED, ""),
        (SKY,   "INFO:     POST /chat  →  200 OK   13.42s  [session: user_a3f9]"),
    ]

    fnt = MONO(13)
    y = 52
    for colour, line in LINES:
        d.text((18, y), line, font=fnt, fill=colour)
        y += 18

    img.save("screenshots/2_agent_reasoning.png")
    print("Saved: screenshots/2_agent_reasoning.png")


# ════════════════════════════════════════════════════════════════════════════
# SCREENSHOT 3 — Raw API JSON response (like Postman / curl)
# ════════════════════════════════════════════════════════════════════════════
def make_api_response():
    W, H = 900, 560
    img  = Image.new("RGB", (W, H), DARK)
    d    = ImageDraw.Draw(img)

    rr(d, (0, 0, W, H), r=12, fill=(10, 17, 32))
    rr(d, (0, 0, W, 40), r=0, fill=SURF)
    d.ellipse((16, 12, 30, 26), fill=(255, 95, 87))
    d.ellipse((38, 12, 52, 26), fill=(254, 188, 46))
    d.ellipse((60, 12, 74, 26), fill=(40, 200, 64))

    d.text((W//2 - 130, 14), "POST  http://localhost:8000/chat", font=MONO(13), fill=WHITE)

    rr(d, (0, 40, W, 78), r=0, fill=(20, 30, 48))
    badge(d, 16,  52, "POST", (34, 197, 94), REG(11))
    d.text((82, 54), "http://localhost:8000/chat", font=MONO(14), fill=SKY)
    badge(d, W-130, 52, "200 OK", (34, 197, 94), REG(11))

    # Request panel
    rr(d, (16, 90, 430, 540), r=8, fill=(14, 22, 38), outline=BORDER, width=1)
    d.text((26, 98), "REQUEST BODY", font=REG(11), fill=MUTED)
    d.line([(26, 114), (420, 114)], fill=BORDER)
    req = '''{
  "message": "What is the weather
    in London right now?",
  "session_id": "demo_session_01"
}'''
    fnt = MONO(13)
    y = 124
    for line in req.split("\n"):
        d.text((26, y), line, font=fnt, fill=WHITE)
        y += 20

    # Response panel
    rr(d, (450, 90, W-16, 540), r=8, fill=(14, 22, 38), outline=BORDER, width=1)
    d.text((462, 98), "RESPONSE", font=REG(11), fill=MUTED)
    d.line([(462, 114), (W-26, 114)], fill=BORDER)

    RESP_LINES = [
        ("{", WHITE),
        ('  "response": "Currently in London,', WHITE),
        ('    United Kingdom:", ', WHITE),
        ('    • Temperature: 11.2°C', GRN),
        ('      (feels like 8°C)', GRN),
        ('    • Conditions: Overcast', GRN),
        ('    • Humidity: 78%', GRN),
        ('    • Wind: 24 km/h from W', GRN),
        ('    • Pressure: 1008 hPa', GRN),
        ('  Quite grey and breezy in London', WHITE),
        ('  today — typical! An umbrella and', WHITE),
        ('  a warm coat are recommended.',  WHITE),
        ('  "', WHITE),
        ('  "session_id": "demo_session_01"', SKY),
        ("}", WHITE),
    ]
    y = 124
    for line, col in RESP_LINES:
        d.text((462, y), line, font=fnt, fill=col)
        y += 20

    img.save("screenshots/3_api_response.png")
    print("Saved: screenshots/3_api_response.png")


# ════════════════════════════════════════════════════════════════════════════
# SCREENSHOT 4 — MCP Server terminal (tool registration + call)
# ════════════════════════════════════════════════════════════════════════════
def make_mcp_server():
    W, H = 1000, 500
    img  = Image.new("RGB", (W, H), DARK)
    d    = ImageDraw.Draw(img)

    rr(d, (0, 0, W, H), r=12, fill=(10, 17, 32))
    rr(d, (0, 0, W, 40), r=0, fill=SURF)
    d.ellipse((16, 12, 30, 26), fill=(255, 95, 87))
    d.ellipse((38, 12, 52, 26), fill=(254, 188, 46))
    d.ellipse((60, 12, 74, 26), fill=(40, 200, 64))
    d.text((W//2 - 130, 14), "MCP Server — python main.py", font=REG(13), fill=MUTED)

    LINES = [
        (GRN,   "Starting Weather MCP Server on http://0.0.0.0:8001/sse"),
        (MUTED, "INFO:     Started server process [9821]"),
        (MUTED, "INFO:     Uvicorn running on http://0.0.0.0:8001"),
        (MUTED, ""),
        (SKY,   "Registered MCP tools:"),
        (WHITE, "  [1] search_location         — Geocode a city name to lat/lng"),
        (WHITE, "  [2] get_current_weather     — Fetch real-time weather conditions"),
        (WHITE, "  [3] get_weather_forecast    — Fetch a 1–7 day forecast"),
        (MUTED, ""),
        (MUTED, "── Incoming MCP session from agent-backend ──────────────────────"),
        (SKY,   "TOOL CALL  search_location"),
        (MUTED, '  args: {"name": "London"}'),
        (MUTED, "  → GET geocoding-api.open-meteo.com/v1/search?name=London"),
        (GRN,   '  ← 200 OK  {"results": [{"name": "London", "country": "United Kingdom",'),
        (GRN,   '              "latitude": 51.5085, "longitude": -0.1257, ...}]}'),
        (MUTED, ""),
        (SKY,   "TOOL CALL  get_current_weather"),
        (MUTED, '  args: {"latitude": 51.5085, "longitude": -0.1257, "location_name": "London"}'),
        (MUTED, "  → GET api.open-meteo.com/v1/forecast?latitude=51.5085&longitude=-0.1257"),
        (MUTED, "          &current=temperature_2m,weather_code,wind_speed_10m,..."),
        (GRN,   '  ← 200 OK  {"current": {"temperature_2m": 11.2, "weather_code": 3,'),
        (GRN,   '              "wind_speed_10m": 24.1, "relative_humidity_2m": 78, ...}}'),
        (MUTED, ""),
        (AMB,   "Session complete. Tools returned 2 results to agent-backend."),
    ]

    fnt = MONO(13)
    y = 52
    for colour, line in LINES:
        d.text((18, y), line, font=fnt, fill=colour)
        y += 18

    img.save("screenshots/4_mcp_server.png")
    print("Saved: screenshots/4_mcp_server.png")


# ════════════════════════════════════════════════════════════════════════════
# SCREENSHOT 5 — Forecast multi-day conversation
# ════════════════════════════════════════════════════════════════════════════
def make_forecast():
    W, H = 900, 700
    img  = Image.new("RGB", (W, H), BG)
    d    = ImageDraw.Draw(img)

    # Header
    rr(d, (0, 0, W, 66), r=0, fill=SURF)
    d.line([(0, 66), (W, 66)], fill=BORDER, width=1)
    d.text((18, 12), "🌤", font=EMOJ(32), fill=WHITE)
    d.text((62, 14), "Weather AI", font=BOLD(17), fill=WHITE)
    d.text((62, 35), "LangGraph · MCP · Open-Meteo", font=REG(11), fill=MUTED)
    d.ellipse((W-80, 27, W-68, 39), fill=GRN)
    d.text((W-62, 27), "online", font=REG(12), fill=MUTED)

    rr(d, (0, 66, W, H-80), r=0, fill=(18, 28, 44))

    MSGS = [
        ("user",      "Give me a 7-day weather forecast for Paris, France"),
        ("assistant", "Here is the 7-day forecast for Paris, France 🗼\n\n"
                      "📅 Wed Apr 9:  ⛅ Partly cloudy  —  High 16°C / Low 8°C\n"
                      "📅 Thu Apr 10: ☀️ Clear           —  High 19°C / Low 9°C\n"
                      "📅 Fri Apr 11: ☀️ Mainly clear    —  High 20°C / Low 10°C\n"
                      "📅 Sat Apr 12: 🌥 Overcast        —  High 17°C / Low 11°C\n"
                      "📅 Sun Apr 13: 🌧 Light rain      —  High 14°C / Low 10°C\n"
                      "📅 Mon Apr 14: 🌧 Moderate rain   —  High 13°C / Low 9°C\n"
                      "📅 Tue Apr 15: ⛅ Partly cloudy  —  High 15°C / Low 8°C\n\n"
                      "Great weather through Friday! The weekend brings rain — pack an umbrella if you're visiting then."),
        ("user",      "What's the UV index like this week?"),
        ("assistant", "The UV index for Paris this week 🌞\n\n"
                      "Wed: UV 3 (Moderate) — Sun protection recommended\n"
                      "Thu: UV 4 (Moderate) — Sunscreen advised after 10am\n"
                      "Fri: UV 5 (Moderate) — Wear SPF 30+ outdoors\n"
                      "Sat–Tue: UV 1–2 (Low) — Cloud cover keeps it low\n\n"
                      "Thursday and Friday are the sunniest days — ideal for outdoor plans, just bring sunscreen!"),
    ]

    y = 82
    for role, text in MSGS:
        if role == "assistant":
            d.text((18, y), "🌤", font=EMOJ(22), fill=WHITE)
            y = bubble(d, img, 50, y, text, role="assistant", max_w=620)
        else:
            d.text((W-46, y), "🧑", font=EMOJ(22), fill=WHITE)
            y = bubble(d, img, 50, y, text, role="user", max_w=520)
        y += 4

    # Input area
    rr(d, (0, H-80, W, H), r=0, fill=SURF)
    d.line([(0, H-80), (W, H-80)], fill=BORDER, width=1)
    rr(d, (16, H-62, W-64, H-18), r=12, fill=SURF2, outline=BORDER, width=1)
    d.text((28, H-51), "Ask a follow-up question…", font=REG(14), fill=MUTED)
    rr(d, (W-56, H-62, W-12, H-18), r=12, fill=PRI)
    d.text((W-43, H-51), "➤", font=REG(18), fill=WHITE)

    img.save("screenshots/5_forecast_view.png")
    print("Saved: screenshots/5_forecast_view.png")


# ── Run all ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    os.makedirs("screenshots", exist_ok=True)
    make_chat_ui()
    make_terminal()
    make_api_response()
    make_mcp_server()
    make_forecast()
    print("\nAll screenshots generated in screenshots/")
