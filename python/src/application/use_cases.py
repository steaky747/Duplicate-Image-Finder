from typing import List, Dict, Callable, Optional, Protocol
from pathlib import Path
from src.domain.models import MediaFile, DuplicateGroup
from src.application.interfaces import HashingStrategy, FileSystemService, LoggerService
from datetime import datetime

class StatusCallback(Protocol):
    def __call__(self, status: str, progress: float = 0.0) -> None: ...

class ScanMediaUseCase:
    def __init__(self, file_system: FileSystemService, hashing: HashingStrategy, logger: LoggerService):
        self.file_system = file_system
        self.hashing = hashing
        self.logger = logger
        
        self.supported_extensions = {
            '.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif', '.tiff', '.heic', '.heif',
            '.mov', '.mp4', '.m4v', '.avi', '.mkv'
        }

    def execute(self, roots: List[Path], callback: Optional[StatusCallback] = None) -> List[DuplicateGroup]:
        if callback: callback("Scanning for files...")
        media_files = self.file_system.list_files(roots, self.supported_extensions)
        
        if not media_files:
            return []
            
        total = len(media_files)
        duplicates: Dict[str, DuplicateGroup] = {}
        
        for i, file in enumerate(media_files):
            if callback: callback(f"Analyzing {i+1}/{total}...", (i+1)/total)
            
            h = self.hashing.calculate_hash(file.path)
            if h:
                if h not in duplicates:
                    duplicates[h] = DuplicateGroup(h)
                duplicates[h].files.append(file)
                
        # Filter and sort
        final_groups = []
        for g in duplicates.values():
            if len(g.files) > 1:
                g.sort_files()
                final_groups.append(g)
                
        return final_groups

class OrganizeMediaUseCase:
    def __init__(self, file_system: FileSystemService, logger: LoggerService):
        self.file_system = file_system
        self.logger = logger

    def move_files(self, groups: List[DuplicateGroup], target_root: Path) -> List[tuple]:
        """Move non-original files to target_root while preserving relative paths."""
        moved_results = []
        for group in groups:
            for file in group.duplicates:
                # Sanitize root name: C:\ -> C_drive
                root_name = str(file.root_path).replace(":", "").replace("\\", "_").replace("/", "_").strip("_")
                dest_path = target_root / root_name / file.relative_path
                
                self.file_system.move_file(file.path, dest_path)
                moved_results.append((file.path, dest_path))
                
        return moved_results

    def delete_files(self, groups: List[DuplicateGroup]) -> List[Path]:
        deleted_results = []
        for group in groups:
            for file in group.duplicates:
                self.file_system.delete_file(file.path)
                deleted_results.append(file.path)
        return deleted_results
