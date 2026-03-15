from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Optional
from src.domain.models import MediaFile, DuplicateGroup

class HashingStrategy(ABC):
    @abstractmethod
    def calculate_hash(self, file_path: Path) -> Optional[str]:
        pass

class FileSystemService(ABC):
    @abstractmethod
    def list_files(self, directories: List[Path], extensions: set) -> List[MediaFile]:
        pass
    
    @abstractmethod
    def move_file(self, source: Path, destination: Path):
        pass
    
    @abstractmethod
    def delete_file(self, path: Path):
        pass

class LoggerService(ABC):
    @abstractmethod
    def log(self, operation: str, content: str):
        pass
