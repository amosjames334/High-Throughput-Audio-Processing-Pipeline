import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017")

_client = None

def get_db_client():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, maxPoolSize=10, serverSelectionTimeoutMS=5000)
    return _client

def get_collection(db_name: str, collection_name: str):
    client = get_db_client()
    return client[db_name][collection_name]
