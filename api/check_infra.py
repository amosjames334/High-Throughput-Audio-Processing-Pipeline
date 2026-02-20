import sys
import os
import uuid

# Add parent dir to path to allow importing from common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.database import get_collection
from common.queue import get_redis_client

def check_mongo():
    print("Checking MongoDB connection...")
    try:
        col = get_collection("test_db", "test_col")
        test_id = str(uuid.uuid4())
        col.insert_one({"_id": test_id, "status": "alive"})
        doc = col.find_one({"_id": test_id})
        if doc and doc["status"] == "alive":
            # Clean up
            col.delete_one({"_id": test_id})
            print("SUCCESS: MongoDB is reachable and writable.")
            return True
        else:
            print("FAILURE: MongoDB write/read failed.")
            return False
    except Exception as e:
        print(f"FAILURE: MongoDB Exception: {e}")
        return False

def check_redis():
    print("Checking Redis connection...")
    try:
        r = get_redis_client()
        r.ping()
        print("SUCCESS: Redis ping successful.")
        
        # Test push/pop
        queue_name = "test_queue"
        val = str(uuid.uuid4())
        r.lpush(queue_name, val)
        popped = r.rpop(queue_name)
        if popped == val:
            print("SUCCESS: Redis queue operations working.")
            return True
        else:
            print(f"FAILURE: Redis pop mismatch. Expected {val}, got {popped}")
            return False
    except Exception as e:
        print(f"FAILURE: Redis Exception: {e}")
        return False

if __name__ == "__main__":
    mongo_ok = check_mongo()
    redis_ok = check_redis()
    
    if mongo_ok and redis_ok:
        print("ALL SYSTEMS GO.")
        sys.exit(0)
    else:
        print("SYSTEM CHECK FAILED.")
        sys.exit(1)
