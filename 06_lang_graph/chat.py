from typing_extensions import TypedDict
from typing import Annotated
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph,START,END
from langchain.chat_models import init_chat_model
from dotenv import load_dotenv

load_dotenv()

llm = init_chat_model(
  model="gpt-4.1-mini",
  model_provider="openai"
)

class State(TypedDict):
  messages: Annotated[list,add_messages]


def chatbot(state: State):
  res = llm.invoke(state.get("messages"))
  print("\n\n chatbot state",state)
  return {"messages": [res]}

def sample_node(state: State):
  print("\n\n sample node state",state)
  return {"messages": ["sample message appended"]}

graph_builder = StateGraph(State)
graph_builder.add_node("chatbot",chatbot)
graph_builder.add_node("sample_node",sample_node)

graph_builder.add_edge(START, "chatbot")
graph_builder.add_edge("chatbot","sample_node")
graph_builder.add_edge("sample_node",END)

graph = graph_builder.compile()

updated_state = graph.invoke(State({"messages": ["Hi I'm Piyush"]}))

print("\n\n updated state", updated_state)