import time
import os
import sys
import json

# Force unbuffered output
sys.stdout.reconfigure(line_buffering=True)
from common.queue import pop_job, publish_message
from common.database import get_collection
from worker.ml_handler import MLHandler

if __name__ == "__main__":
    print("Worker service started...", flush=True)

    # Initialize Models (Warm-up) - Canary 2.5B load can take 2-5 min
    ml_handler = MLHandler()
    print("All models ready. Connecting to Redis/Mongo and starting job loop...", flush=True)

    jobs_col = get_collection("audio_pipeline", "jobs")
    print("Waiting for jobs on queue 'audio_queue'...", flush=True)
    
    BATCH_SIZE = 4
    BATCH_TIMEOUT = 5 # seconds
    
    while True:
        batch = []
        start_time = time.time()
        
        # Collect Batch
        while len(batch) < BATCH_SIZE:
            # Check timeout
            if batch and (time.time() - start_time > BATCH_TIMEOUT):
                break
                
            queue_item = pop_job("audio_queue")
            if queue_item:
                _, job_id = queue_item
                print(f"Adding job to batch: {job_id}")
                
                # Update status to processing
                jobs_col.update_one({"job_id": job_id}, {"$set": {"status": "processing"}})
                
                # Get job details
                job = jobs_col.find_one({"job_id": job_id})
                if job:
                    batch.append(job)
                else:
                    print(f"Job {job_id} details not found.")
            else:
                # If queue empty and we have items, break to process
                if batch:
                    break
                # If queue empty and no items, wait a bit
                time.sleep(0.5)

        # Process Batch
        if batch:
            print(f"Processing batch of {len(batch)} items...")
            file_paths = [j["file_path"] for j in batch]
            
            # Run inference
            results = ml_handler.process_batch(file_paths)
            
            # Update DB with results
            for job, result in zip(batch, results):
                job_id = job["job_id"]
                if result.get("error"):
                    print(f"Job {job_id} failed: {result['error']}")
                    jobs_col.update_one(
                        {"job_id": job_id},
                        {"$set": {"status": "failed", "error": result["error"]}}
                    )
                    # Publish error if client_id exists
                    if job.get("client_id"):
                        publish_message(f"result_{job['client_id']}", json.dumps({"error": result["error"], "job_id": job_id}))
                else:
                    print(f"Job {job_id} completed.")
                    jobs_col.update_one(
                        {"job_id": job_id},
                        {"$set": {"status": "completed", "result": result}}
                    )
                    if job.get("client_id"):
                        result_with_id = {**result, "job_id": job_id}
                        publish_message(f"result_{job['client_id']}", json.dumps(result_with_id))
