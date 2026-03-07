import time
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pymongo import MongoClient
from datetime import datetime

# MongoDB connection
client = MongoClient("mongodb://localhost:27017/")
db = client["vms"]
collection = db["recordings"]

WATCH_FOLDER = "C:/Users/miradorwin/Desktop/media/recordings/cam1"

class VideoHandler(FileSystemEventHandler):

    def on_created(self, event):
        if event.is_directory:
            return

        if event.src_path.endswith(".mp4"):

            file_name = os.path.basename(event.src_path)

            metadata = {
                "cameraId": "cam1",
                "fileName": file_name,
                "fullPath": event.src_path,
                "recordedTime": datetime.now(),
                "createdAt": datetime.now()
            }

            collection.insert_one(metadata)

            print("Metadata stored:", metadata)


event_handler = VideoHandler()
observer = Observer()
observer.schedule(event_handler, WATCH_FOLDER, recursive=False)

observer.start()

print("Watching folder for new videos...")

try:
    while True:
        time.sleep(5)
except KeyboardInterrupt:
    observer.stop()

observer.join()