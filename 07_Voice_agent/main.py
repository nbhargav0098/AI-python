"""Voice agent: mic -> speech to text -> LLM (+ tools) -> speech.

Run:  python 07_Voice_agent/main.py
"""
import openai
import sounddevice as sd

from agent import think
from audio import record_until_silence, to_wav_bytes
from errors import explain
from stt import transcribe
from timing import timed
from tts import speak


EXIT_WORDS = {"goodbye", "bye", "exit", "quit"}


def main():
  print("Voice agent ready. Say 'goodbye' to quit, or press Ctrl+C.")
  try:
    while True:
      try:
        audio = record_until_silence()
      except sd.PortAudioError as e:
        print("Microphone problem:", e)
        print("Check the mic is connected and macOS has allowed microphone access.")
        break

      if audio is None:
        continue                              # heard nothing, listen again

      times = {}
      with timed("stt", times):
        text = transcribe(to_wav_bytes(audio))
      if text is None:
        continue                              # request failed, error already printed
      if text == "":
        print("could not understand the audio, try again")
        continue
      print("you said:", text)

      if text.lower().strip(" .!?") in EXIT_WORDS:
        speak("Goodbye!")
        break

      try:
        with timed("llm", times):
          reply = think(text)
      except openai.OpenAIError as e:
        print("LLM failed:", explain(e))
        continue

      print("assistant:", reply)
      with timed("speak", times):
        speak(reply)

      # time from "you stopped talking" until the assistant starts speaking = stt + llm
      # (the silence wait before recording ended comes on top of this)
      print(f"⏱ stt {times['stt']:.2f}s | llm+tools {times['llm']:.2f}s | "
            f"first sound after {times['stt'] + times['llm']:.2f}s | speaking {times['speak']:.2f}s")
  except KeyboardInterrupt:
    print("\nbye")


if __name__ == "__main__":
  main()
