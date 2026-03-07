import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend

def load_video_key():
    with open("video.key", "rb") as f:
        return f.read()

MASTER_KEY = load_video_key()


def decrypt_file(input_path, output_path):
    with open(input_path, "rb") as f:
        file_data = f.read()

    # First 16 bytes = IV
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

    with open(output_path, "wb") as f:
        f.write(data)

    print("✅ Decryption complete:", output_path)


# 🔹 Change this to your encrypted file
encrypted_file = "C:/Users/miradorwin/Desktop/media/recordings/cam1/2026-03-03_09-56-25.enc"

# 🔹 Output temporary mp4
output_file = encrypted_file.replace(".enc", "_decrypted.mp4")

decrypt_file(encrypted_file, output_file)