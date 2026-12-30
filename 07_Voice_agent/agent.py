"""The LLM brain: conversation history and the tool-calling loop."""
import json
import time

from config import LLM_MODEL, MAX_TOOL_ROUNDS, client
from prompts import SYSTEM_PROMPT
from tools import TOOLS, available_tools

history = [{"role": "system", "content": SYSTEM_PROMPT}]


def run_tool(call):
  """Runs one tool the model asked for. Errors are returned as text so the model can still answer."""
  name = call.function.name
  if name not in available_tools:
    return f"Tool error: unknown tool {name}"
  try:
    args = json.loads(call.function.arguments)
    return available_tools[name](**args)
  except Exception as e:
    return f"Tool error: {e}"


def think(user_text):
  start = len(history)
  history.append({"role": "user", "content": user_text})

  try:
    for round_number in range(1, MAX_TOOL_ROUNDS + 1):
      t0 = time.perf_counter()
      res = client.chat.completions.create(model=LLM_MODEL, messages=history, tools=TOOLS)
      print(f"[llm call {round_number}] {time.perf_counter() - t0:.2f}s")
      msg = res.choices[0].message

      if not msg.tool_calls:                  # the model has its final answer
        history.append({"role": "assistant", "content": msg.content})
        return msg.content

      history.append(msg)                     # keep the model's tool request
      for call in msg.tool_calls:
        t0 = time.perf_counter()
        result = run_tool(call)
        print(f"[tool] {call.function.name}({call.function.arguments}) -> {result}  ({time.perf_counter() - t0:.2f}s)")
        history.append({"role": "tool", "tool_call_id": call.id, "content": result})
  except Exception:
    del history[start:]       # undo this turn so a half-finished tool call can't break later turns
    raise

  del history[start:]         # too many rounds: drop this turn
  return "Sorry, something went wrong."
