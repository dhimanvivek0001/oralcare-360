"""A pretend email service provider (like Salesforce Marketing Cloud or SendGrid) for testing.
- Fails ~15% of requests with HTTP 503 (like real providers under load)
- Honours an Idempotency-Key header: the same key twice = the SAME message, never a second email
Run:  uvicorn mock_esp:app --port 8001
"""
import random
import uuid
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="Mock Email Provider")
FAILURE_RATE = 0.15
sent = {}                      # idempotency key -> message (in memory: restarts empty)


@app.post("/send")
async def send(request: Request, idempotency_key: str = Header(...)):
    if idempotency_key in sent:                                    # retry of something we already sent
        return {"message_id": sent[idempotency_key]["message_id"], "duplicate": True}
    if random.random() < FAILURE_RATE:
        return JSONResponse(status_code=503, content={"error": "provider temporarily unavailable"})
    body = await request.json()
    sent[idempotency_key] = {"message_id": f"msg_{uuid.uuid4().hex[:12]}", **body}
    return {"message_id": sent[idempotency_key]["message_id"], "duplicate": False}


@app.get("/stats")
def stats():
    return {"emails_sent": len(sent)}
