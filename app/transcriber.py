import os
import numpy as np
from faster_whisper import WhisperModel

_model = None

# Nudges Whisper toward Hinglish (Hindi + English mix) output
PROMPT = "Hinglish conversation. Yeh ek mixed Hindi and English sentence hai, jaise meeting kal hai."


def get_model():
    global _model
    if _model is None:
        _model = WhisperModel(
            os.getenv("WHISPER_MODEL", "small"),
            device="cpu",
            compute_type="int8",
        )
    return _model


def transcribe(pcm_bytes: bytes) -> str:
    """pcm_bytes: 16 kHz, mono, int16 little-endian audio."""
    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    print(f"[stt] got {audio.size / 16000:.1f}s audio, peak volume={peak:.3f}", flush=True)

    if audio.size < 8000:  # less than 0.5 s
        return ""

    segments, info = get_model().transcribe(
        audio,
        task="transcribe",
        language=None,             # auto-detect (Hindi/English)
        beam_size=1,
        vad_filter=True,
        initial_prompt=PROMPT,
        condition_on_previous_text=False,
    )
    text = " ".join(s.text.strip() for s in segments).strip()
    print(f"[stt] language={info.language} text={text!r}", flush=True)
    return text