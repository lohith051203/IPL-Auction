# IPL Auction RAG Chatbot

Full-stack RAG chatbot for IPL auction Q&A using:
- `FastAPI` backend
- `FAISS` vector search over `dataset/IPLPlayerAuctionData.csv`
- `OpenRouter` for LLM answer generation
- `React` frontend with IPL-themed glassmorphism UI

## Project Structure

```text
backend/
  app/
    config.py
    llm.py
    main.py
    rag.py
    schemas.py
  requirements.txt
  .env.example
frontend/
  src/
    App.jsx
    main.jsx
    styles.css
  package.json
  .env.example
dataset/
  IPLPlayerAuctionData.csv
```

## 1) Backend Setup (FastAPI + FAISS)

Use a modern Python 3 version (including 3.14) with virtual environment enabled.

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

Add your real OpenRouter key in `backend/.env`:

```env
OPENROUTER_API_KEY=your_real_key_here
```

Run backend:

```bash
uvicorn app.main:app --reload --port 8000
```

## 2) Frontend Setup (React)

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend runs on `http://localhost:5173` and calls backend via `VITE_API_BASE_URL`.

## API Endpoints

- `GET /api/health` - health check
- `POST /api/chat` - ask IPL auction question
- `POST /api/reindex` - rebuild FAISS index from CSV

Example `/api/chat` body:

```json
{
  "question": "Which team bought Aaron Finch in 2018 and for how much?"
}
```

## Security

- API keys are not hardcoded anywhere.
- Use only `.env` files (`backend/.env`, `frontend/.env`).
- `.gitignore` excludes environment files.
