import os
import time
from functools import lru_cache
from faster_whisper import WhisperModel
import av
import numpy as np

STT_MODEL = os.getenv("STT_MODEL", "large-v3-turbo")

@lru_cache
def load_model() -> WhisperModel:
    return WhisperModel(STT_MODEL, device="cpu", compute_type="int8")

def decode(audio) -> np.ndarray:
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(audio, mode="r") as container:
        for frame in container.decode(audio=0):
            chunks += [f.to_ndarray() for f in resampler.resample(frame)]
    chunks += [f.to_ndarray() for f in resampler.resample(None)]
    return np.concatenate(chunks, axis=1).flatten().astype(np.float32) / 32768.0

def transcribe(audio) -> dict:
    start = time.perf_counter()
    segments, info = load_model().transcribe(decode(audio), language="fr", vad_filter=True)
    text = " ".join(segment.text.strip() for segment in segments)
    return {"text": text, "audio_s": round(info.duration, 1),
            "latency_s": round(time.perf_counter() - start, 1), "model": STT_MODEL}