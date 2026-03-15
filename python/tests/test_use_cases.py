import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.domain.models import MediaFile, DuplicateGroup
from src.application.use_cases import ScanMediaUseCase, OrganizeMediaUseCase

def test_scan_media_use_case():
    # Arrange
    fs = MagicMock()
    hashing = MagicMock()
    logger = MagicMock()
    
    root = Path("/c/photos")
    file1 = MediaFile(root / "a.jpg", root)
    file2 = MediaFile(root / "a_copy.jpg", root)
    
    fs.list_files.return_value = [file1, file2]
    hashing.calculate_hash.return_value = "hash123"
    
    use_case = ScanMediaUseCase(fs, hashing, logger)
    
    # Act
    results = use_case.execute([root])
    
    # Assert
    assert len(results) == 1
    assert results[0].hash_value == "hash123"
    assert len(results[0].files) == 2
    assert results[0].original == file1 # a.jpg (shorter than a_copy.jpg)

def test_organize_media_move_files():
    # Arrange
    fs = MagicMock()
    logger = MagicMock()
    
    root = Path("C:/Photos")
    file1 = MediaFile(root / "a.jpg", root)
    file2 = MediaFile(root / "subdir/a.jpg", root)
    group = DuplicateGroup("h1", [file1, file2])
    
    use_case = OrganizeMediaUseCase(fs, logger)
    target_root = Path("D:/Duplicates")
    
    # Act
    results = use_case.move_files([group], target_root)
    
    # Assert
    assert len(results) == 1
    # Check if dest path preserved structure: target / root_sanitized / relative
    expected_dest = target_root / "C_Photos" / "subdir" / "a.jpg"
    fs.move_file.assert_called_once_with(file2.path, expected_dest)

def test_organize_media_delete_files():
    # Arrange
    fs = MagicMock()
    logger = MagicMock()
    
    root = Path("/c/photos")
    file1 = MediaFile(root / "a.jpg", root)
    file2 = MediaFile(root / "a_dup.jpg", root)
    group = DuplicateGroup("h1", [file1, file2])
    
    use_case = OrganizeMediaUseCase(fs, logger)
    
    # Act
    results = use_case.delete_files([group])
    
    # Assert
    assert len(results) == 1
    fs.delete_file.assert_called_once_with(file2.path)
