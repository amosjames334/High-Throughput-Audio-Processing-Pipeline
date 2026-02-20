import os
import redis

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

_pool = redis.ConnectionPool(
    host=REDIS_HOST,
    port=REDIS_PORT,
    decode_responses=True,
    max_connections=20,
    socket_connect_timeout=5,
    retry_on_timeout=True,
)

def get_redis_client():
    return redis.Redis(connection_pool=_pool)

def push_job(queue_name: str, job_data: str):
    r = get_redis_client()
    r.lpush(queue_name, job_data)

def pop_job(queue_name: str):
    r = get_redis_client()
    return r.brpop(queue_name, timeout=5)

def publish_message(channel: str, message: str):
    r = get_redis_client()
    r.publish(channel, message)

def get_pubsub_client():
    r = get_redis_client()
    p = r.pubsub()
    return p
