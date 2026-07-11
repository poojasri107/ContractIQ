# ContractIQ — AI Contract Risk Analyzer

ContractIQ lets you upload any PDF contract and instantly get an AI-generated
plain-English summary, a High/Medium/Low risk rating, clause-by-clause risk
breakdown, missing-clause detection, negotiation suggestions, a contract-only
AI chat assistant, full analysis history, a dashboard — and a unique
**Contract Trust Score (0–100)** with reasons and improvement suggestions.

Stack: **HTML / CSS / vanilla JavaScript** (no Bootstrap) · **Python Flask**
REST API · **MySQL** · **Groq API (Llama 3.3)** · **PyMuPDF** for PDF text
extraction.

---

## 1. Project structure

```
ContractIQ/
├── backend/
│   ├── app.py                     # Flask app entrypoint
│   ├── config.py                  # Loads .env into a Config object
│   ├── requirements.txt
│   ├── .env.example                # Copy to .env and fill in your values
│   ├── database/
│   │   └── schema.sql             # MySQL schema (run this first)
│   ├── models/                    # SQL data-access functions
│   │   ├── user.py
│   │   ├── contract.py
│   │   ├── analysis.py
│   │   └── chat.py
│   ├── routes/                    # Flask blueprints (REST endpoints)
│   │   ├── auth_routes.py
│   │   ├── contract_routes.py
│   │   ├── chat_routes.py
│   │   └── dashboard_routes.py
│   ├── services/                  # Business logic
│   │   ├── pdf_service.py         # PyMuPDF text extraction
│   │   ├── groq_service.py        # Groq / Llama 3.3 analysis + chat
│   │   └── trust_score_service.py # Contract Trust Score calculator
│   ├── utils/
│   │   ├── db.py                  # MySQL connection pool + query helpers
│   │   └── auth_utils.py          # JWT create/verify + @token_required
│   └── uploads/                   # Uploaded PDFs are stored here
│
├── frontend/
│   ├── index.html                 # Login / Register
│   ├── dashboard.html             # Stats overview
│   ├── upload.html                # Upload + analyze a contract
│   ├── analysis.html              # Full analysis + AI chat
│   ├── history.html               # All past analyses
│   ├── css/style.css
│   └── js/
│       ├── api.js                 # Shared fetch wrapper, auth, toast, sidebar
│       ├── auth.js
│       ├── dashboard.js
│       ├── upload.js
│       ├── analysis.js
│       └── history.js
│
├── .gitignore
└── README.md
```

---

## 2. Prerequisites

- Python 3.10+
- MySQL 8.0+ (or MariaDB 10.5+)
- A free Groq API key: https://console.groq.com/keys
- Any way to serve static files for the frontend (a simple Python HTTP
  server works fine — no build step is required)

---

## 3. Backend setup

### 3.1 Create the database

Log into MySQL and run the schema file:

```bash
mysql -u root -p < backend/database/schema.sql
```

This creates a `contractiq` database with the `users`, `contracts`,
`analyses`, and `chat_messages` tables.

### 3.2 Configure environment variables

```bash
cd backend
cp .env.example .env
```

Edit `.env` and set at least:

```
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=contractiq
GROQ_API_KEY=your_groq_api_key_here
SECRET_KEY=some_long_random_string
JWT_SECRET_KEY=another_long_random_string
```

### 3.3 Install Python dependencies

It's recommended to use a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 3.4 Run the backend

```bash
python app.py
```

The API will start at **http://localhost:5000**. Verify it's alive:

```bash
curl http://localhost:5000/api/health
```

---

## 4. Frontend setup

The frontend is plain HTML/CSS/JS — no npm install or build step needed.
From the `frontend/` folder, serve it with any static server, for example:

```bash
cd frontend
python3 -m http.server 5500
```

Then open **http://localhost:5500** in your browser.

> The frontend calls the API at `http://localhost:5000/api` (see the
> `API_BASE` constant at the top of `frontend/js/api.js`). Change that
> value if your backend runs on a different host/port.

---

## 5. Using the app

1. **Register** an account on the landing page, then log in.
2. Go to **Upload Contract**, drag a PDF in (or click to browse).
   The app uploads it, extracts the text with PyMuPDF, and calls the
   Groq/Llama 3.3 model to analyze it.
3. You'll land on the **Analysis** page showing:
   - Plain-English summary, contract type, key parties
   - Overall risk level (High/Medium/Low) with reasoning
   - **Contract Trust Score** (0–100) with a breakdown of *why* it got
     that score and *how to improve it*
   - Important clauses with per-clause risk tags
   - Missing clauses and why they matter
   - Negotiation suggestions
   - An **AI chat box** that only answers using that specific contract's text
4. **Dashboard** shows aggregate stats (total contracts, average trust
   score, risk breakdown) across everything you've uploaded.
5. **Analysis History** lists every contract you've analyzed, with quick
   access to re-open or delete any of them.

---

## 6. How the Contract Trust Score works (unique feature)

`services/trust_score_service.py` computes a deterministic, explainable
0–100 score from four signals the LLM extracts from the contract:

| Signal                 | Effect on score                                             |
|-------------------------|--------------------------------------------------------------|
| Overall risk level      | High −30 / Medium −15 / Low −5 points                        |
| Missing clauses         | −3 to −6 points per missing clause (critical clauses cost more), capped at −35 |
| Clause fairness score   | LLM-scored 0–100 fairness, weighted around a neutral 50 baseline |
| Contract completeness   | LLM-scored 0–100 completeness, weighted around a neutral 50 baseline |

The final score is clamped to 0–100 and returned together with:
- **`trust_reasons`** — a human-readable explanation of every deduction/boost
- **`trust_suggestions`** — concrete actions to raise the score (e.g. "add a
  limitation of liability clause", "renegotiate one-sided termination rights")

This keeps the score fast, deterministic and fully explainable, rather than
being a second opaque LLM call.

---

## 7. REST API reference

All endpoints are prefixed with `/api`. Protected endpoints require
`Authorization: Bearer <token>` (the token returned from login/register).

| Method | Endpoint                          | Description                              |
|--------|------------------------------------|-------------------------------------------|
| POST   | `/auth/register`                  | Create an account                         |
| POST   | `/auth/login`                     | Log in, returns a JWT                     |
| GET    | `/auth/me`                        | Get current user (protected)              |
| POST   | `/contracts/upload`               | Upload a PDF (multipart `file`) (protected)|
| POST   | `/contracts/<id>/analyze`         | Run AI analysis + trust score (protected) |
| GET    | `/contracts`                      | List all of the user's contracts (protected) |
| GET    | `/contracts/<id>`                 | Get one contract + its latest analysis (protected) |
| DELETE | `/contracts/<id>`                 | Delete a contract (protected)              |
| GET    | `/contracts/<id>/chat`            | Get chat history for a contract (protected)|
| POST   | `/contracts/<id>/chat`            | Send a chat message (protected)            |
| GET    | `/dashboard/stats`                | Aggregate dashboard stats (protected)      |
| GET    | `/health`                         | Health check (public)                      |

---

## 8. Notes & troubleshooting

- **"GROQ_API_KEY is not set"** — make sure `.env` exists (copied from
  `.env.example`) inside `backend/` and contains a real key.
- **"No extractable text was found in this PDF"** — the PDF is a scanned
  image with no text layer. ContractIQ extracts real text via PyMuPDF; it
  does not perform OCR.
- **CORS errors in the browser console** — confirm the backend is running
  and `CORS_ORIGINS` in `.env` allows your frontend's origin (`*` by default).
- **MySQL access denied** — double check `DB_USER` / `DB_PASSWORD` /
  `DB_NAME` in `.env` match a real MySQL user with privileges on the
  `contractiq` database.
- Uploaded PDFs are stored under `backend/uploads/`. Deleting a contract
  also removes its stored file.

---

## 9. Security notes for production use

This project is built for learning/demo purposes. Before deploying publicly:
- Set strong, unique `SECRET_KEY` / `JWT_SECRET_KEY` values.
- Restrict `CORS_ORIGINS` to your actual frontend domain.
- Serve over HTTPS and put the Flask app behind a production WSGI server
  (e.g. gunicorn) and reverse proxy (e.g. nginx).
- Add rate limiting to the auth and chat endpoints.
