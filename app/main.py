import asyncio
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import models, schemas
from .db import engine, get_db
from .transcriber import transcribe, get_model

models.Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Load the Whisper model once at startup so the first request is fast
    await asyncio.to_thread(get_model)
    yield


app = FastAPI(title="Speech to Text", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def home():
    return FileResponse("static/index.html")


# ---------- CRUD ----------
@app.post("/api/transcriptions", response_model=schemas.TranscriptionOut)
def create(payload: schemas.TranscriptionIn, db: Session = Depends(get_db)):
    obj = models.Transcription(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/transcriptions", response_model=List[schemas.TranscriptionOut])
def list_all(db: Session = Depends(get_db)):
    return db.query(models.Transcription).order_by(models.Transcription.id.desc()).all()


@app.get("/api/transcriptions/{tid}", response_model=schemas.TranscriptionOut)
def get_one(tid: int, db: Session = Depends(get_db)):
    obj = db.get(models.Transcription, tid)
    if not obj:
        raise HTTPException(404, "Not found")
    return obj


@app.put("/api/transcriptions/{tid}", response_model=schemas.TranscriptionOut)
def update(tid: int, payload: schemas.TranscriptionUpdate, db: Session = Depends(get_db)):
    obj = db.get(models.Transcription, tid)
    if not obj:
        raise HTTPException(404, "Not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return obj


@app.delete("/api/transcriptions/{tid}")
def delete(tid: int, db: Session = Depends(get_db)):
    obj = db.get(models.Transcription, tid)
    if not obj:
        raise HTTPException(404, "Not found")
    db.delete(obj)
    db.commit()
    return {"deleted": tid}


# ---------- Real-time transcription ----------
# 16 kHz * 2 bytes (int16) * 5 seconds. Longer chunks = better accuracy,
# shorter chunks = faster text. 3 to 5 seconds is a good range.
CHUNK_BYTES = 16000 * 2 * 5


@app.websocket("/ws/transcribe")
async def ws_transcribe(ws: WebSocket):
    await ws.accept()
    buffer = bytearray()
    try:
        while True:
            msg = await ws.receive()

            if msg.get("type") == "websocket.disconnect":
                break

            if msg.get("bytes") is not None:
                buffer.extend(msg["bytes"])
                if len(buffer) >= CHUNK_BYTES:
                    chunk, buffer = bytes(buffer), bytearray()
                    text = await asyncio.to_thread(transcribe, chunk)
                    if text:
                        await ws.send_json({"type": "partial", "text": text})

            elif msg.get("text") == "stop":
                if buffer:
                    text = await asyncio.to_thread(transcribe, bytes(buffer))
                    if text:
                        await ws.send_json({"type": "partial", "text": text})
                    buffer = bytearray()
                await ws.send_json({"type": "done"})
    except (WebSocketDisconnect, RuntimeError):
        pass
