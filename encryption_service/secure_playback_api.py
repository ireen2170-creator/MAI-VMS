from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pymongo import MongoClient
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import io
import os

app = FastAPI()

# MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["vms_database"]
collection = db["recordings"]

# Load video encryption key
def load_video_key():
    with open("video.key", "rb") as f:
        return f.read()

MASTER_KEY = load_video_key()


def decrypt_file_to_memory(file_path):
    with open(file_path, "rb") as f:
        file_data = f.read()

    iv = file_data[:16]
    encrypted_data = file_data[16:]

    cipher = Cipher(
        algorithms.AES(MASTER_KEY),
        modes.CBC(iv),
        backend=default_backend()
    )
    decryptor = cipher.decryptor()

    padded_data = decryptor.update(encrypted_data) + decryptor.finalize()

    unpadder = padding.PKCS7(128).unpadder()
    data = unpadder.update(padded_data) + unpadder.finalize()

    return io.BytesIO(data)


@app.get("/play")
def play(camera_id: str, date: str, start_time: str):
    doc = collection.find_one({
        "camera_id": camera_id,
        "date": date,
        "start_time": start_time
    })

    if not doc:
        raise HTTPException(status_code=404, detail="Recording not found")

    encrypted_path = doc["file_path"]

    if not os.path.exists(encrypted_path):
        raise HTTPException(status_code=404, detail="File missing")

    decrypted_stream = decrypt_file_to_memory(encrypted_path)

    return StreamingResponse(
        decrypted_stream,
        media_type="video/mp4"
    )