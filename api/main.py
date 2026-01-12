import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from common.queue import push_job
from common.database import get_collection

app = FastAPI(title="Audio Processing Pipeline")

UPLOAD_DIR = "/app/shared_data" # Volume mapping
os.makedirs(UPLOAD_DIR, exist_ok=True)

class JobResponse(BaseModel):
    job_id: str
    status: str

@app.post("/upload", response_model=JobResponse)
async def upload_audio(file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{job_id}_{file.filename}")
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Save initial status to DB
    jobs_col = get_collection("audio_pipeline", "jobs")
    jobs_col.insert_one({
        "job_id": job_id,
        "status": "queued",
        "filename": file.filename,
        "file_path": file_path,
        "result": None
    })
    
    # Push to queue
    push_job("audio_queue", job_id)
    
    return {"job_id": job_id, "status": "queued"}

@app.get("/status/{job_id}")
async def get_status(job_id: str):
    jobs_col = get_collection("audio_pipeline", "jobs")
    job = jobs_col.find_one({"job_id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job_id, "status": job["status"]}

@app.get("/result/{job_id}")
async def get_result(job_id: str):
    jobs_col = get_collection("audio_pipeline", "jobs")
    job = jobs_col.find_one({"job_id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")
    return job
