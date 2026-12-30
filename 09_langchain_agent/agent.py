from dotenv import load_dotenv
from langchain.tools import tool
from langchain_core.messages import ToolMessage
from langchain_openai import ChatOpenAI

from tools import get_menu, get_stock

load_dotenv()

MAX_STEPS = 10  # stops an endless tool-calling loop


@tool
def menu_tool() -> list:
    """Get all menu items with their id, name and price."""
    return get_menu()


@tool
def stock_tool(item_id: str):
    """Get the available stock of a menu item by its id, for example P01."""
    return get_stock(item_id)


available_tools = {"menu_tool": menu_tool, "stock_tool": stock_tool}

# bind_tools only tells the model about the tools; we run them ourselves
llm = ChatOpenAI(model="gpt-4.1").bind_tools([menu_tool, stock_tool])

SYSTEM_PROMPT = (
    "You are a helpful restaurant agent. Answer only questions about the restaurant menu and inventory."
)


def run_agent(messages: list) -> str:
    tool_used = False

    for step in range(1, MAX_STEPS + 1):
        print(f"\n--- Step {step}: asking the model ---")
        response = llm.invoke(messages)  # 1. ask the model
        messages.append(response)

        if not response.tool_calls:  # 2. does it want a tool?
            if not tool_used:
                print("❌ No tool was called for this question")
            return response.text

        tool_used = True
        for call in response.tool_calls:
            print(f"✅ Tool called: {call['name']}({call['args']})")
            result = available_tools[call["name"]].invoke(call["args"])  # 3. run it
            print(f"📦 Tool result: {result}")
            messages.append(  # 4. send the result back
                ToolMessage(content=str(result), tool_call_id=call["id"])
            )

    return "Stopped: too many steps."


def main():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    while True:
        user_input = input("Enter your order here -> ").strip()
        if user_input.lower() in {"exit", "quit"}:
            break
        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})
        print(f"💡 Agent: {run_agent(messages)}")


if __name__ == "__main__":
    main()
