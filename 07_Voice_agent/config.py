"""Settings and the shared OpenAI client."""
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(timeout=20, max_retries=2)   # give up after 20s, retry brief failures twice

# models
STT_MODEL = "gpt-4o-mini-transcribe"
LLM_MODEL = "gpt-4.1-mini"

# recording
SAMPLE_RATE = 16000
FRAME_MS = 30
FRAME = SAMPLE_RATE * FRAME_MS // 1000
PAUSE_THRESHOLD = 2      # seconds of silence that ends your turn
MAX_SECONDS = 30

# LLM
MAX_TOOL_ROUNDS = 5     # stop the tool loop after this many rounds

# speech output (macOS `say` voice)
TTS_VOICE = "Rishi"
