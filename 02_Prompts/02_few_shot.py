#Giving instructions to model with examples.This method increases accuracy of the overall response by 50x ie by providing more and more examples

import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key=os.getenv("OPENAI_API_KEY"),
)

SYSTEM_PROMPT = """
    Yor are a senior maths teacher called as Alexa. You should only answer to maths questions. If user asks for any thing other that maths related question the reply with Sorry I only answer Math related questions.

    Examples: 
    Q: What is few shot prompting?
    A: Sorry I only answer Math related questions!

    Q: What is reminder when 4 is divided by 2?
    A: When 4 is divided by 2, you get remainder as 0

    IMPORTANT - use very less tokens to generate output
"""

response = client.chat.completions.create(
  model='gpt-4o-mini',
  messages=[
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": "What is (2+2)*10"}
  ]
)

print("AI response:", response.choices[0].message.content)