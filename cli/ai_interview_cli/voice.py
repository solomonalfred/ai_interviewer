from __future__ import annotations
from dataclasses import dataclass
import os, time
import json
import numpy as np
import sounddevice as sd
from vosk import Model, KaldiRecognizer


@dataclass
class VoiceConfig:
    vosk_model_path: str
    sample_rate: int = 16000
    silence_ms: int = 1200
    amplitude_threshold: float = 0.01  # очень грубый VAD

def record_and_transcribe(cfg: VoiceConfig) -> str:
    if not os.path.isdir(cfg.vosk_model_path):
        raise RuntimeError(f"Vosk model path not found: {cfg.vosk_model_path}")

    model = Model(cfg.vosk_model_path)
    rec = KaldiRecognizer(model, cfg.sample_rate)
    rec.SetWords(False)

    silence_limit = cfg.silence_ms / 1000.0
    last_voice_time = time.time()
    final_text = ""

    def callback(indata,
                 frames,
                 time_info,
                 status):
        nonlocal last_voice_time, final_text
        if status:
            pass
        data = indata[:, 0]
        amp = float(np.mean(np.abs(data)))
        if amp > cfg.amplitude_threshold:
            last_voice_time = time.time()
        pcm = (data * 32767).astype(np.int16).tobytes()
        if rec.AcceptWaveform(pcm):
            try:
                j = json.loads(rec.Result())
                txt = (j.get("text") or "").strip()
                if txt:
                    final_text += (" " + txt)
            except Exception:
                pass

    with sd.InputStream(channels=1, samplerate=cfg.sample_rate, callback=callback, dtype="float32"):
        while True:
            time.sleep(0.05)
            if (time.time() - last_voice_time) >= silence_limit:
                break
    try:

        j = json.loads(rec.FinalResult())
        txt = (j.get("text") or "").strip()
        if txt:
            final_text += (" " + txt)
    except Exception:
        pass

    return final_text.strip()
