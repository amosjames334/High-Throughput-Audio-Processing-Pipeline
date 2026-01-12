import os

class StorageDriver:
    def upload(self, file_path: str, destination: str):
        raise NotImplementedError

    def download(self, source: str, destination: str):
        raise NotImplementedError

class LocalStorage(StorageDriver):
    def upload(self, file_path: str, destination: str):
        # Simulate upload by copying or moving. 
        # For local, we just ensure it's in the shared volume path.
        # In this project, we might just assume file_path IS the destination for local dev, 
        # or copy it to a 'storage' folder.
        pass

    def download(self, source: str, destination: str):
        pass

def get_storage_client():
    return LocalStorage()
