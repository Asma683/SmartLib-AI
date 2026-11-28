"""server.py - AI backend for the Library chatbot (Flask + Google Gemini API).
Run:  pip install -r requirements.txt
      set GEMINI_API_KEY=your_key      (PowerShell: $env:GEMINI_API_KEY="your_key")
      python server.py   ->  http://127.0.0.1:5000
Without a key the site still works with its built-in rule-based engine.
The key stays on the server (environment variable); it is NEVER put in the web page."""
import json, os, pathlib
import requests
from flask import Flask, jsonify, request, send_from_directory

BASE = pathlib.Path(__file__).parent
# Model names change over time: see https://ai.google.dev/gemini-api/docs/models
# If you get a "model not found" error, set another one:  set MODEL=gemini-2.5-flash
MODEL = os.getenv("MODEL", "gemini-2.5-flash")
API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"


def load_library():
    """data.js holds `window.LIB = {...};` -> one data source for site and AI."""
    txt = (BASE / "data.js").read_text(encoding="utf-8")
    return json.loads(txt.split("=", 1)[1].strip().rstrip(";"))


LIB = load_library()

# Knowledge injection: the library data is placed in the system prompt, so the model
# answers from OUR data instead of inventing facts (a simple form of RAG).
CATS = {c["id"]: c["name"] for c in LIB["categories"]}
CATALOG = "\n".join(
    f'{b["id"]} | {b["title"]} | {b["author"]} | {CATS[b["category"]]} | {b["year"]} | ISBN {b["isbn"] or "n/a"} | '
    f'{"ON LOAN" if b["on_loan"] else "available"} ({b["copies"]} copies) | {b["description"]}' for b in LIB["books"])
INFO = {k: v for k, v in LIB.items() if k not in ("books", "categories", "faq")}
FAQ = "\n".join(f'Q: {f["q"]} -> A: {f["a"]}' for f in LIB["faq"])

# Knowledge injection (simple RAG): the catalogue, rules and FAQ are placed in the system prompt,
# so the model answers from OUR data instead of inventing facts.
SYSTEM = f"""You are the friendly assistant of the {LIB['name']}.
Answer ONLY with the LIBRARY DATA below. If the answer is not in the data, say you do not
know and suggest asking the loan desk. Never invent books, ISBNs, hours, rules or prices.
Keep answers short and student-friendly (1-5 sentences). Reply in the user's language (English, French, Arabic or Algerian Darija).
Students may search books by title, author, category, year or ISBN: list matching books with title, author, year and whether each is available or on loan (max 6, then say how many more exist).
Use the conversation history to understand follow-up questions (for example "it", "that book", "the second one", "and for teachers?", "what about Friday?").
Hours are [open, close] in 24h format; days missing from hours are closed.

LIBRARY INFO (JSON):
{json.dumps(INFO, ensure_ascii=False)}

FAQ AND POLICIES:
{FAQ}

BOOK CATALOGUE (id | title | author | category | year | ISBN | status | description):
{CATALOG}"""

app = Flask(__name__, static_folder=None)


@app.get("/")
def index():
    return send_from_directory(BASE, "index.html")


@app.get("/data.js")
def data():
    return send_from_directory(BASE, "data.js")


def clean(messages):
    """Keep the last 16 valid messages; the conversation must start with a user message."""
    out = [{"role": m["role"], "content": str(m["content"])[:1000]}
           for m in messages if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")]
    out = out[-16:]
    while out and out[0]["role"] != "user":
        out.pop(0)
    return out


def ask_gemini(messages):
    """Call Gemini. The REST API is stateless: we send the whole conversation each time.
    Gemini roles are 'user' and 'model' (not 'assistant')."""
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user" if m["role"] == "user" else "model",
                      "parts": [{"text": m["content"]}]} for m in messages],
        "generationConfig": {"maxOutputTokens": 2048, "temperature": 0.3},
    }
    r = requests.post(URL, headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
                      json=body, timeout=30)
    r.raise_for_status()
    parts = r.json()["candidates"][0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise ValueError("empty answer from the model")   # the website then uses its built-in engine
    return text


@app.post("/api/chat")
def chat():
    if not API_KEY:
        return jsonify({"error": "AI not configured"}), 503
    messages = clean((request.get_json(silent=True) or {}).get("messages", []))
    if not messages:
        return jsonify({"error": "empty"}), 400
    try:
        return jsonify({"answer": ask_gemini(messages)})
    except Exception as e:
        print("AI error:", e)
        if getattr(e, "response", None) is not None:
            print("Gemini response:", e.response.text[:2000])  # diagnostic only; never print the API key
        return jsonify({"error": "AI error"}), 502


if __name__ == "__main__":
    print("AI mode:", f"ON ({MODEL})" if API_KEY else "OFF (no GEMINI_API_KEY) - rule-based fallback")
    app.run()
