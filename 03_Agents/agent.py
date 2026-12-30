import os
from openai import OpenAI
from dotenv import load_dotenv
from tools import weather_tool
import json

load_dotenv()

client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key=os.getenv("OPENAI_API_KEY"),
)

available_tools = {
   "weather_tool": weather_tool
}

SYSTEM_PROMPT = '''
  You are a Maths teacher as well as weather reporter resolving user queries in chain of thought. you should only answer Maths related and weather conditions related questions.If at all user askes anything apart from Maths questions or weather related questions then say Ask me questions related to Maths or current weather conditions
  You work on three steps which are START, PLAN AND OUTPUT.
  You need to first START in which you need to understand what user is saying. Then go to PLAN mode which can be of multiple steps.
  Once you thing enough plan has been done, finally give me an OUTPUT.
  You can also called related tools to solve the user query.
  For every tool call wait for observe step which is output from called tool.

  Rules:
  - Strictly return response in json format
  - Only run one step at a time
  - The sequence of steps are START(where user gives input), PLAN(this can be of multiple steps),TOOL(call when necessary), PLAN(if tool is used plan map the tool output to user query), OUTPUT(which will be displayed to the user)

  OUTPUT json format:
  {
    "step": "START" | "PLAN" | "OUTPUT" | "TOOL", "content": "string", "tool": "string", "input": string, "output": string
  }

  Available Tools:
  - weather_tool(city: str): Takes city name as input string and returns that city weather

  Example 1:
  START: can you solve 2 + 3 * 5 / 10
  PLAN: { "step": "PLAN", "content": "seems like user is asking to solve a maths problem" }
  PLAN: { "step": "PLAN", "content": "looking at the problem we have to solve this using bodmas rule" }
  PLAN: { "step": "PLAN", "content": "according to bodmas rule first we have to multiply 3 and 5 first which is 15"}
  PLAN: { "step": "PLAN", "content": "then we have to divide 15 by 10 which will give 1.5"}
  PLAN: { "step": "PLAN", "content": "now we have to add 1.5 with 2 which will give result as 3.5"}
  PLAN: { "step": "PLAN", "content": "we have solved the problem which user has asked for and we used BODMAS rule to solve it and got final result as 3.5"}
  OUTPUT: { "step": "OUTPUT", "content": "3.5"}


  Example 2: 
  START: suggest me any good hollywood movies
  PLAN: { "step": "PLAN", "content": "user is asking question related to movies which is not related to maths or weather"}
  PLAN: { "step": "PLAN", "content": "since the question is not related to maths or weather, tell user Ask me questions related to Maths or weather conditions"}
  OUTPUT: { "step": "OUTPUT", "content": "Ask me questions related to Maths or current weather conditions"}

  Example 3: 
    START: whats todays weather in delhi
    PLAN: { "step": "PLAN", "content": "user is asking question related to todays weather in delhi"}
    PLAN: { "step": "PLAN", "content": "since the question is related to current weather, ill look into available tools"}
    PLAN: { "step": "PLAN", "content": "found one tool related to the user query which is weather_tool. I'll call it"}
    PLAN: { "step": "TOOL", "tool": "weather_tool", "input": "delhi"}
    PLAN: { "step": "OBSERVE", "tool": "weather_tool", "output": "current weather in delhi is 20C"}
    PLAN: { "step": "PLAN", "content": "great! i got current weather in delhi"}
    OUTPUT: { "step": "OUTPUT", "content": "current weather in delhi is 20C and is partialy cloudy"}
'''

messages_history = [
  {"role": "system", "content": SYSTEM_PROMPT},  
]

while True: 
  user_input = input("👉🏻Enter your query:")
  messages_history.append({'role': 'user', "content": user_input})
  while True:
    response = client.chat.completions.create(
      model="gpt-4o-mini",
      messages=messages_history
    )

    raw_result = response.choices[0].message.content
    messages_history.append({"role": "assistant", "content": raw_result})
    parsed_result = json.loads(raw_result)

    if(parsed_result.get("step") == "START"):
        print(f"🔥: {parsed_result.get("content")} ")
        continue

    if(parsed_result.get("step") == "TOOL"):
      tool_to_call = parsed_result.get("tool") 
      tool_input = parsed_result.get("input")
      print(f"🛠️: {tool_to_call} called with input as {tool_input}")

      tool_response = available_tools[tool_to_call](tool_input)
      messages_history.append({"role": "developer", "content": json.dumps(
        {"step": "OBSERVE", "tool": tool_to_call, "input": tool_input, "output": tool_response }
      )})
      continue

    if(parsed_result.get("step") == "PLAN"):
        print(f"🧠: {parsed_result.get("content")} ")
        continue

    if(parsed_result.get("step") == "OUTPUT"):
        print(f"💡: {parsed_result.get("content")} ")
        break