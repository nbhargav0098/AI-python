"""Microphone recording and audio formatting."""
import io
import wave

import numpy as np
import sounddevice as sd

from config import FRAME, FRAME_MS, MAX_SECONDS, PAUSE_THRESHOLD, SAMPLE_RATE


def rms(frame):
  return float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))


def record_until_silence():
  frames, speaking, silent = [], False, 0
  silence_limit = int(PAUSE_THRESHOLD * 1000 / FRAME_MS)
  max_frames = MAX_SECONDS * 1000 // FRAME_MS

  with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=FRAME) as mic:
    noise = [rms(mic.read(FRAME)[0]) for _ in range(16)]
    threshold = max(300.0, float(np.mean(noise)) * 3)
    print("speak something...")

    while len(frames) < max_frames:
      data, _ = mic.read(FRAME)
      loud = rms(data) > threshold
      if not speaking:
        if loud:
          speaking = True
          frames.append(data)
      else:
        frames.append(data)
        silent = 0 if loud else silent + 1
        if silent >= silence_limit:
          break

  return np.concatenate(frames) if frames else None


def to_wav_bytes(audio):
  buf = io.BytesIO()
  with wave.open(buf, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SAMPLE_RATE)
    w.writeframes(audio.tobytes())
  return buf.getvalue()
