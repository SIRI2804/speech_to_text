---
title: Speech to Text
emoji: 🎙️
colorFrom: purple
colorTo: pink
sdk: docker
app_port: 7860
---

# 🎙️ Speech to Text (Hindi + English)

A web app that transcribes speech in real time, including sentences that mix Hindi and English (Hinglish), and stores every transcription in a database with a full history dashboard (create, read, update, delete).

**Live demo:** `<add your deployed link here>`
**Repository:** `<add your GitHub link here>`

![Screenshot](screenshot.png)

## Features

- Real-time transcription: speak into the mic and text appears every few seconds.
- Multilingual: auto-detects Hindi and English, with a Hinglish prompt so words come out in Roman letters.
- Live volume meter, so you can see that the microphone is picking you up.
- History dashboard with save, edit, and delete.
- Open-source speech model that runs on your own server (no paid API).

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, WebSocket |
| Speech to text | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (open-source Whisper, CPU, int8) |
| Database | PostgreSQL (SQLite fallback for local use) via SQLAlchemy |
| Frontend | HTML, CSS, vanilla JavaScript (Web Audio API) |
| Deployment | Docker, Hugging Face Spaces, Neon PostgreSQL |

## How it works

1. The browser captures microphone audio with the Web Audio API and converts it to 16 kHz mono PCM.
2. The audio is streamed to the server over a WebSocket (`/ws/transcribe`).
3. The server collects about 5 seconds of audio at a time and runs it through faster-whisper.
4. The transcribed text is sent back over the same WebSocket and appended to the text box.
5. When you press **Save to history**, the text is stored through the REST API in the database.

```
Browser mic -> WebSocket -> FastAPI -> faster-whisper -> text -> Browser
                                  \-> REST API -> PostgreSQL (history)
```

## API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/transcriptions` | Create a transcription |
| GET | `/api/transcriptions` | List all, newest first |
| GET | `/api/transcriptions/{id}` | Get one |
| PUT | `/api/transcriptions/{id}` | Update title or text |
| DELETE | `/api/transcriptions/{id}` | Delete |
| WS | `/ws/transcribe` | Stream audio, receive text |

Interactive docs are available at `/docs`.

## Run locally

Requirements: Python 3.10 or newer.

```bash
git clone <your-repo-url>
cd speech-to-text

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```
DATABASE_URL=postgresql://user:password@localhost:5432/stt
WHISPER_MODEL=small
```

If `DATABASE_URL` is not set, the app uses a local SQLite file, so you can start without installing PostgreSQL.

Start the server:

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000. The first run downloads the Whisper model.

> Microphone access works only on `localhost` or over HTTPS.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | Database connection string |
| `WHISPER_MODEL` | `small` | `tiny`, `base`, `small`, or `medium`. Larger is more accurate but slower. |

## Deploy with Docker

```bash
docker build -t speech-to-text .
docker run -p 7860:7860 -e DATABASE_URL=<your-db-url> speech-to-text
```

The deployed version uses Hugging Face Spaces (Docker SDK) with a Neon PostgreSQL database. Set `DATABASE_URL` as a secret in the Space settings.

## Project structure

```
speech-to-text/
├── app/
│   ├── main.py          # FastAPI app, CRUD routes, WebSocket
│   ├── db.py            # Database engine and session
│   ├── models.py        # SQLAlchemy model
│   ├── schemas.py       # Pydantic schemas
│   └── transcriber.py   # faster-whisper wrapper
├── static/
│   └── index.html       # Frontend
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Known limitations and ideas

- Audio is processed in fixed 5-second chunks, so a word can occasionally be split across two chunks. A smarter approach is to cut chunks at pauses using voice-activity detection.
- Accuracy for Hindi words depends on the model size. `small` or `medium` is noticeably better than `base`.
- On a CPU-only server, a long chunk can take a few seconds to transcribe.
- Possible next steps: user login, search and pagination in history, export to a text file, and Alembic migrations.
