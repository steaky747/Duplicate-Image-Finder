import hashlib
from pathlib import Path
from PIL import Image
import imagehash
from typing import Optional
from src.application.interfaces import HashingStrategy

class MD5HashingStrategy(HashingStrategy):
    def calculate_hash(self, file_path: Path) -> Optional[str]:
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return None

class PHashHashingStrategy(HashingStrategy):
    def __init__(self, hash_size: int = 12):
        self.hash_size = hash_size

    def calculate_hash(self, file_path: Path) -> Optional[str]:
        # Only for images
        if file_path.suffix.lower() not in {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.heic', '.heif'}:
            # Fallback to MD5 or return None? 
            # For simplicity in similar detection, we return None for videos
            return None
            
        try:
            with Image.open(file_path) as img:
                return str(imagehash.phash(img, hash_size=self.hash_size))
        except Exception:
            return None
