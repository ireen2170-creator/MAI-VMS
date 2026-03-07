import os
import json
from cryptography.fernet import Fernet
from hachoir.parser import createParser
from hachoir.metadata import extractMetadata

# --- CONFIGURATION ---
# Path where your videos are
VIDEO_DIR = r"C:\Users\miradorwin\Desktop\media\recordings\cam1"
# Path where metadata should be saved
META_DIR = r"C:\Users\miradorwin\Desktop\media\recordings\metadata"
KEY_FILE = "secret.key"

def load_or_create_key():
    if not os.path.exists(KEY_FILE):
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        return key
    with open(KEY_FILE, "rb") as f:
        return f.read()

def get_video_info(file_path):
    parser = createParser(file_path)
    if not parser:
        return None
    with parser:
        metadata = extractMetadata(parser)
        if metadata:
            return metadata.exportDictionary()
    return None

def sync_metadata():
    # Ensure the metadata directory exists
    if not os.path.exists(META_DIR):
        os.makedirs(META_DIR)
        
    key = load_or_create_key()
    fernet = Fernet(key)
    
    # Filter for MP4s in the cam1 folder
    mp4_files = [f for f in os.listdir(VIDEO_DIR) if f.lower().endswith('.mp4')]
    
    print(f"Scanning: {VIDEO_DIR}")
    print(f"Saving to: {META_DIR}\n")

    for filename in mp4_files:
        # Match your format: 2026-03-03_10-21-26.meta
        base_name = os.path.splitext(filename)[0]
        meta_filename = f"{base_name}.meta"
        
        video_path = os.path.join(VIDEO_DIR, filename)
        meta_path = os.path.join(META_DIR, meta_filename)
        
        # Extract and Encrypt
        video_data = get_video_info(video_path)
        
        if video_data:
            encrypted_content = fernet.encrypt(json.dumps(video_data).encode())
            
            with open(meta_path, "wb") as f:
                f.write(encrypted_content)
            
            print(f"Synced: {filename} -> metadata\\{meta_filename}")

if __name__ == "__main__":
    sync_metadata()
    print("\nProcess finished.")