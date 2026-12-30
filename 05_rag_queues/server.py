from fastapi import FastAPI
from client.rq_client import queue
from queues.worker import process_query

app = FastAPI()

@app.get("/")
def root():
  return {"status": "server is up and running"}

@app.post("/chat")
def chat(query: str):
  job = queue.enqueue(process_query,query)
  return {"status": "queued", "job_id": job.id} 

@app.get("/job-status")
def job_status(job_id: str):
  job = queue.fetch_job(job_id)
  if job is None:
    return {"error": "job not found"}
  return {"status": job.get_status(), "result": job.result}

