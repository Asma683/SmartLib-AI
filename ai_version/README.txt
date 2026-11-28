AI VERSION - University Library chatbot (real AI)

HOW IT WORKS
- data.js     : ONE data source: 217 books (title, author, category, year, ISBN, description, availability),
                10 categories, 38 FAQ entries (with keywords), hours, rules, rooms. Edit it to change everything.
- server.py   : Flask backend. Puts data.js into the system prompt and calls the Google Gemini API
                (model gemini-2.5-flash, change with the MODEL env var). The API key stays on the server.
- index.html  : the website. It sends the conversation to /api/chat. If the server/AI is not
                available, it automatically uses its built-in rule-based engine (works on GitHub Pages).

RUN WITH AI (needs a Gemini API key from https://aistudio.google.com/apikey)
  pip install -r requirements.txt
  set GEMINI_API_KEY=your_key        (PowerShell: $env:GEMINI_API_KEY="your_key")
  python server.py                      then open http://127.0.0.1:5000

RUN WITHOUT AI: double-click index.html (rule-based answers only).
NEVER put the API key in index.html or upload it to GitHub.

BOOK COVERS
- Every book has its own generated cover (category colours + pattern), shown instantly.
- With internet, real covers are loaded on top from Open Library (by ISBN, else by title+author) and cached
  in the browser. If a real cover is not found, the generated cover stays. Set LIVE_COVERS=false in index.html to disable.
- ISBNs: 57 books have one (checked with the ISBN-13 check digit); the others are left empty on purpose.
  Years are approximate first-publication years. VERIFY both before submitting. All availability/copies are sample data.

FOLLOW-UP QUESTIONS
- AI mode (Gemini): the last 16 messages are sent every time, so the model understands "it", "that book", "and for teachers?".
- Built-in engine (no AI): it remembers the last book, the last list and the last topic, so you can ask:
    "books on cybersecurity" -> "show more" -> "the third one" -> "who wrote it?" -> "is it available?" -> "similar books"
    "books on physics" -> "only available ones" -> "newer than 2000" -> "what about mathematics"
    "how long can a student keep a book" -> "and for teachers?" -> "how many books?"
    "is the library open on Sunday" -> "and on Friday?"      "fine for 7 days late" -> "and 10 days?"
    "room for 10 people" -> "and for 20?"
