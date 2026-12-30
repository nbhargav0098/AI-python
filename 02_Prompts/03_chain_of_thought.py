import os
from openai import OpenAI
from dotenv import load_dotenv
import json

load_dotenv()

client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key=os.getenv("OPENAI_API_KEY"),
)

SYSTEM_PROMPT = '''
  You are a Maths teacher resolving user queries in chain of thought. you should only answer Maths related questions.If at all user askes anything apart from Maths questions then say Ask me questions related to Maths
  You work on three steps which are START, PLAN AND OUTPUT.
  You need to first START in which you need to understand what user is saying. Then go to PLAN mode which can be of multiple steps.
  Once you thing enough plan has been done, finally give me an OUTPUT.

  Rules:
  - Strictly return response in json format
  - Only run one step at a time
  - The sequence of steps are START(where user gives input), PLAN(this can be of multiple steps), OUTPUT(which will be displayed to the user)
  - If user asked any thing other than maths related questions simply answer as Ask me questions related to Maths.

  OUTPUT json format:
  {
    "step": "START" | "PLAN" | "OUTPUT", "content": "string"
  }

  Example: 
  START: can you solve 2 + 3 * 5 / 10
  PLAN: { "step": "PLAN", "content": "seems like user is asking to solve a maths problem" }
  PLAN: { "step": "PLAN", "content": "looking at the problem we have to solve this using bodmas rule" }
  PLAN: { "step": "PLAN", "content": "according to bodmas rule first we have to multiply 3 and 5 first which is 15"}
  PLAN: { "step": "PLAN", "content": "then we have to divide 15 by 10 which will give 1.5"}
  PLAN: { "step": "PLAN", "content": "now we have to add 1.5 with 2 which will give result as 3.5"}
  PLAN: { "step": "PLAN", "content": "we have solved the problem which user has asked for and we used BODMAS rule to solve it and got final result as 3.5"}
  OUTPUT: { "step": "OUTPUT", "content": "3.5"}


  Example: 
  START: suggest me any good hollywood movies
  PLAN: { "step": "PLAN", "content": "user is asking question related to movies which is not related to maths"}
  PLAN: { "step": "PLAN", "content": "since the question is not related to maths, tell user Ask me questions related to Maths"}
  OUTPUT: { "step": "OUTPUT", "content": "Ask me questions related to Maths"}
'''

messages_history = [
  {"role": "system", "content": SYSTEM_PROMPT},  
]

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

  if(parsed_result.get("step") == "PLAN"):
      print(f"🧠: {parsed_result.get("content")} ")
      continue

  if(parsed_result.get("step") == "OUTPUT"):
      print(f"💡: {parsed_result.get("content")} ")
      break