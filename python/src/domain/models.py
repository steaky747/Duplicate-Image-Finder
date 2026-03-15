from dataclasses import dataclass, field
from pathlib import Path
from typing import List

@dataclass(frozen=True)
class MediaFile:
    path: Path
    root_path: Path
    
    @property
    def relative_path(self) -> Path:
        return self.path.relative_to(self.root_path)
    
    @property
    def extension(self) -> str:
        return self.path.suffix.lower()

@dataclass
class DuplicateGroup:
    hash_value: str
    files: List[MediaFile] = field(default_factory=list)
    
    def sort_files(self):
        """Sort files by path length (shortest first), then alphabetical."""
        self.files.sort(key=lambda x: (len(str(x.path)), str(x.path)))
    
    @property
    def original(self) -> MediaFile:
        return self.files[0]
    
    @property
    def duplicates(self) -> List[MediaFile]:
        return self.files[1:]
