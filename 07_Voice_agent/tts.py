"""Text to speech using the macOS `say` command."""
import subprocess

from config import TTS_VOICE


def speak(text):
  if not text:
    return
  try:
    subprocess.run(["say", "-v", TTS_VOICE, text])
  except FileNotFoundError:
    print("Cannot speak: the 'say' command was not found (it only exists on macOS)")
