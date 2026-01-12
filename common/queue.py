import os
import redis

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

def get_redis_client():
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

def push_job(queue_name: str, job_data: str):
    r = get_redis_client()
    r.lpush(queue_name, job_data)

def pop_job(queue_name: str):
    r = get_redis_client()
    return r.brpop(queue_name, timeout=5)
