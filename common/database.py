import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://mongo:27017")

def get_db_client():
    return MongoClient(MONGO_URI)

def get_collection(db_name: str, collection_name: str):
    client = get_db_client()
    return client[db_name][collection_name]
