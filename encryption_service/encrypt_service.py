import os
import time
import secrets
import json
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
from pymongo import MongoClient
from datetime import datetime


# -------------------------------------------------
# MongoDB Setup
# -------------------------------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["vms_database"]
metadata_collection = db["recordings"]


# -------------------------------------------------
# Configuration
# -------------------------------------------------
WATCH_FOLDER = "C:/Users/miradorwin/Desktop/media/recordings"
CHUNK_SIZE = 1024 * 1024   # 1MB

def load_video_key():
    with open("video.key", "rb") as f:
        key = f.read().strip()

    # ensure AES-256 key length
    return key[:32].ljust(32, b'\0')


MASTER_KEY = load_video_key()


# -------------------------------------------------
# Save Metadata To MongoDB
# -------------------------------------------------
def save_metadata_to_db(camera_id, date_part, output_path):
    filename = os.path.basename(output_path)
    time_part = filename.replace(".enc", "")

    metadata_doc = {
        "camera_id": camera_id,
        "date": date_part,
        "start_time": time_part,
        "file_path": output_path.replace("\\", "/"),
        "file_size": os.path.getsize(output_path),
        "created_at": datetime.utcnow()
    }

    metadata_collection.insert_one(metadata_doc)
    print(" Metadata stored in MongoDB")


# -------------------------------------------------
# Save Encrypted Metadata File (Axis Style)
# -------------------------------------------------
def save_encrypted_metadata_file(camera_id, date_part, output_path):
    filename = os.path.basename(output_path)
    time_part = filename.replace(".enc", "")

    metadata_data = {
        "camera_id": camera_id,
        "date": date_part,
        "start_time": time_part,
        "file_path": output_path.replace("\\", "/"),
        "file_size": os.path.getsize(output_path),
        "created_at": datetime.utcnow().isoformat()
    }

    metadata_bytes = json.dumps(metadata_data).encode()

    iv = secrets.token_bytes(16)

    cipher = Cipher(
        algorithms.AES(MASTER_KEY),
        modes.CBC(iv),
        backend=default_backend()
    )
    encryptor = cipher.encryptor()

    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(metadata_bytes) + padder.finalize()

    encrypted_metadata = encryptor.update(padded_data) + encryptor.finalize()

    meta_file_path = output_path.replace(".enc", ".meta")

    with open(meta_file_path, "wb") as f:
        f.write(iv + encrypted_metadata)

    print(" Encrypted metadata file created:", meta_file_path)


# -------------------------------------------------
# Encrypt File
# -------------------------------------------------
def encrypt_file(input_path):
    try:
        filename = os.path.basename(input_path)

        # Detect camera name from folder
        camera_id = os.path.basename(os.path.dirname(input_path))

        # Extract date and time from filename
        date_part = filename.split("_")[0]
        time_part = filename.split("_")[1].replace(".mp4", "")

        # Create folder structure: recordings/camera/date
        camera_folder = os.path.join(WATCH_FOLDER, camera_id)
        date_folder = os.path.join(camera_folder, date_part)
        os.makedirs(date_folder, exist_ok=True)

        # Save file as time.enc
        output_filename = f"{time_part}.enc"
        output_path = os.path.join(date_folder, output_filename)

        iv = secrets.token_bytes(16)

        cipher = Cipher(
            algorithms.AES(MASTER_KEY),
            modes.CBC(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()

        with open(input_path, "rb") as f:
            data = f.read()

        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(data) + padder.finalize()

        encrypted_data = encryptor.update(padded_data) + encryptor.finalize()

        with open(output_path, "wb") as f:
            f.write(iv + encrypted_data)

        # Delete original MP4
        for _ in range(10):
            try:
                os.remove(input_path)
                print("Encrypted and moved to:", output_path)

                # Save metadata in MongoDB
                save_metadata_to_db(camera_id, date_part, output_path)

                # Save encrypted metadata file
                save_encrypted_metadata_file(camera_id, date_part, output_path)

                return True

            except PermissionError:
                print("File locked, retry delete...")
                time.sleep(2)

        print("Could not delete original (still locked)")
        return False

    except Exception as e:
        print("Encryption error:", e)
        return False

# -------------------------------------------------
# Check File Stability
# -------------------------------------------------
def is_file_stable(file_path):
    try:
        size1 = os.path.getsize(file_path)
        time.sleep(2)
        size2 = os.path.getsize(file_path)
        return size1 == size2
    except:
        return False


# -------------------------------------------------
# Process File Safely
# -------------------------------------------------
def process_file_when_ready(file_path):
    print(" Waiting for file to stabilize...")

    while True:
        if not os.path.exists(file_path):
            return

        if is_file_stable(file_path):
            success = encrypt_file(file_path)
            if success:
                return

        time.sleep(3)


# -------------------------------------------------
# Watchdog Handler
# -------------------------------------------------
class VideoHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return

        if event.src_path.lower().endswith(".mp4"):
            print(" New file detected:", event.src_path)
            process_file_when_ready(event.src_path)


# -------------------------------------------------
# Start Watcher
# -------------------------------------------------
observer = Observer()
observer.schedule(VideoHandler(), WATCH_FOLDER, recursive=True)
observer.start()

print(" Watching folder for new MP4 files...")

try:
    while True:
        time.sleep(5)
except KeyboardInterrupt:
    observer.stop()

observer.join()