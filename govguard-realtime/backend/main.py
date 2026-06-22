from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from extract import extract_entities
from database import insert_transaction, get_all_transactions, get_stats, delete_transaction
from datetime import datetime
import json
import asyncio

app = FastAPI(title="AI-GovGuard Realtime API", version="3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── WEBSOCKET MANAGER ────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        print(f"[WS] Client connected. Total: {len(self.active)}")

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)
        print(f"[WS] Client disconnected. Total: {len(self.active)}")

    async def broadcast(self, event: str, data: dict):
        message = json.dumps({"event": event, "data": data})
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()

# ─── VENDOR HISTORY ───────────────────────────────────────────────────────────
vendor_history = {
    "ABC Infra Pvt Ltd":    14,
    "XYZ Constructions":     2,
    "Gov Supplies Co":       21,
    "National Builders":     5,
    "HealthCare India Ltd":  8,
    "Roads & Bridges Corp": 16,
}


def calculate_risk(data: dict):
    risk_score = 0
    reasons = []
    amount     = data["amount"]
    vendor     = data["vendor"]
    department = data["department"]

    if amount > 2000000:
        risk_score += 4
        reasons.append("Extremely high invoice amount (> ₹20 Lakh)")
    elif amount > 500000:
        risk_score += 2
        reasons.append("High invoice amount (> ₹5 Lakh)")
    elif amount > 300000:
        risk_score += 1
        reasons.append("Moderately high invoice amount (> ₹3 Lakh)")

    past = vendor_history.get(vendor, 0)
    if past > 15:
        risk_score += 3
        reasons.append(f"Vendor flagged: {past} repeated transactions")
    elif past > 10:
        risk_score += 2
        reasons.append(f"Vendor frequent transactions ({past} records)")

    if department.lower() in ["education", "health", "healthcare"] and amount > 500000:
        risk_score += 1
        reasons.append(f"Unusually high spend for {department} dept")

    if vendor     == "Unknown Vendor":     risk_score += 2; reasons.append("Vendor identity not found")
    if department == "Unknown Department": risk_score += 1; reasons.append("Department not identified")

    if   risk_score >= 6: risk = "CRITICAL"
    elif risk_score >= 4: risk = "HIGH"
    elif risk_score >= 2: risk = "MEDIUM"
    else:                 risk = "LOW"

    return risk, risk_score, reasons


# ─── ROUTES ───────────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"status": "AI-GovGuard Realtime v3.0 is live"}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    # Send current stats immediately on connect
    try:
        stats = get_stats()
        await ws.send_text(json.dumps({"event": "stats", "data": stats}))
        while True:
            # Keep alive — ping every 20 s
            await asyncio.sleep(20)
            await ws.send_text(json.dumps({"event": "ping"}))
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception:
        manager.disconnect(ws)


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    contents = await file.read()
    text = contents.decode("utf-8", errors="ignore")

    if not text.strip():
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    data = extract_entities(text)
    risk, risk_score, reasons = calculate_risk(data)

    record = {
        "vendor":      data["vendor"],
        "department":  data["department"],
        "amount":      data["amount"],
        "date":        data["date"],
        "risk":        risk,
        "risk_score":  risk_score,
        "reason":      ", ".join(reasons) if reasons else "No anomaly detected",
        "filename":    file.filename,
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    insert_transaction(record)

    # ── BROADCAST to all live clients ──────────────────────────────
    await manager.broadcast("new_transaction", record)
    await manager.broadcast("stats", get_stats())

    return record


@app.get("/transactions")
def transactions():
    return get_all_transactions()


@app.get("/stats")
def stats():
    return get_stats()


@app.delete("/transactions/{tx_id}")
async def delete_tx(tx_id: int):
    deleted = delete_transaction(tx_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    # Broadcast updated stats after delete
    await manager.broadcast("stats", get_stats())
    await manager.broadcast("deleted", {"id": tx_id})
    return {"message": "Deleted"}
