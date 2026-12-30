# RAG + Queues + FastAPI: Revision Notes

Everything covered while building the PDF question-answering system in this repo:
**RAG** (answer from your own documents), **queues** (do slow work in the background),
**FastAPI** (the web API) and the tools around them.

**Contents**

1. [The big picture](#1-the-big-picture)
2. [Project layout and tools](#2-project-layout-and-tools)
3. [Python basics that came up](#3-python-basics-that-came-up)
4. [LLM basics](#4-llm-basics)
5. [RAG: concepts](#5-rag-concepts)
6. [RAG: our code (index.py and chat.py)](#6-rag-our-code)
7. [Qdrant: the vector database](#7-qdrant-the-vector-database)
8. [Queues: concepts](#8-queues-concepts)
9. [RQ + Valkey: our queue](#9-rq--valkey-our-queue)
10. [FastAPI](#10-fastapi)
11. [The whole system: request flow](#11-the-whole-system-request-flow)
12. [The frontend side (JavaScript polling)](#12-the-frontend-side-javascript-polling)
13. [Agents and agentic RAG](#13-agents-and-agentic-rag)
14. [How to run everything](#14-how-to-run-everything)
15. [Errors we hit and the fixes](#15-errors-we-hit-and-the-fixes)
16. [Security and company data](#16-security-and-company-data)
17. [Glossary](#17-glossary)

---

## 1. The big picture

**Goal:** a user asks a question about a PDF (`nodejs.pdf`), and a system answers using only that PDF.

Three ideas make it work:

| Idea | What it solves |
|---|---|
| **RAG** | A model doesn't know your PDF. RAG finds the relevant parts and gives them to the model |
| **Queue + worker** | Search and the LLM call are slow. A queue does them in the background |
| **FastAPI** | Gives the system an HTTP API, so websites and apps can use it |

```
                        ONE-TIME SETUP (index.py)
   nodejs.pdf --> split into chunks --> embed (numbers) --> store in Qdrant

                        EVERY QUESTION
   User ──> FastAPI ──> Valkey queue ──> Worker ──> Qdrant (find chunks)
              │                            │              │
              │                            └──> OpenAI (write the answer)
              │                                           │
              └──── user polls /job-status <──── result saved in Valkey
```

---

## 2. Project layout and tools

```
AI-Python/
├── venv/                  one virtual environment for all folders
├── requirements.txt       packages (updated with: pip freeze > requirements.txt)
├── .env                   secrets (OPENAI_API_KEY), never commit it
├── Prompts/               zero-shot, few-shot, chain-of-thought examples
├── Agents/                agent.py (tool-calling loop), tools.py
├── RAG/
│   ├── docker-compose.yml   starts Qdrant (port 6333)
│   ├── nodejs.pdf           the document
│   ├── index.py             run ONCE: PDF -> chunks -> vectors -> Qdrant
│   └── chat.py              ask one question in the terminal
└── rag_queues/
    ├── docker-compose.yml   starts Valkey (port 6379)
    ├── main.py              starts the web server (uvicorn)
    ├── server.py            FastAPI app and its endpoints
    ├── client/rq_client.py  the queue connection
    └── queues/worker.py     process_query(): the job the worker runs
```

| Tool | Role |
|---|---|
| **Python venv** | Private package folder for the project |
| **OpenAI API** | Embeddings (`text-embedding-3-large`) and chat (`gpt-5`) |
| **LangChain** | Helpers: PDF loader, text splitter, Qdrant store |
| **Qdrant** | Vector database (Docker) |
| **Valkey** | Redis-compatible store that holds the queue (Docker) |
| **RQ** | Python library for background jobs |
| **FastAPI + uvicorn** | The web API and the server that runs it |
| **Docker / compose** | Runs Qdrant and Valkey as containers |

---

## 3. Python basics that came up

### venv and python vs python3

- On macOS only `python3` exists outside a venv. Inside an activated venv, `python` and `pip` both work.
- `python3 -m venv venv` means: run the `venv` module (`-m`) and create a folder called `venv`.
- Activate it each new terminal: `source venv/bin/activate` (no leading `/`).

### Environment variables and `.env`

```
.env file:   OPENAI_API_KEY=sk-...
                 │
load_dotenv()    │   reads .env into the program's environment
                 ▼
os.getenv("OPENAI_API_KEY")  ->  the key
```

- Without `load_dotenv()` the key is never loaded, and you get `Missing credentials`.
- `OpenAI()` with no arguments reads `OPENAI_API_KEY` by itself.
- Keys starting `sk-or-v1` are **OpenRouter** keys and need `base_url="https://openrouter.ai/api/v1"`. A real OpenAI key needs no `base_url`.

### import is only for Python code

`from tools import weather_tool` works because `tools.py` is Python. A PDF is **data**, so it needs a loader (`PyPDFLoader`) that opens and reads it.

```python
pdf_path = Path(__file__).parent / "nodejs.pdf"
#          └ this script's folder ┘   └ join a filename
```

This builds the PDF path **next to the script**, so it works from any current folder.

### Objects vs dictionaries (very important)

```
Dictionary                        Object (e.g. LangChain Document)
{"page_content": "...",           Document(page_content="...",
 "metadata": {...}}                         metadata={...})

d["page_content"]                 r.page_content        <- DOT
d.get("page_content")             r.metadata            <- DOT
d["metadata"]["page_label"]       r.metadata.get("page_label")
                                          └ metadata IS a dict
```

- `r.get("page_content")` raises `AttributeError`. `r["metadata"]` raises `TypeError`.
- Rule: **dot for objects**, `[]` or `.get()` for dictionaries.

### join and split are opposites

```python
"a,b,c".split(",")        # string -> list   ["a", "b", "c"]
",".join(["a", "b", "c"]) # list -> string   "a,b,c"
```

`"\n\n---\n\n".join(parts)` glues the list `parts` into one string with a divider between items. `\n` means a line break.

### Ports are numbers

`uvicorn.run(app, port=8000)` needs the **number** `8000`, not `"8000"`. A string causes `TypeError: %d format: a real number is required`.

### requirements.txt

`pip freeze > requirements.txt` records everything installed. Run it **from the project root** so the right file is updated. Package names can differ from import names (`python-dotenv` is imported as `dotenv`).

---

## 4. LLM basics

- An **LLM** only knows its training data, and **remembers nothing between calls**.
- Each call sends a list of messages, and the model sees only that list:

```python
messages = [
  {"role": "system",    "content": "rules + context"},
  {"role": "user",      "content": "the question"},
  # {"role": "assistant", ...}  earlier replies, if you keep history
]
```

- **Memory is something you build:** keep a `messages` list and send it every time.
- **Token:** about 3/4 of a word. Limits and prices are counted in tokens.
- **Context window:** the maximum tokens in one request (system prompt + history + chunks + question + answer). Check the provider's docs for the current number of your model.
- **Prompting styles:** zero-shot (instructions only), few-shot (with examples), chain of thought (reason step by step). The model **copies the examples** in your prompt, typos included.

---

## 5. RAG: concepts

**RAG = Retrieval-Augmented Generation.** Retrieve the relevant text first, then let the model answer from it.

### Why RAG

| Problem | RAG's answer |
|---|---|
| The model doesn't know your PDF | Give it the relevant parts in the prompt |
| A whole document is too big or too costly to send every time | Send only the best 4 chunks |
| Answers may be made up | Tell it "answer only from this context" |

### Phase 1: Indexing (once)

```
PDF (125 pages)
   │  PyPDFLoader
   ▼
125 Document objects        (one per page: page_content + metadata)
   │  RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=400)
   ▼
286 chunks                  (small pieces, each keeps its page metadata)
   │  OpenAI embedding model (text-embedding-3-large)
   ▼
286 vectors                 (3072 numbers each)
   │  QdrantVectorStore.from_documents(...)
   ▼
Stored in Qdrant collection "learning_rag"
```

### Phase 2: Querying (every question)

```
"how do I install a module with npm?"
   │  same embedding model
   ▼
question vector (3072 numbers)
   │  similarity search in Qdrant (cosine)
   ▼
top 4 chunks (closest meaning)
   │  join into one "context" string
   ▼
system prompt = rules + context ─┐
user question ───────────────────┴─> LLM (gpt-5) ─> answer + page numbers
```

### Key terms

- **Chunking:** cut pages into small pieces so search is precise. `chunk_size=1000` is the maximum characters per chunk. `chunk_overlap=400` repeats the end of one chunk at the start of the next so ideas aren't cut in half.
- **RecursiveCharacterTextSplitter:** tries paragraph breaks first, then lines, then spaces, then characters, to keep text together.
- **Embedding:** text turned into numbers that capture meaning. Similar meanings give similar numbers.
- **Similarity search:** find the stored vectors closest to the question vector. The default returns **4** results (`k=4`).
- **Metadata:** details kept with each chunk, such as `page_label`, so answers can point to a page.

### Rules to remember

1. **The same embedding model must be used for indexing and searching.** Vectors from different models can't be compared, and they have different sizes (3072 here).
2. **Don't run `index.py` twice.** It adds the chunks again and you get duplicates (572 instead of 286). Delete the collection first if you need to re-index.
3. **A scanned PDF (page images) has no text.** `PyPDFLoader` would return empty pages, and you'd need OCR.
4. **Search is by meaning, not exact words**, so follow-up questions like "explain that again" search badly without rewriting.

---

## 6. RAG: our code

### index.py (run once)

```python
loader = PyPDFLoader(file_path=pdf_path)
docs = loader.load()                                   # 125 Documents

text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=400)
chunks = text_splitter.split_documents(documents=docs) # 286 chunks

embedding_model = OpenAIEmbeddings(model='text-embedding-3-large')

vector_store = QdrantVectorStore.from_documents(
  documents=chunks, embedding=embedding_model,
  url="http://localhost:6333", collection_name="learning_rag")
```

### chat.py (terminal version, one question)

```python
vector_store = QdrantVectorStore.from_existing_collection(...)   # connect, don't re-index
search_results = vector_store.similarity_search(query=user_query)

context = ""
for r in search_results:
  context += f"Page Content: {r.page_content}\n"
  context += f"Page Number: {r.metadata.get('page_label')}\n"
  context += "\n---\n\n"

system_prompt = f"""... answer only from the context ...
Context:
{context}"""

res = client.chat.completions.create(model="gpt-5",
        messages=[{"role": "system", "content": system_prompt},
                  {"role": "user",   "content": user_query}])
```

### What `search_results` looks like

```
search_results                         <- a LIST of 4 items
 ├─ [0] Document
 │      ├─ .page_content = "Initializing npm ..."          (string)
 │      └─ .metadata     = {"page_label": "12", "page": 11,
 │                          "author": "...", "source": ...}  (dict)
 ├─ [1] Document  (page 14)
 ├─ [2] Document  (page 13)
 └─ [3] Document  (page 13)
```

The results come in order of **similarity**, not page order. A page can appear twice because it was split into several chunks.

### Order matters when building the prompt

1. Run the search.
2. Build `context` with the loop.
3. **Then** create `system_prompt` as an **f-string** (`f"""..."""`) so `{context}` is filled in.

If the prompt is written before `context` exists, you get `NameError`. If the `f` is missing, the model sees the literal text `{context}`.

### Why chat.py has no memory

One run = one question = one API call with only two messages. To remember, keep a `messages` list outside a `while True` loop, append each user and assistant message, and send the whole list each time.

---

## 7. Qdrant: the vector database

Each chunk is stored as a **point**:

```
Point
 ├─ id      : 00867fa5-0ad8-4386-bf31-af1a0fcbbc38
 ├─ vector  : [-0.0177, -0.0094, -0.0122, ...]   3072 numbers: the meaning, used to SEARCH
 └─ payload : { page_content: "...", metadata: { page_label: "36", ... } }   used to READ
```

- The numbers are for **finding**. The payload is what you **read**.
- Our collection `learning_rag`: 286 points, vector size 3072, distance = Cosine.
- Dashboard: http://localhost:6333/dashboard
- `docker compose down` deletes the data unless you add a volume (see below).

```yaml
# RAG/docker-compose.yml  (keeps data across restarts if you add the volumes line)
services:
  vector-db:
    image: qdrant/qdrant
    ports:
      - 6333:6333
    # volumes:
    #   - ./qdrant_storage:/qdrant/storage
```

**Version warning:** `Qdrant client 1.15.1 is incompatible with server 1.19.0` is harmless here. `langchain-qdrant` requires `qdrant-client<1.16`, so you can't upgrade the client. Silence it with `check_compatibility=False` if you want.

---

## 8. Queues: concepts

A **queue** is a waiting line of tasks: first in, first out.

```
Producer ──> [ task1 | task2 | task3 | ... ] ──> Worker
(adds tasks)        the queue                (takes and does tasks)
```

### Why backends use queues

| Reason | Example |
|---|---|
| Slow work shouldn't make the user wait | Indexing a PDF takes a minute |
| Handle traffic spikes | 1,000 requests at once wait in line instead of crashing the server |
| Respect rate limits | Workers call OpenAI at a steady pace |
| Retry failures | A failed job can be tried again |
| Separate parts of the system | Add more workers without changing the server |

### Why async alone isn't enough

`async/await` lets one server **wait efficiently** on many things at once. A queue stores work **safely outside the server**.

| | async / background task in the server | Queue + worker |
|---|---|---|
| Where the work lives | Server memory | Separate store (Valkey) |
| Server crashes or restarts | Work is **lost** | Work is **kept** |
| A task fails | Nothing retries | Can retry |
| Heavy work | Uses the server's own CPU and memory | Done by separate workers |
| More capacity | Hard | Start more workers |

```
Without a queue (100 PDFs to index):
  server memory: [pdf1][pdf2]...[pdf100]   server restarts at 40  ->  60 lost

With a queue:
  Valkey: [pdf41][pdf42]...[pdf100]        server restarts  ->  still all there
```

Use async alone for small, quick work you can lose. Use a queue for slow, heavy or important work.

### Worker vs thread

```
Thread:  a path of execution INSIDE one program; shares that program's memory
Worker:  a ROLE (takes jobs from a queue). Ours is a separate PROCESS
```

```
FastAPI server (process)     rq worker (process)     rq worker #2 (process)
   own memory                   own memory              own memory
        \                           |                      /
         +---------- Valkey queue (shared between them) ---+
```

---

## 9. RQ + Valkey: our queue

- **Valkey:** a Redis-compatible server that stores the jobs and results. Runs in Docker.
- **redis (Python library):** talks to Valkey. RQ depends on it.
- **RQ (Redis Queue):** the library for enqueueing jobs and running workers.

### The queue connection (client/rq_client.py)

```python
queue = Queue(connection=Redis(host="localhost", port=6379))
```

### Enqueueing a job (what it really does)

```python
job = queue.enqueue(process_query, query)
```

```
process_query(query)                 -> runs NOW, and you wait
queue.enqueue(process_query, query)  -> does NOT run it. Saves "run process_query with this
                                        query" in Valkey and returns a Job object at once
```

- `process_query` **without brackets** is the function itself, passed as a value.
- RQ stores the function's **name** (`queues.worker.process_query`) and the arguments, **not the code**.
- So the worker must be able to import `queues.worker`, which is why you start it **from the `rag_queues` folder**.
- Arguments must be simple, saveable values such as strings and numbers.
- `job.id` is a unique ID the user later uses to look the job up.

### Job status life cycle

```
queued ──> started ──> finished   (job.result holds the return value)
                  └──> failed     (error is stored on the job)
```

### The worker (queues/worker.py)

`process_query(query)` is the function a worker runs:

```
search Qdrant -> build context -> build system prompt -> call gpt-5 -> return the answer
```

The `return` is what makes `job.result` contain the answer. Without it, the result is `None`.

### The worker program

```
rq worker --worker-class rq.SimpleWorker        # start it from the rag_queues folder
```

It loops forever:

```
┌─> look at the queue ──> empty? wait
│                      └> job found? run the function ──> save result in Valkey
└─────────────────────────────────────────────────────────────────┘
```

- **No worker running = jobs stay `queued` forever.** This is the most common mistake.
- **macOS fork crash:** the default worker forks a child process per job, and macOS kills it (`objc ... fork() ... Crashing instead`, `signal 6`). `SimpleWorker` runs the job in the same process and avoids it.
- You can run several workers to share the load.

### docker-compose for Valkey

```yaml
services:
  valkey:
    image: valkey/valkey
    ports:
      - 6379:6379        # needs "- " (dash AND space), or compose rejects it
```

Run it from the folder that holds the file: `cd rag_queues && docker compose up -d`.

---

## 10. FastAPI

**FastAPI** is a Python framework for building web APIs. **uvicorn** is the server that runs it (FastAPI alone can't serve requests).

### Our server.py

```python
app = FastAPI()

@app.get("/")                         # GET  /          health check
def root():
  return {"status": "server is up and running"}

@app.post("/chat")                    # POST /chat?query=...     creates a job
def chat(query: str):
  job = queue.enqueue(process_query, query)
  return {"status": "queued", "job_id": job.id}

@app.get("/job-status")               # GET  /job-status?job_id=...   reads a job
def job_status(job_id: str):
  job = queue.fetch_job(job_id)
  if job is None:
    return {"error": "job not found"}
  return {"status": job.get_status(), "result": job.result}
```

### How it works

- **Decorator** (`@app.post("/chat")`): connects a URL and an HTTP method to a function.
- **Function parameters** (`query: str`) become **query parameters** in the URL: `/chat?query=hello`. The type (`str`) is checked for you.
- **The return value** (a dict) is turned into JSON automatically.
- **GET** reads data. **POST** creates or triggers something.
- **`/docs`** (http://localhost:8000/docs): an automatic page where you can try every endpoint.

### Starting it (main.py)

```python
uvicorn.run(app, port=8000, host="0.0.0.0")
```

- `python main.py` starts the server. `python server.py` does nothing visible, because it only defines `app`.
- `host="0.0.0.0"` is reachable from other devices on your network. `127.0.0.1` is local only, and safer for development.
- `Application startup complete` means it's ready. Ctrl+C stops it.

### Name clash bug

Two functions with the same name in one file replace each other. We had an endpoint named `process_query` that replaced the imported worker function, so `/chat` enqueued the **wrong function** (`server.process_query`). Rename the endpoint (`job_status`).

### Importing the worker into the server

`from queues.worker import process_query` also runs `worker.py`, which connects to Qdrant at import time. Qdrant being down would then crash the server at startup. A cleaner option is to enqueue by name, so the server never imports the worker module:

```python
queue.enqueue("queues.worker.process_query", query)
```

---

## 11. The whole system: request flow

```
 USER / FRONTEND            FASTAPI SERVER           VALKEY               WORKER                QDRANT / OPENAI
       │                          │                    │                     │                         │
 1.    │── POST /chat?query=... ─>│                    │                     │                         │
 2.    │                          │── enqueue job ────>│                     │                         │
 3.    │<── {"job_id": "3f2a"} ───│                    │                     │                         │
       │      (replies at once)   │                    │                     │                         │
 4.    │                          │                    │<── takes the job ───│                         │
 5.    │                          │                    │                     │── embed + search ──────>│
 6.    │                          │                    │                     │<── 4 chunks ────────────│
 7.    │                          │                    │                     │── question + chunks ───>│ (gpt-5)
 8.    │                          │                    │                     │<── answer ──────────────│
 9.    │                          │                    │<── save result ─────│                         │
10.    │── GET /job-status?id ───>│── fetch job ──────>│                     │                         │
11.    │<── {"status":"finished", │<───────────────────│                     │                         │
       │     "result":"..."}      │                    │                     │                         │
```

Steps 1-3 take milliseconds. Steps 4-9 take seconds, but the user isn't blocked.

### Compared with chat.py

| `chat.py` | Queue version |
|---|---|
| One user, in a terminal | Many users through an HTTP API |
| User waits for the whole answer | Server replies at once, answer is fetched when ready |
| A crash loses the question | Jobs stored in Valkey survive a server restart |
| One process | Add more workers for more load |

---

## 12. The frontend side (JavaScript polling)

Users never call the endpoints directly. A **frontend** (website or app) does it for them, and the `job_id` stays hidden in its code.

```
USER sees:                       FRONTEND does:
Types a question, clicks Send    1. POST /chat           -> job_id
"Thinking..." spinner            2. every 1.5 s: GET /job-status
Answer appears                   3. status "finished" -> show the result
```

### The function

```javascript
async function ask(question) {
  // 1. create the job
  const res = await fetch(`http://localhost:8000/chat?query=${encodeURIComponent(question)}`, {
    method: "POST",
  });
  const { job_id } = await res.json();

  // 2. keep checking until the job is done
  while (true) {
    const r = await fetch(`http://localhost:8000/job-status?job_id=${job_id}`);
    const data = await r.json();

    if (data.status === "finished") return data.result;
    if (data.status === "failed") throw new Error("job failed");

    await new Promise(resolve => setTimeout(resolve, 1500));   // wait 1.5 s, ask again
  }
}
```

| Piece | Meaning |
|---|---|
| `async` | The function may use `await`, and it returns a Promise |
| `fetch(url, options)` | The browser's built-in HTTP request. Default method is GET |
| `await` | Wait for a Promise to finish, without freezing the page |
| `encodeURIComponent` | Makes the question safe inside a URL (spaces, `&`, `?`) |
| `res.json()` | Reads the response body as a JavaScript object |
| `const { job_id } = ...` | Destructuring: pull `job_id` out of the object |
| `===` | Strict equals |
| `queued` / `started` | Match neither `if`, so the loop pauses and asks again |

### The sleep line

```javascript
await new Promise(resolve => setTimeout(resolve, 1500));
```

It **only pauses the loop for 1.5 seconds**. It carries no result and no error. It's built from:

- `setTimeout(fn, 1500)`: an alarm. It calls `fn` after 1500 ms and doesn't block.
- `resolve`: a function JavaScript gives you inside a Promise. Calling it marks the Promise as finished.
- `new Promise(...)`: a "ticket" that is finished when `resolve()` is called.
- `await`: wait until that ticket is finished.

```
t=0.0s   Promise created (pending), alarm set, await waits
t=1.5s   setTimeout calls resolve() -> Promise finished -> await ends -> loop continues
```

Python equivalent: `time.sleep(1.5)`. The result or the error comes from the **next `fetch`** (`data.status`), not from the sleep. Without the pause, the loop would send hundreds of requests a second.

### Not handled yet

- A job that never finishes (worker not running): add a limit, e.g. give up after 40 tries.
- `{"error": "job not found"}`: `data.status` is `undefined`, so the loop would run forever. Check `data.error`.
- **CORS:** a web page on another address (`localhost:3000`) calling `localhost:8000` is blocked by the browser unless FastAPI adds `CORSMiddleware`.
- Polling vs push: WebSockets or Server-Sent Events can push the answer. Webhooks are for server-to-server.

---

## 13. Agents and agentic RAG

### Agent

An **agent** is an LLM in a **loop** that can think, call tools, observe results and repeat.

```
Agent = LLM + tools + loop + memory (message history)
```

Our `Agents/agent.py` flow (the model replies in JSON, one step at a time):

```
START ──> PLAN (1 or more) ──> TOOL ──> OBSERVE ──> PLAN ──> OUTPUT
                                 │          ▲
                       the model ASKS    YOUR CODE runs the function
                       for a tool        and sends the result back
```

The model never runs a tool. It only **asks**. Your code runs the function and returns the result, and the loop stops on `OUTPUT`.

Things to watch:

- `json.loads` crashes with `Extra data` if the model sends several JSON objects in one reply. Parse only the first (`json.JSONDecoder().raw_decode(raw)[0]`), or use `response_format={"type": "json_object"}`.
- Cap the loop (`for _ in range(10)`) so it can't run forever and spend money.
- `"role": "developer"` can be rejected by some providers. `"user"` is the safe choice for tool results.
- Check a tool name exists in `available_tools` before calling it.

### Basic RAG vs agentic RAG

```
Basic RAG (chat.py / worker.py):  question -> search ONCE -> answer         (fixed pipeline)
Agentic RAG:   the agent decides: search or not? what query? search again? which tool?
```

| | Basic RAG | Agentic RAG |
|---|---|---|
| Search | Always once | Zero, one or many times |
| Query | What the user typed | Can be rewritten |
| Bad results | Used anyway | Can notice and retry |
| Cost and speed | One LLM call | Several, slower and costlier |
| Predictability | High | Lower |

**What companies do:** start with basic RAG, improve it (chunking, re-ranking, filters), and move to agentic only for complex, multi-source questions.

---

## 14. How to run everything

Four things must be running: **Qdrant, Valkey, the worker, the server.**

```
# 0. Open Docker Desktop and wait until it's running

# 1. Qdrant                    (folder: RAG)
cd RAG && docker compose up -d

# 2. Valkey                    (folder: rag_queues)
cd rag_queues && docker compose up -d

# 3. Index the PDF ONCE        (skip if the collection already has 286 points)
python RAG/index.py

# 4. Worker, in its own terminal  (start from rag_queues)
cd rag_queues
rq worker --worker-class rq.SimpleWorker

# 5. Server, in another terminal
python rag_queues/main.py

# 6. Try it
open http://localhost:8000/docs
#   POST /chat        -> copy the job_id
#   GET  /job-status  -> repeat until "finished"
```

Useful commands:

| Command | What it does |
|---|---|
| `docker compose ps` | Show the containers of this folder's compose file |
| `docker compose logs -f` | Watch logs |
| `docker compose stop` / `down` | Stop / stop and remove (data is lost without a volume) |
| `docker compose -f path/docker-compose.yml up -d` | Run a compose file from another folder |
| `pip freeze > requirements.txt` | Record packages (run from the project root) |
| `source venv/bin/activate` | Activate the venv |

---

## 15. Errors we hit and the fixes

| Error | Cause | Fix |
|---|---|---|
| `zsh: command not found: python` | macOS only has `python3` | Use `python3`, or activate the venv |
| `source: no such file /venv/bin/activate` | Leading `/` means the disk root | `source venv/bin/activate` |
| `Missing credentials` | `.env` never loaded | Call `load_dotenv()` before creating the client |
| `401 Incorrect API key ... sk-or-v1...` | OpenRouter key sent to OpenAI | Set `base_url` for OpenRouter, or use an OpenAI key |
| Old scripts break after switching to an OpenAI key | They still use OpenRouter's `base_url` | Remove `base_url` or use a separate key variable |
| `ModuleNotFoundError: requests` | Package not in the venv | `pip install requests`, then `pip freeze` |
| `JSONDecodeError: Extra data` | Model sent several JSON objects | Parse only the first, or use JSON mode |
| Nothing prints, loop keeps running | Unknown `step` value matches no `if` | Print `RAW:` and add an `else` branch |
| `AttributeError: 'Document' ... no attribute 'get'` | `r` is an object, not a dict | `r.page_content` (dot) |
| `{context}` printed literally / `NameError` | Missing `f` or prompt written before `context` | Build `context` first, then use an f-string |
| `docker compose up`: `no configuration file provided` | Wrong folder | `cd` to the folder with the compose file, or use `-f` |
| `services.valkey.ports must be a array` | `-6379:6379` has no space after `-` | `- 6379:6379` |
| `Cannot connect to the Docker daemon` | Docker Desktop not running | Start Docker Desktop |
| Qdrant client/server version warning | Client 1.15 vs server 1.19 | Harmless. `check_compatibility=False` to silence |
| `TypeError: %d format ... not str` (uvicorn) | `port="8000"` is a string | `port=8000` |
| `python server.py` exits immediately | It only defines `app` | Run `python main.py` |
| Job runs `server.process_query` | Endpoint named like the worker function | Rename the endpoint (`job_status`) |
| `objc ... fork() ... Crashing`, `signal 6` | macOS + RQ's forking worker | `rq worker --worker-class rq.SimpleWorker` |
| Job stays `queued` | No worker running, or started from the wrong folder | Start the worker from `rag_queues` |
| Duplicate search results | `index.py` ran twice (572 points) | Delete the collection and re-index once |
| `fontTools is required...` warnings | Missing optional package | `pip install fonttools` |

---

## 16. Security and company data

- **Embeddings are not encryption.** Vectors can be partly turned back into text, and the payload stores the **full original text**. Treat the vector database as sensitive as the documents.
- **Our Qdrant and Valkey have no password.** Fine on a laptop. On a server you need API keys or passwords, TLS, network restrictions and backups.
- **Data goes to OpenAI** for every embedding and every question with its chunks. Check your company's policy and OpenAI's current data terms before using real company data.
- **No access control by default.** Anyone who asks can get any chunk. Store a permission tag in the metadata and filter every search by it.
- **Prompt injection:** retrieved text is data, not instructions. Be careful with documents from untrusted sources.
- **Keep secrets out of code and git:** `.env` and `venv/` belong in `.gitignore`.
- **Never paste a full API key** anywhere, and rotate it if it leaks (errors can print it partly masked).
- Get approval from whoever handles security or compliance before putting company data in.

---

## 17. Glossary

| Term | Meaning |
|---|---|
| **LLM** | The language model |
| **Token** | About 3/4 of a word, the unit for limits and cost |
| **Context window** | Maximum tokens the model can read in one request |
| **Prompt / system prompt** | Instructions given to the model |
| **Embedding** | Text turned into numbers that capture meaning |
| **Vector** | The list of numbers (3072 here) |
| **Vector database** | Stores vectors and finds the closest ones (Qdrant) |
| **Chunk** | A small piece of a document |
| **Chunk overlap** | Text repeated between neighbouring chunks |
| **Collection** | A named set of points in Qdrant (`learning_rag`) |
| **Point / payload** | One stored item / its text and metadata |
| **Cosine similarity** | How close two vectors point, used to rank results |
| **RAG** | Retrieve relevant text, then generate an answer from it |
| **Document (LangChain)** | An object with `page_content` and `metadata` |
| **Metadata** | Details about a chunk (page number, source, author) |
| **Agent** | An LLM in a loop that can call tools |
| **Tool** | A function the agent can ask your code to run |
| **Agentic RAG** | An agent that decides when and how to retrieve |
| **Queue** | A first-in, first-out waiting line of jobs |
| **Producer** | The part that adds jobs (the FastAPI server) |
| **Worker** | A separate process that takes jobs and runs them |
| **Job** | One queued task: a function plus its arguments |
| **Enqueue** | Add a job to the queue without running it |
| **RQ** | Python library for background jobs on Redis |
| **Redis / Valkey** | In-memory store that holds the queue and results |
| **Polling** | Repeatedly asking "is it done yet?" |
| **API / endpoint** | A URL a program can call / one route of it |
| **GET / POST** | HTTP methods: read / create or trigger |
| **JSON** | Text format for structured data (`{"a": 1}`) |
| **FastAPI / uvicorn** | The web framework / the server that runs it |
| **async / await** | Wait for slow things without blocking everything else |
| **Promise** | A JavaScript "ticket" for a result that arrives later |
| **Thread** | A path of execution inside one program (shares memory) |
| **Process** | A running program with its own memory |
| **fork** | Copying a process (the cause of the macOS RQ crash) |
| **CORS** | Browser rule that blocks a page calling another origin unless allowed |
| **Docker / container** | A packaged program (Qdrant, Valkey) run in isolation |
| **docker compose** | Starts containers from a `docker-compose.yml` file |
| **venv** | A project's private Python and packages |
| **Environment variable** | A named value outside the code (the API key) |

---

## Status when these notes were written

- Done and checked: indexing (286 points in Qdrant), `chat.py` logic, `server.py` imports and routes, Valkey compose file valid and running.
- Not yet confirmed: the full run through the queue (`/chat` -> worker -> `/job-status` -> answer). The earlier worker run crashed on the macOS fork issue, so rerun the worker with `rq.SimpleWorker` and confirm.

## Ideas for what to do next

1. Add a time limit to the polling loop, and check `data.error`.
2. Add `CORSMiddleware`, then build a small HTML chat page that calls `/chat` and `/job-status`.
3. Add conversation memory and a question-rewriting step for follow-ups.
4. Try agentic RAG: make the Qdrant search a tool in the `agent.py` loop.
5. Add a Qdrant volume, passwords and retries, so it survives restarts.
