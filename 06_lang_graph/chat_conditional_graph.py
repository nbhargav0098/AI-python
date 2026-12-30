from typing_extensions import TypedDict
from langgraph.graph import StateGraph,START,END
from typing import Optional,Literal
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI()

class State(TypedDict):
  user_query: str
  llm_output: Optional[str]
  is_output_quality_good: Optional[bool]

def chat_bot(state:State):
  res = client.chat.completions.create(
    model="gpt-4.1-mini",
    messages = [
      {"role": "user", "content": state.get("user_query")}
    ]
  )

  return {"llm_output": res.choices[0].message.content}

def quality_check_bot(state:State):
  print("quality_check_bot")
  res = client.chat.completions.create(
      model="gpt-4.1",
      messages = [
        # {"role": "user", "content": state.get("llm_output")},
        {"role": "system", "content": f"check this {state.get("llm_output")}, whether it is correct and resolves user query which is {state.get("user_query")} correctly. If the {state.get("llm_output")} is wrong then return False or else return True, nothing else.Always return boolean thats it"}
      ]
    )
  state["is_output_quality_good"] = res.choices[0].message.content.strip().lower()=="true"
  return state

def evaluate_response(state: State)->Literal["end_node", "verification_bot"]:
  if(state["is_output_quality_good"]):
    return "end_node"
  return "verification_bot"

def verification_bot(state: State):
  print("called verification_bot")
  res = client.chat.completions.create(
    model="gpt-5",
    messages=[
      {"role": "system", "content": "Check the answer to the question and fix it if it is wrong."},
      {"role": "user", "content": f"Question: {state['user_query']}\nAnswer: {state['llm_output']}"},
    ],
  )
  state["llm_output"] = res.choices[0].message.content
  return state

def end_node(state: State):
  print("entered end node")
  return state


graph_builder = StateGraph(State)

graph_builder.add_node("chat_bot",chat_bot)
graph_builder.add_node("quality_check_bot",quality_check_bot)
graph_builder.add_node("verification_bot",verification_bot)
graph_builder.add_node("end_node",end_node)

graph_builder.add_edge(START, "chat_bot")
graph_builder.add_edge("chat_bot","quality_check_bot")
graph_builder.add_conditional_edges("quality_check_bot",evaluate_response)
graph_builder.add_edge("verification_bot","end_node")
graph_builder.add_edge("end_node",END)

graph = graph_builder.compile()
updated_state = graph.invoke(State({"user_query": "Hi solve 10 + 10 for me"}))

print(updated_state)