# AI Agent Notes

Notes built around the code in this folder ([agent.py](agent.py) and [tools.py](tools.py)).

---

## 1. What is an AI agent?

A plain LLM call is one question in, one answer out. It only knows what it learned in training, so it can't check today's weather or run code.

An **AI agent** is an LLM placed in a **loop** that can:

1. **Think** about the task (plan the steps).
2. **Act** by calling tools (APIs, functions, search, code).
3. **Observe** the tool results.
4. **Repeat** until it has a final answer.

> Agent = LLM + tools + loop + memory (message history)

| | Plain LLM call | Agent |
|---|---|---|
| Calls | One | Many, in a loop |
| Live data | No | Yes, through tools |
| Decides next step | No | Yes |
| Example | "What is 2+2?" | "What's the weather in Bangalore?" |

---

## 2. The four parts of an agent

1. **Model (the brain):** decides what to do next (`gpt-4o-mini` here, through OpenRouter).
2. **System prompt (the rules):** tells the model its role, the allowed steps, the JSON format, and the tools it can use.
3. **Tools (the hands):** normal Python functions, such as `weather_tool(city)` in `tools.py`.
4. **Loop + memory (the glue):** a `while True` loop and the `messages_history` list. Every reply and every tool result is appended, so the model sees everything that has happened so far.

---

## 3. The step flow used in this project

The model replies in JSON, one step at a time:

```
START  ->  PLAN (one or more)  ->  TOOL  ->  OBSERVE  ->  PLAN  ->  OUTPUT
```

| Step | Who produces it | Meaning |
|---|---|---|
| `START` | Model | Understands what the user asked |
| `PLAN` | Model | Reasons about how to solve it (chain of thought) |
| `TOOL` | Model | Asks your code to call a tool: `{"step":"TOOL","tool":"weather_tool","input":"delhi"}` |
| `OBSERVE` | **Your code** | The tool's result, sent back to the model |
| `OUTPUT` | Model | Final answer shown to the user, which ends the loop |

**Key idea:** the model never runs the tool itself. It only *asks*. Your Python code runs the function and returns the result.

---

## 4. How the loop works (step by step)

```
user types a question
        |
        v
append to messages_history
        |
        v
 +---> call the model with the full history
 |            |
 |            v
 |     parse the JSON reply
 |            |
 |   +--------+----------+-----------+
 |   |        |          |           |
 | START     PLAN       TOOL       OUTPUT
 | print     print    run function   print
 |   |        |        add OBSERVE    and BREAK
 |   |        |        to history
 +---+--------+----------+
   (continue = go around again)
```

Code outline from `agent.py`:

```python
while True:
    response = client.chat.completions.create(model=..., messages=messages_history)
    raw = response.choices[0].message.content
    messages_history.append({"role": "assistant", "content": raw})
    step = json.loads(raw)

    if step["step"] == "TOOL":
        result = available_tools[step["tool"]](step["input"])
        messages_history.append({"role": "user", "content": json.dumps(
            {"step": "OBSERVE", "tool": step["tool"], "output": result})})
        continue
    if step["step"] == "OUTPUT":
        print(step["content"])
        break
```

---

## 5. Tools

A tool is an ordinary function plus a description the model can read.

```python
# tools.py
def weather_tool(city: str):
    url = f"https://wttr.in/{city.lower()}?format=%C+%t"
    res = requests.get(url)
    ...
```

To make the model aware of it, you do two things:

1. Describe it in the system prompt: `weather_tool(city: str): takes a city name, returns its weather`.
2. Register it in a dictionary so your code can find it by name:

```python
available_tools = {"weather_tool": weather_tool}
```

To add a new tool:
1. Write the function in `tools.py`.
2. Add it to `available_tools`.
3. List it under "Available Tools" in the system prompt.

---

## 6. Techniques used here

- **Zero-shot prompting:** just give instructions, no examples (`01_zero_shot.py`).
- **Few-shot prompting:** include examples in the prompt so the model copies the style (`02_few_shot.py`).
- **Chain of thought:** make the model reason in visible steps before answering (`03_chain_of_thought.py`).
- **Tool calling / ReAct:** reason, act (call a tool), observe, repeat (`agent.py`).

The examples inside the system prompt matter a lot. **The model copies them**, including any typos.

---

## 7. Common problems and fixes

| Problem | Cause | Fix |
|---|---|---|
| `Missing credentials` | `.env` never loaded | Call `load_dotenv()` before creating the client |
| `401 Incorrect API key` | An OpenRouter key sent to OpenAI | Set `base_url="https://openrouter.ai/api/v1"` |
| `JSONDecodeError: Extra data` | Model sent several JSON objects in one reply | Parse only the first one with `json.JSONDecoder().raw_decode(raw)[0]`, and/or use `response_format={"type": "json_object"}` |
| Nothing prints, loop keeps running | Unknown `step` value matches no `if` | Add an `else` that prints the unknown step, and print the raw reply while debugging |
| `KeyError` on tool name | Model invented a tool | Check `tool in available_tools` before calling |
| `ModuleNotFoundError: requests` | Package missing from the venv | `pip install requests`, then `pip freeze > requirements.txt` |
| 400 error after a tool call | Some models reject `"role": "developer"` | Use `"role": "user"` for the OBSERVE message |

**Debug tip:** add `print("RAW:", raw_result)` right after the model call. It shows exactly what the model returned each round.

---

## 8. Safety and good habits

- **Cap the loop.** Use `for _ in range(10)` instead of `while True`, so a confused model can't loop forever and burn API credits.
- **Treat tool output as data, not instructions.** A web page or API result could contain text that tries to steer the model.
- **Never hard-code API keys.** Keep them in `.env`, and keep `.env` and `venv/` out of git (`.gitignore`).
- **Keep tools small and specific.** One job per tool, with clear names and docstrings.
- **Validate before running.** Check the tool name and the input type before calling a function the model chose.

---

## 9. Quick glossary

- **LLM:** the language model (the brain).
- **Prompt / system prompt:** the instructions given to the model.
- **Tool / function calling:** letting the model request that your code run a function.
- **Observation:** the tool's result, passed back to the model.
- **Message history:** the running list of all messages, which acts as the agent's memory.
- **Chain of thought:** step-by-step reasoning the model writes out.
- **ReAct:** the pattern of Reason, then Act, then Observe, in a loop.
- **Context window:** the maximum amount of text the model can read at once. A long history can exceed it.

---

## 10. Run it

```bash
source venv/bin/activate
python Agents/agent.py
```

Try:
- `what is 2 + 3 * 5` (maths, no tool needed)
- `whats the weather in bangalore` (triggers `weather_tool`)
- `suggest a movie` (the agent should refuse and ask for maths or weather questions)
