from openai import OpenAI
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from dotenv import load_dotenv
load_dotenv()

client = OpenAI()

#embedding model
embedding_model = OpenAIEmbeddings(
  model='text-embedding-3-large'
)

#existing vector db
vector_store = QdrantVectorStore.from_existing_collection(
  embedding= embedding_model,
  url="http://localhost:6333",
  collection_name = "learning_rag"
)


def process_query(query: str):
  print("searching chunks", query)
  search_results = vector_store.similarity_search(query=query)

  context = ""

  for r in search_results:
    context += f"Page Content: {r.page_content} \n"
    context += f"Page Number: {r.metadata.get("page_label")} \n"
    context += "\n\n--------\n\n"

  system_prompt = f"""
    You are a helpful AI assistant who answers user queries based only on the
    context retrieved from a PDF file, below.
    If the answer is not in the context, say you don't know.
    Tell the user which page number to open for more detail.

    context: 
    {context}
  """

  res = client.chat.completions.create(
    model = "gpt-5",
    messages=[
      {"role": "system", "content": system_prompt},
      {"role": "user", "content": query}
    ]
  )
  print(f"🤖: {res.choices[0].message.content}")
  return res.choices[0].message.content



