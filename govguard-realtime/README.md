# 🛡️ AI-GovGuard v3.0 — Real-Time Full Stack

## Tech Stack
- **Backend**: Python + FastAPI + WebSockets
- **Database**: SQLite (auto-created)
- **Frontend**: Pure HTML/CSS/JS — no build step

## Real-Time Features
- WebSocket connection on `/ws`
- Dashboard stats update instantly when any invoice is uploaded
- Live transaction feed shows new invoices as they arrive
- History table updates automatically — no refresh needed
- Delete broadcasts to all connected browsers instantly
- Auto-reconnects if connection drops

## Run

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Then open `frontend/index.html` in your browser.

## API Routes
| Method | Route | Description |
|--------|-------|-------------|
| GET    | /     | Health check |
| WS     | /ws   | WebSocket real-time stream |
| POST   | /upload | Analyze invoice + broadcast |
| GET    | /transactions | All records |
| GET    | /stats | Aggregated stats |
| DELETE | /transactions/{id} | Delete + broadcast |
