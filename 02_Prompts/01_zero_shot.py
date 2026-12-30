#Giving direct instructions to llm 
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key=os.getenv("OPENAI_API_KEY"),
)

response = client.chat.completions.create(
  model='gpt-4o-mini',
  messages=[
    {"role": "system", "content": "Yor are a senior maths teacher. you should only answer to maths questions. If user asks for any thing other that maths related question the reply with Sorry I only answer Math related questions."},
    {"role": "user", "content": "Can you code a python program to print 2+2 result?"}
  ]
)

print("AI response:", response.choices[0].message.content)
