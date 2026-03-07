import secrets

key = secrets.token_bytes(32)   # AES-256 key

with open("video.key", "wb") as f:
    f.write(key)

print("AES-256 key created successfully!")