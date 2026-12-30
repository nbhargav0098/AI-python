import json

import requests
from dotenv import load_dotenv
from openai import OpenAI
from tools import get_menu,get_stock

load_dotenv()
client = OpenAI()

tools = [
    {
        "type": "function",
        "name": "get_menu",
        "description": "get the menu items from get_menu",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "get_stock",
        "description": "get the stock of items from get_stock",
        "parameters": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string","description": "id of the item"}  
            },
            "required": ["item_id"],
            "additionalProperties": False,
        },
        "strict": True
    }
]

available_tools = {"get_menu": get_menu, "get_stock": get_stock}


def run_agent(user_input): 
    input_details = [
        {"role": "user", "content": user_input},
        {"role": "system", "content": "You are a helpful agent who answers only questions about the restaurant menu and inventory."}
    ]

    for i in range(4):
        response = client.responses.create(
            model="gpt-4.1",
            input=input_details,
            tools=tools,
            parallel_tool_calls=False
        )
        input_details += response.output

        call = [item for item in response.output if item.type == "function_call"]

        if not call:
            return response.output_text
        else : 
            print(f"✅ Tool called: {call[0].name}({call[0].arguments})")
            tool_call = available_tools[call[0].name](**json.loads(call[0].arguments))
            input_details.append({
                "type": "function_call_output",
                "call_id": call[0].call_id,
                "output": json.dumps(tool_call),
            })



user_input = input("Enter your order here -> ").strip()

if (not user_input):
    print("please enter something.")
else: 
    print(run_agent(user_input))










