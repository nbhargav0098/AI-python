"""Speech to text."""
import openai

from config import STT_MODEL, client
from errors import explain


def transcribe(wav_bytes):
  """Returns the text ('' if nothing was understood), or None if the request failed."""
  try:
    res = client.audio.transcriptions.create(
      model=STT_MODEL,
      file=("speech.wav", wav_bytes, "audio/wav"),
      language="en",
    )
    return res.text.strip()
  except openai.OpenAIError as e:
    print("Speech-to-text failed:", explain(e))
    return None
