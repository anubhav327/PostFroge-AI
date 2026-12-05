# PostForge AI — Autonomous LangGraph LinkedIn Content & Research Studio

A full-stack, stateful multi-agent AI application that researches live web trends, drafts high-engagement LinkedIn posts, runs an iterative LLM quality-assurance loop until approved, and persists all generated drafts in PostgreSQL with full CRUD management.

**Live Application:** `https://<your-render-service>.onrender.com`  
**Interactive API Docs (Swagger):** `https://<your-render-service>about:sanitized`

---

## Multi-Agent Workflow Architecture

```text
[START] ──▶ [Writer Agent (Groq)] ──(tool_calls?)──▶ [Tavily Web Search]
                  ▲                                         │
                  │                                         ▼
        (REJECTED + Feedback) ◀── [Reviewer Agent (Mistral)] ◀── [Extract Draft]
                                         │
                                    (APPROVED)
                                         ▼
                             [Save to PostgreSQL] ──▶ [END]
```

---

## Tech Stack
* **Agent Orchestration:** LangGraph (`StateGraph`, conditional routing, `ToolNode`, `add_messages`)
* **LLMs & Tools:** Groq (`openai/gpt-oss-120b` for research & drafting), Mistral AI (`ministral-3b-latest` for editorial review), Tavily Search API
* **Backend & Validation:** Python 3.12, FastAPI, Uvicorn, Pydantic V2
* **Database & ORM:** PostgreSQL (Cloud-hosted on Neon), SQLAlchemy (`psycopg` 3)
* **Frontend:** HTML5, CSS3, Vanilla JavaScript (`fetch` API)
* **DevOps & Deployment:** Docker, Docker Compose, Render Cloud

---

## Key Features
* **Autonomous Web Research:** Evaluates whether a topic requires current statistics or news and dynamically invokes Tavily Search before writing.
* **Self-Correcting Editorial Loop:** A dedicated Reviewer agent evaluates every draft against 7 strict criteria (hook strength, single clear takeaway, skimmability, 150–200 word target, human tone, closing CTA, zero hashtags) and routes rejected drafts back with actionable feedback (up to 3 attempts).
* **Full PostgreSQL CRUD Persistence:** Automatically saves every generated post (`POST /generate`), lists historical drafts (`GET /posts`), edits drafts in-place (`PUT /posts/{id}`), and deletes records (`DELETE /posts/{id}`).
* **Production Containerization:** Packaged with a multi-service `docker-compose.yml` (FastAPI + PostgreSQL 16) for local development and a slim Docker image for Render deployment.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the PostForge AI web studio interface |
| `GET` | `/LinkdInPost` | Health-check endpoint verifying service status |
| `POST` | `/generate` | Triggers the LangGraph research + review pipeline and saves the post to PostgreSQL |
| `GET` | `/posts` | Retrieves all saved LinkedIn posts ordered by newest first |
| `PUT` | `/posts/{post_id}` | Updates the draft text of an existing post in PostgreSQL |
| `DELETE` | `/posts/{post_id}` | Permanently deletes a post record from PostgreSQL |

---

## Local Setup & Execution

### Option 1: Run via Docker Compose (Recommended)
1. Clone the repository:
   ```bash
   git clone https://github.com<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```
2. Create a `.env` file with your API keys:
   ```env
   GROQ_API_KEY=your_groq_api_key
   MISTRAL_API_KEY=your_mistral_api_key
   TAVILY_API_KEY=your_tavily_api_key
   ```
3. Launch FastAPI and PostgreSQL together:
   ```bash
   docker compose up --build
   ```
4. Open `http://127.0.0.1:8002` in your browser.

### Option 2: Run Locally with Python
1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Add your database URL and API keys to `.env`:
   ```env
   DATABASE_URL=postgresql+psycopg://postgres:your_password@localhost:5432/linkedin_posts_db
   GROQ_API_KEY=your_groq_api_key
   MISTRAL_API_KEY=your_mistral_api_key
   TAVILY_API_KEY=your_tavily_api_key
   ```
3. Start the server:
   ```bash
   uvicorn app:app --reload
   ```
4. Open `http://127.0.0.1:8000` in your browser.