import shutil
import os
from pathlib import Path
from typing import List, Set
from src.application.interfaces import FileSystemService
from src.domain.models import MediaFile

class LocalFileSystemService(FileSystemService):
    def list_files(self, directories: List[Path], extensions: Set[str]) -> List[MediaFile]:
        all_files = []
        for root_path in directories:
            # We use rglob to find all files with given extensions
            found_paths = []
            for ext in extensions:
                found_paths.extend(root_path.rglob(f"*{ext}"))
                found_paths.extend(root_path.rglob(f"*{ext.upper()}"))
            
            # Remove duplicates from upper/lower glob and wrap in MediaFile
            unique_paths = set(found_paths)
            for p in unique_paths:
                all_files.append(MediaFile(p, root_path))
        
        # Sort for deterministic behavior
        return sorted(all_files, key=lambda x: str(x.path))

    def move_file(self, source: Path, destination: Path):
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        # Handle collision
        final_dest = destination
        counter = 1
        while final_dest.exists():
            final_dest = destination.parent / f"{destination.stem}_{counter}{destination.suffix}"
            counter += 1
            
        shutil.move(str(source), str(final_dest))

    def delete_file(self, path: Path):
        path.unlink()
