# 🌿 FarmSense Backend

FastAPI (Python) backend powered by **Groq** — a free, fast AI provider (no credit card needed).
The frontend (`public/index.html`, `public/login.html`) is unchanged and served by the same app.

---

## Quick Start

### 1. Create a virtual environment and install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Get your free Groq API key
1. Go to **https://console.groq.com/keys**
2. Sign in with Google or GitHub (free)
3. Click **"Create API Key"**
4. Copy the key

### 3. Add key to `.env`
```bash
cp .env.example .env
```
Then edit `.env`:
```
PORT=3000
JWT_SECRET=some-long-random-string
GROQ_API_KEY=gsk_your_actual_key_here
```

### 4. Start the server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 3000
# or use the PORT from .env:
python -m app.main
```

Open **http://localhost:3000** — the frontend is served automatically.
Keep port 3000 (or set `PORT`) because the frontend calls the same origin.

---

## AI Models Used

| Task | Model | Notes |
|---|---|---|
| Text (advisory, market, tasks) | `llama-3.3-70b-versatile` | Very fast, high quality |
| Image analysis | `meta-llama/llama-4-scout-17b-16e-instruct` | Groq vision model |

---

## API Endpoints

All JSON bodies are limited to 20MB. CORS allows `*`.

### `GET /health`
```json
{ "status": "ok", "db": "json-file", "ai": "groq" }
```

### `POST /auth/signup`
Body: `{ email, password, firstName, lastName, state }` -> 201 `{ token, user }`.
400 if email/password missing or password < 8 chars. 409 if email exists.

### `POST /auth/login`
Body: `{ email, password }` -> `{ token, user }`. 401 on bad email/password.

### `GET /auth/me` (Bearer token)
-> `{ user }`; 404 if not found. User shape: `{ uid, email, firstName, lastName, displayName, state }`.

### `GET /produce`, `POST /produce`, `DELETE /produce/{id}` (Bearer token)
`POST` body: `{ name, quantity }` -> 201 `{ item }`.
`DELETE` -> `{ message: "Deleted" }`. Users only see and delete their own items.

### `POST /generateContent` — used by frontend dashboard
```json
{ "contents": [{ "parts": [{ "text": "Your prompt" }] }] }
```
Also accepts OpenAI-style `{ "messages": [{ "role": "user", "content": "..." }] }`.
Returns `{ candidates: [{ content: { parts: [{ text }] } }] }`.

### `POST /advisory`
```json
{ "question": "My wheat has yellow leaves, what should I do?", "crop": "Wheat" }
```
-> `{ advice }`. 400 if `question` is missing.

### `POST /market`
```json
{ "crop": "Rice" }
```
-> `{ insights }`. 400 if `crop` is missing.

### `POST /tasks`
```json
{ "crop": "Cotton" }
```
-> `{ tasks: [...] }`, or `{ raw }` if the AI reply is not JSON. 400 if `crop` is missing.

### `POST /image/analyze`
JSON: `{ "image": "<base64>", "mimeType": "image/jpeg" }`
or multipart form file field `image`.
-> `{ diagnosis }`. 400 if image missing. 413 if the image is over 10MB.

### Error responses
JSON shape `{ error, detail? }`.
- 503: `GROQ_API_KEY` is missing
- 429: Groq rate limit
- 502: other Groq errors
- 413: image over 10MB

---

## Project Structure

```
.
├── app/
│   ├── main.py          # FastAPI app, middleware, static pages, error handlers
│   ├── config.py        # env loading, paths, constants
│   ├── db.py            # JSON-file storage (data/users.json, data/produce.json)
│   ├── security.py      # HS256 JWT sign/verify + auth dependency
│   ├── groq_client.py   # Groq API wrapper (text + vision)
│   ├── helpers.py       # JSON body helper
│   ├── errors.py        # ApiError / GroqError + JSON error responses
│   └── routes/
│       ├── auth.py      # /auth/signup, /auth/login, /auth/me
│       ├── produce.py   # /produce
│       ├── health.py    # /health
│       └── ai.py        # /generateContent, /advisory, /market, /tasks, /image/analyze
├── data/
│   ├── users.json       # existing users (same hash/salt format as before)
│   └── produce.json     # produce listings
├── public/
│   ├── index.html       # Frontend (unchanged)
│   └── login.html       # Login page (unchanged)
├── .env.example
├── requirements.txt
└── firestore.rules
```

Passwords are stored as `sha256(salt + password)` hex with a random 16-byte hex salt.
JWTs are HS256 signed with `JWT_SECRET` and last 7 days.

---

## Groq Free Tier Limits

Groq's free tier is generous:
- **6,000 requests/day** per model
- **30 requests/minute**
- No credit card required
- Resets daily

If you hit rate limits, wait ~1 minute and retry.
