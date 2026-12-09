# 🎙️ Speech to Text (Hindi + English)

A web app that transcribes speech in real time, including sentences that mix Hindi and English (Hinglish), and stores every transcription in a PostgreSQL database with a history dashboard (create, read, update, delete).

**Live demo:** https://speech-to-text-35iq.onrender.com
**Repository:** https://github.com/SIRI2804/speech_to_text

> The live demo runs on a free server that goes to sleep when idle. The first load can take about a minute. To fit the free 512 MB memory limit, the demo uses the small `tiny` Whisper model, so accuracy is lower than a local run with `small` or `medium`.

![Screenshot](Screenshot%202026-12-09%20135435.png)

## Features

- Real-time transcription: speak into the mic and text appears every few seconds.
- Multilingual: auto-detects Hindi and English, with a Hinglish prompt so Hindi words come out in Roman letters.
- Live volume meter, so you can see that the microphone is picking you up.
- History dashboard with save, edit, and delete, stored in PostgreSQL.
- Open-source speech model that runs on the server (no paid speech API).

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, WebSocket |
| Speech to text | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (open-source Whisper, CPU, int8) |
| Database | PostgreSQL on Neon (SQLite fallback for local use) via SQLAlchemy |
| Frontend | HTML, CSS, vanilla JavaScript (Web Audio API) |
| Deployment | Docker on Render (free plan), Neon PostgreSQL |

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

Interactive API docs are available at `/docs`.

## Run locally

Requirements: Python 3.10 or newer.

```bash
git clone https://github.com/SIRI2804/speech_to_text.git
cd speech_to_text

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`):

```
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
WHISPER_MODEL=small
```

If `DATABASE_URL` is not set, the app uses a local SQLite file, so you can start without any database setup.

Start the server:

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000. The first run downloads the Whisper model.

> Microphone access works only on `localhost` or over HTTPS.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | Database connection string. `postgresql://` URLs are automatically switched to the psycopg2 driver. |
| `WHISPER_MODEL` | `small` | `tiny`, `base`, `small`, or `medium`. Larger is more accurate but slower and needs more memory. |

## Deployment

The app is deployed as a Docker web service on **Render** (free plan), with the database on **Neon** (free PostgreSQL).

1. Create a Neon project and copy its connection string.
2. On Render, choose **New + → Web Service**, connect this GitHub repository, and set the language to **Docker**.
3. Choose the **Free** instance type.
4. Add the environment variables `DATABASE_URL` (the Neon string) and `WHISPER_MODEL=tiny`.
5. Deploy. Render builds the included `Dockerfile` and serves the app over HTTPS, which the microphone requires.

To run the same image yourself:

```bash
docker build -t speech-to-text .
docker run -p 7860:7860 -e DATABASE_URL=<your-db-url> -e WHISPER_MODEL=small speech-to-text
```

## Project structure

```
speech_to_text/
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
- Accuracy for Hindi words depends on the model size. `small` or `medium` is noticeably better than `tiny`.
- On the free server (0.1 CPU), a chunk can take several seconds to transcribe, and the service sleeps after about 15 minutes without traffic.
- Possible next steps: user login, search and pagination in history, export to a text file, and Alembic migrations.
