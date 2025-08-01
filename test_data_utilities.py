"""
Unit tests for Data Utilities module.
Tests backup, restore, export/import, and maintenance operations.
"""

import pytest
import asyncio
import json
import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from typing import List, Dict, Any

from data_utilities import DataUtilities
from data_models import DataEntry, DataType
from knowledge_base import KnowledgeBase
from error_handler import StorageError, ValidationError


class TestDataUtilities:
    """Test suite for DataUtilities class."""
    
    @pytest.fixture
    async def mock_knowledge_base(self):
        """Create a mock knowledge base for testing."""
        kb = Mock(spec=KnowledgeBase)
        kb.get_all_entries = AsyncMock()
        kb.get_entry = AsyncMock()
        kb.save_entry = AsyncMock()
        kb.delete_entry = AsyncMock()
        kb.rebuild_index = AsyncMock()
        return kb
    
    @pytest.fixture
    def sample_entries(self):
        """Create sample data entries for testing."""
        return [
            DataEntry(
                id="entry1",
                content="Tôi tên là Nguyễn Văn A, số điện thoại 0123456789",
                data_type=DataType.PERSONAL_INFO,
                metadata={"source": "user_input"},
                created_at=datetime.now() - timedelta(days=5),
                updated_at=datetime.now() - timedelta(days=2),
                is_encrypted=True,
                tags=["personal", "contact"]
            ),
            DataEntry(
                id="entry2",
                content="Ghi chú về dự án ABC",
                data_type=DataType.NOTE,
                metadata={"project": "ABC"},
                created_at=datetime.now() - timedelta(days=3),
                updated_at=datetime.now() - timedelta(days=1),
                is_encrypted=False,
                tags=["work", "project"]
            ),
            DataEntry(
                id="entry3",
                content="",  # Empty content for cleanup testing
                data_type=DataType.OTHER,
                metadata={},
                created_at=datetime.now() - timedelta(days=1),
                updated_at=datetime.now(),
                is_encrypted=False,
                tags=[]
            )
        ]
    
    @pytest.fixture
    async def data_utilities(self, mock_knowledge_base):
        """Create DataUtilities instance with mock knowledge base."""
        with tempfile.TemporaryDirectory() as temp_dir:
            utils = DataUtilities(mock_knowledge_base, temp_dir)
            yield utils
    
    @pytest.mark.asyncio
    async def test_create_backup_json(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test creating JSON backup."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_path = Path(temp_dir) / "test_backup.json"
            result = await data_utilities.create_backup(
                backup_path=str(backup_path),
                compress=False
            )
        
        # Verify
        assert result["success"] is True
        assert result["total_entries"] == 3
        assert result["compressed"] is False
        assert Path(result["backup_path"]).exists()
        
        # Verify backup content
        with open(result["backup_path"], 'r', encoding='utf-8') as f:
            backup_data = json.load(f)
        
        assert backup_data["version"] == "1.0"
        assert backup_data["total_entries"] == 3
        assert len(backup_data["entries"]) == 3
        assert backup_data["entries"][0]["id"] == "entry1"
    
    @pytest.mark.asyncio
    async def test_create_backup_compressed(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test creating compressed backup."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_path = Path(temp_dir) / "test_backup.zip"
            result = await data_utilities.create_backup(
                backup_path=str(backup_path),
                compress=True
            )
        
        # Verify
        assert result["success"] is True
        assert result["compressed"] is True
        assert Path(result["backup_path"]).exists()
        
        # Verify compressed backup content
        with zipfile.ZipFile(result["backup_path"], 'r') as zipf:
            assert "backup.json" in zipf.namelist()
            with zipf.open("backup.json") as f:
                backup_data = json.loads(f.read().decode('utf-8'))
                assert backup_data["total_entries"] == 3
    
    @pytest.mark.asyncio
    async def test_create_backup_auto_path(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test creating backup with auto-generated path."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        result = await data_utilities.create_backup()
        
        # Verify
        assert result["success"] is True
        assert "backup_" in result["backup_path"]
        assert result["backup_path"].endswith(".zip")  # Default is compressed
    
    @pytest.mark.asyncio
    async def test_restore_backup_json(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test restoring from JSON backup."""
        # Setup - Create backup first
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        mock_knowledge_base.get_entry.return_value = None  # No existing entries
        mock_knowledge_base.save_entry.return_value = "saved"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_path = Path(temp_dir) / "test_backup.json"
            await data_utilities.create_backup(backup_path=str(backup_path), compress=False)
            
            # Execute restore
            result = await data_utilities.restore_backup(str(backup_path))
        
        # Verify
        assert result["success"] is True
        assert result["restored_count"] == 3
        assert result["skipped_count"] == 0
        assert result["error_count"] == 0
        assert mock_knowledge_base.save_entry.call_count == 3
    
    @pytest.mark.asyncio
    async def test_restore_backup_skip_existing(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test restoring backup with existing entries (skip mode)."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        mock_knowledge_base.get_entry.return_value = sample_entries[0]  # Entry exists
        
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_path = Path(temp_dir) / "test_backup.json"
            await data_utilities.create_backup(backup_path=str(backup_path), compress=False)
            
            # Execute restore without overwrite
            result = await data_utilities.restore_backup(
                str(backup_path), 
                overwrite_existing=False
            )
        
        # Verify
        assert result["success"] is True
        assert result["skipped_count"] > 0
        assert mock_knowledge_base.save_entry.call_count == 0
    
    @pytest.mark.asyncio
    async def test_restore_backup_overwrite(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test restoring backup with overwrite mode."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        mock_knowledge_base.get_entry.return_value = sample_entries[0]  # Entry exists
        mock_knowledge_base.save_entry.return_value = "saved"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_path = Path(temp_dir) / "test_backup.json"
            await data_utilities.create_backup(backup_path=str(backup_path), compress=False)
            
            # Execute restore with overwrite
            result = await data_utilities.restore_backup(
                str(backup_path), 
                overwrite_existing=True
            )
        
        # Verify
        assert result["success"] is True
        assert result["restored_count"] == 3
        assert mock_knowledge_base.save_entry.call_count == 3
    
    @pytest.mark.asyncio
    async def test_export_data_json(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test exporting data to JSON format."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "export.json"
            result = await data_utilities.export_data(
                str(export_path), 
                format_type="json"
            )
        
        # Verify
        assert result["success"] is True
        assert result["exported_count"] == 3
        assert result["format"] == "json"
        assert Path(result["export_path"]).exists()
        
        # Verify export content
        with open(result["export_path"], 'r', encoding='utf-8') as f:
            export_data = json.load(f)
        
        assert export_data["total_entries"] == 3
        assert len(export_data["entries"]) == 3
    
    @pytest.mark.asyncio
    async def test_export_data_csv(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test exporting data to CSV format."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "export.csv"
            result = await data_utilities.export_data(
                str(export_path), 
                format_type="csv"
            )
        
        # Verify
        assert result["success"] is True
        assert result["format"] == "csv"
        assert Path(result["export_path"]).exists()
        
        # Verify CSV content
        with open(result["export_path"], 'r', encoding='utf-8') as f:
            content = f.read()
            assert "ID,Content,Data Type" in content
            assert "entry1" in content
    
    @pytest.mark.asyncio
    async def test_export_data_txt(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test exporting data to TXT format."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "export.txt"
            result = await data_utilities.export_data(
                str(export_path), 
                format_type="txt"
            )
        
        # Verify
        assert result["success"] is True
        assert result["format"] == "txt"
        assert Path(result["export_path"]).exists()
        
        # Verify TXT content
        with open(result["export_path"], 'r', encoding='utf-8') as f:
            content = f.read()
            assert "Data Export" in content
            assert "ID: entry1" in content
    
    @pytest.mark.asyncio
    async def test_export_data_filtered(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test exporting data with filters."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute - filter by data type
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "export.json"
            result = await data_utilities.export_data(
                str(export_path),
                data_types=[DataType.PERSONAL_INFO],
                format_type="json"
            )
        
        # Verify
        assert result["success"] is True
        assert result["exported_count"] == 1  # Only personal info entries
        
        # Verify filtered content
        with open(result["export_path"], 'r', encoding='utf-8') as f:
            export_data = json.load(f)
        
        assert export_data["total_entries"] == 1
        assert export_data["entries"][0]["data_type"] == "personal_info"
    
    @pytest.mark.asyncio
    async def test_import_data_json(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test importing data from JSON format."""
        # Setup - Create export first
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        mock_knowledge_base.get_entry.return_value = None  # No existing entries
        mock_knowledge_base.save_entry.return_value = "saved"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "export.json"
            await data_utilities.export_data(str(export_path), format_type="json")
            
            # Execute import
            result = await data_utilities.import_data(
                str(export_path), 
                format_type="json"
            )
        
        # Verify
        assert result["success"] is True
        assert result["imported_count"] == 3
        assert result["skipped_count"] == 0
        assert mock_knowledge_base.save_entry.call_count == 3
    
    @pytest.mark.asyncio
    async def test_cleanup_data_duplicates(self, data_utilities, mock_knowledge_base):
        """Test cleanup data with duplicate removal."""
        # Setup - Create entries with duplicates
        duplicate_entries = [
            DataEntry(
                id="entry1",
                content="Same content",
                data_type=DataType.NOTE,
                metadata={},
                created_at=datetime.now(),
                updated_at=datetime.now(),
                is_encrypted=False,
                tags=[]
            ),
            DataEntry(
                id="entry2",
                content="Same content",  # Duplicate
                data_type=DataType.NOTE,
                metadata={},
                created_at=datetime.now(),
                updated_at=datetime.now(),
                is_encrypted=False,
                tags=[]
            ),
            DataEntry(
                id="entry3",
                content="Different content",
                data_type=DataType.NOTE,
                metadata={},
                created_at=datetime.now(),
                updated_at=datetime.now(),
                is_encrypted=False,
                tags=[]
            )
        ]
        
        mock_knowledge_base.get_all_entries.return_value = duplicate_entries
        mock_knowledge_base.delete_entry.return_value = True
        mock_knowledge_base.rebuild_index.return_value = None
        
        # Execute
        result = await data_utilities.cleanup_data(remove_duplicates=True)
        
        # Verify
        assert result["success"] is True
        assert result["original_count"] == 3
        assert result["removed_duplicates"] == 1
        assert mock_knowledge_base.delete_entry.call_count == 1
    
    @pytest.mark.asyncio
    async def test_cleanup_data_empty(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test cleanup data with empty entry removal."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        mock_knowledge_base.delete_entry.return_value = True
        mock_knowledge_base.rebuild_index.return_value = None
        
        # Execute
        result = await data_utilities.cleanup_data(remove_empty=True)
        
        # Verify
        assert result["success"] is True
        assert result["removed_empty"] == 1  # entry3 has empty content
        assert mock_knowledge_base.delete_entry.call_count == 1
    
    @pytest.mark.asyncio
    async def test_cleanup_data_old_entries(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test cleanup data with old entry removal."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        mock_knowledge_base.delete_entry.return_value = True
        mock_knowledge_base.rebuild_index.return_value = None
        
        # Execute - remove entries older than 4 days
        result = await data_utilities.cleanup_data(days_old=4)
        
        # Verify
        assert result["success"] is True
        assert result["removed_old"] == 1  # entry1 is 5 days old
        assert mock_knowledge_base.delete_entry.call_count == 1
    
    @pytest.mark.asyncio
    async def test_get_storage_stats(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test getting storage statistics."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        result = await data_utilities.get_storage_stats()
        
        # Verify
        assert "total_entries" in result
        assert "total_content_size" in result
        assert "data_type_distribution" in result
        assert "oldest_entry_date" in result
        assert "newest_entry_date" in result
        assert result["total_entries"] == 3
        assert "personal_info" in result["data_type_distribution"]
        assert "note" in result["data_type_distribution"]
    
    @pytest.mark.asyncio
    async def test_backup_error_handling(self, data_utilities, mock_knowledge_base):
        """Test backup error handling."""
        # Setup - Mock error
        mock_knowledge_base.get_all_entries.side_effect = Exception("Database error")
        
        # Execute
        result = await data_utilities.create_backup()
        
        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "Lỗi khi tạo backup" in result["error"]
    
    @pytest.mark.asyncio
    async def test_restore_nonexistent_file(self, data_utilities):
        """Test restoring from non-existent backup file."""
        # Execute
        result = await data_utilities.restore_backup("nonexistent.json")
        
        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "không tồn tại" in result["error"]
    
    @pytest.mark.asyncio
    async def test_export_unsupported_format(self, data_utilities, mock_knowledge_base, sample_entries):
        """Test exporting with unsupported format."""
        # Setup
        mock_knowledge_base.get_all_entries.return_value = sample_entries
        
        # Execute
        with tempfile.TemporaryDirectory() as temp_dir:
            export_path = Path(temp_dir) / "export.xml"
            result = await data_utilities.export_data(
                str(export_path), 
                format_type="xml"  # Unsupported
            )
        
        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "không được hỗ trợ" in result["error"]
    
    @pytest.mark.asyncio
    async def test_import_unsupported_format(self, data_utilities):
        """Test importing with unsupported format."""
        # Execute
        with tempfile.NamedTemporaryFile(suffix=".xml") as temp_file:
            result = await data_utilities.import_data(
                temp_file.name, 
                format_type="xml"  # Unsupported
            )
        
        # Verify
        assert result["success"] is False
        assert "error" in result
        assert "không được hỗ trợ" in result["error"]
    
    def test_filter_entries_by_type(self, data_utilities, sample_entries):
        """Test filtering entries by data type."""
        # Execute
        filtered = data_utilities._filter_entries(
            sample_entries, 
            data_types=[DataType.PERSONAL_INFO]
        )
        
        # Verify
        assert len(filtered) == 1
        assert filtered[0].data_type == DataType.PERSONAL_INFO
    
    def test_filter_entries_by_date_range(self, data_utilities, sample_entries):
        """Test filtering entries by date range."""
        # Setup
        start_date = datetime.now() - timedelta(days=4)
        end_date = datetime.now() - timedelta(days=2)
        
        # Execute
        filtered = data_utilities._filter_entries(
            sample_entries,
            date_range=(start_date, end_date)
        )
        
        # Verify - Should include entry1 (created 5 days ago, but we're filtering by creation date)
        assert len(filtered) == 1
        assert filtered[0].id == "entry2"  # Created 3 days ago
    
    def test_validate_backup_format_valid(self, data_utilities):
        """Test backup format validation with valid data."""
        # Setup
        valid_backup = {
            "version": "1.0",
            "created_at": datetime.now().isoformat(),
            "entries": []
        }
        
        # Execute
        result = data_utilities._validate_backup_format(valid_backup)
        
        # Verify
        assert result is True
    
    def test_validate_backup_format_invalid(self, data_utilities):
        """Test backup format validation with invalid data."""
        # Setup
        invalid_backup = {
            "version": "1.0"
            # Missing required fields
        }
        
        # Execute
        result = data_utilities._validate_backup_format(invalid_backup)
        
        # Verify
        assert result is False
    
    def test_validate_entry_data_valid(self, data_utilities, sample_entries):
        """Test entry data validation with valid entry."""
        # Execute
        result = data_utilities._validate_entry_data(sample_entries[0])
        
        # Verify
        assert result is True
    
    def test_validate_entry_data_invalid(self, data_utilities):
        """Test entry data validation with invalid entry."""
        # Setup
        invalid_entry = DataEntry(
            id="",  # Empty ID
            content="Valid content",
            data_type=DataType.NOTE,
            metadata={},
            created_at=datetime.now(),
            updated_at=datetime.now(),
            is_encrypted=False,
            tags=[]
        )
        
        # Execute
        result = data_utilities._validate_entry_data(invalid_entry)
        
        # Verify
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__])