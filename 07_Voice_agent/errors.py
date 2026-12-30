"""Turns OpenAI errors into short, readable messages."""
import openai


def explain(e):
  # order matters: specific errors first, general ones last
  if isinstance(e, openai.AuthenticationError):
    return "API key is wrong or missing. Check OPENAI_API_KEY in your .env"
  if isinstance(e, openai.RateLimitError):
    return "Rate limit reached or no credit left. Check your OpenAI billing"
  if isinstance(e, openai.APIConnectionError):    # includes timeouts
    return "Could not reach OpenAI. Check your internet connection"
  if isinstance(e, openai.APIStatusError):
    return f"OpenAI returned an error ({e.status_code}): {e.message}"
  return f"Unexpected OpenAI error: {e}"
