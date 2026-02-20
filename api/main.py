import os
import uuid
import json
import asyncio
from fastapi import FastAPI, UploadFile, File, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import aiofiles
import redis.asyncio as aioredis
from common.queue import push_job
from common.database import get_collection
from common.vad import BufferedVAD

app = FastAPI(title="Audio Processing Pipeline")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development convenience
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "/app/shared_data" # Volume mapping
os.makedirs(UPLOAD_DIR, exist_ok=True)

def get_wav_header(pcm_data_size, sample_rate=16000, channels=1, bit_depth=16):
    """
    Generate a standard WAV header for raw PCM data.
    """
    file_size = 36 + pcm_data_size
    byte_rate = sample_rate * channels * bit_depth // 8
    block_align = channels * bit_depth // 8
    
    header = bytearray(b'RIFF')
    header.extend(file_size.to_bytes(4, 'little'))
    header.extend(b'WAVEfmt ')
    header.extend((16).to_bytes(4, 'little')) # Subchunk1Size
    header.extend((1).to_bytes(2, 'little'))  # AudioFormat (1=PCM)
    header.extend(channels.to_bytes(2, 'little'))
    header.extend(sample_rate.to_bytes(4, 'little'))
    header.extend(byte_rate.to_bytes(4, 'little'))
    header.extend(block_align.to_bytes(2, 'little'))
    header.extend(bit_depth.to_bytes(2, 'little'))
    header.extend(b'data')
    header.extend(pcm_data_size.to_bytes(4, 'little'))
    return header

class JobResponse(BaseModel):
    job_id: str
    status: str

@app.post("/upload", response_model=JobResponse)
async def upload_audio(file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{job_id}_{file.filename}")
    
    async with aiofiles.open(file_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            await buffer.write(chunk)
    
    jobs_col = get_collection("audio_pipeline", "jobs")
    jobs_col.insert_one({
        "job_id": job_id,
        "status": "queued",
        "filename": file.filename,
        "file_path": file_path,
        "result": None
    })
    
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

@app.get("/jobs")
async def list_jobs(limit: int = 20):
    jobs_col = get_collection("audio_pipeline", "jobs")
    # Sort by _id descending (newest first) since _id contains timestamp info in MongoDB
    cursor = jobs_col.find({}, {"_id": 0}).sort("_id", -1).limit(limit)
    return list(cursor)

# Helper to run VAD in thread
def run_vad_sync(vad, data):
    return list(vad.process_chunk(data))

@app.websocket("/ws/audio/{client_id}")
async def audio_websocket(websocket: WebSocket, client_id: str):
    await websocket.accept()
    try:
        print(f"Client {client_id} connecting...")
        # Note: BufferedVAD is not thread-safe if shared, but here it is per-client/connection
        # We pass it to the executor which runs in a thread. 
        # Since we await the executor, we are serialized effectively for this client, which is what we want.
        vad = BufferedVAD()
        print("VAD initialized.")
        
        # Async Redis for result stream
        redis_host = os.getenv("REDIS_HOST", "redis")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_client = aioredis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        pubsub = redis_client.pubsub()
        await pubsub.subscribe(f"result_{client_id}")
        
        receiver_task = asyncio.create_task(handle_audio_stream(websocket, client_id, vad))
        sender_task = asyncio.create_task(handle_result_stream(websocket, client_id, pubsub))
        
        done, pending = await asyncio.wait(
            [receiver_task, sender_task],
            return_when=asyncio.FIRST_COMPLETED,
        )
        
        for task in pending:
            task.cancel()
            
        await pubsub.unsubscribe()
        await redis_client.close()
            
    except WebSocketDisconnect:
        print(f"Client {client_id} disconnected")
    except Exception as e:
        import traceback
        print(f"Error in websocket handler: {e}")
        traceback.print_exc()
        await websocket.close(code=1011)

async def handle_audio_stream(websocket: WebSocket, client_id: str, vad: BufferedVAD):
    loop = asyncio.get_running_loop()
    try:
        while True:
            data = await websocket.receive_bytes()
            # DEBUG
            if len(data) > 0:
                 print(f"Received audio chunk: {len(data)} bytes, Hex: {data[:10].hex()}")

            # OPTIMIZATION 3: Offload VAD to thread
            # vad.process_chunk is a generator, so we collect it to a list in the thread
            segments = await loop.run_in_executor(None, run_vad_sync, vad, data)

            for segment in segments:
                # Segment detected
                print(f"Speech segment detected for client {client_id}, size: {len(segment)} bytes")
                job_id = str(uuid.uuid4())
                filename = f"stream_{client_id}_{job_id}.wav"
                file_path = os.path.join(UPLOAD_DIR, filename)
                
                # OPTIMIZATION 2: Non-blocking File I/O
                try:
                    header = get_wav_header(len(segment))
                    async with aiofiles.open(file_path, "wb") as f:
                        await f.write(header)
                        await f.write(segment)
                    print(f"Successfully saved segment to {file_path}")
                except Exception as e:
                    print(f"CRITICAL ERROR: Failed to write wav file: {e}")
                    continue
                
                try:
                    def _enqueue_job():
                        jobs_col = get_collection("audio_pipeline", "jobs")
                        jobs_col.insert_one({
                            "job_id": job_id,
                            "status": "queued",
                            "filename": filename,
                            "file_path": file_path,
                            "client_id": client_id,
                            "type": "stream",
                            "result": None
                        })
                        push_job("audio_queue", job_id)

                    await loop.run_in_executor(None, _enqueue_job)
                except Exception as e:
                    print(f"CRITICAL ERROR: Failed to enqueue job: {e}")
                    continue
                
                # Notify client that processing started for this segment (optional)
                await websocket.send_json({"type": "status", "job_id": job_id, "status": "processing"})
                print(f"DEBUG: Sent processing status to client for job {job_id}")
                
    except WebSocketDisconnect:
        # Expected
        pass
    except Exception as e:
        print(f"Error in audio stream: {e}")
        import traceback
        traceback.print_exc()

async def handle_result_stream(websocket: WebSocket, client_id: str, pubsub):
    # OPTIMIZATION 1: Async Iterator
    try:
        async for message in pubsub.listen():
            if message['type'] == 'message':
                data = json.loads(message['data'])
                await websocket.send_json({"type": "result", "data": data})
    except Exception as e:
        print(f"Error in result stream: {e}")

