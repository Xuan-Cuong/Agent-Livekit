"""
Unit tests for DataManager class.
Tests the coordination between components and data management workflows.
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

from data_manager import DataManager, DataManagerError
from data_models import DataType, DataEntry
from knowledge_base import KnowledgeBase
from data_classifier import DataClassifier
from search_engine import SearchEngine


class TestDataManager:
    """Test suite for DataManager class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def data_manager(self, temp_dir):
        """Create DataManager instance for testing."""
        return DataManager(storage_path=temp_dir, encryption_password="test_password")
    
    @pytest.fixture
    def sample_personal_data(self):
        """Sample personal information data."""
        return "Tên: Nguyễn Văn An, tuổi: 30, địa chỉ: Hà Nội, nghề nghiệp: kỹ sư"
    
    @pytest.fixture
    def sample_contact_data(self):
        """Sample contact information data."""
        return "Số điện thoại: 0123456789, email: test@example.com, facebook: testuser"
    
    @pytest.fixture
    def sample_document_data(self):
        """Sample document data."""
        return "Báo cáo tháng 12/2024\nNội dung báo cáo về tình hình kinh doanh..."
    
    def test_initialization(self, temp_dir):
        """Test DataManager initialization."""
        dm = DataManager(storage_path=temp_dir, encryption_password="test_pass")
        
        assert dm.storage_path == temp_dir
        assert dm.encryption_password == "test_pass"
        assert isinstance(dm.knowledge_base, KnowledgeBase)
        assert isinstance(dm.classifier, DataClassifier)
        assert isinstance(dm.search_engine, SearchEngine)
    
    @pytest.mark.asyncio
    async def test_store_data_success(self, data_manager, sample_personal_data):
        """Test successful data storage."""
        result = await data_manager.store_data(sample_personal_data)
        
        assert result['success'] is True
        assert 'entry_id' in result
        assert result['data_type'] == DataType.PERSONAL_INFO.value
        assert 'classification_confidence' in result
        assert 'created_at' in result
        assert 'Dữ liệu đã được lưu trữ thành công' in result['message']
    
    @pytest.mark.asyncio
    async def test_store_data_with_explicit_type(self, data_manager):
        """Test data storage with explicit data type."""
        data = "This is a test note"
        result = await data_manager.store_data(data, data_type="note")
        
        assert result['success'] is True
        assert result['data_type'] == DataType.NOTE.value
    
    @pytest.mark.asyncio
    async def test_store_data_with_tags_and_metadata(self, data_manager):
        """Test data storage with tags and metadata."""
        data = "Test data with tags"
        tags = ["test", "sample"]
        metadata = {"source": "unit_test"}
        
        result = await data_manager.store_data(data, tags=tags, metadata=metadata)
        
        assert result['success'] is True
        assert result['tags'] == tags
        
        # Verify data was stored correctly
        entry = await data_manager.knowledge_base.get_entry(result['entry_id'])
        assert entry.tags == tags
        assert entry.metadata['source'] == "unit_test"
    
    @pytest.mark.asyncio
    async def test_store_data_empty_content(self, data_manager):
        """Test storing empty data raises error."""
        with pytest.raises(DataManagerError, match="Data content cannot be empty"):
            await data_manager.store_data("")
        
        with pytest.raises(DataManagerError, match="Data content cannot be empty"):
            await data_manager.store_data("   ")
    
    @pytest.mark.asyncio
    async def test_store_data_invalid_type(self, data_manager):
        """Test storing data with invalid type falls back to auto-classification."""
        data = "Test data"
        result = await data_manager.store_data(data, data_type="invalid_type")
        
        assert result['success'] is True
        # Should fall back to auto-classification
        assert result['data_type'] in [dt.value for dt in DataType]
    
    @pytest.mark.asyncio
    async def test_search_data_success(self, data_manager, sample_personal_data):
        """Test successful data search."""
        # Store data first
        store_result = await data_manager.store_data(sample_personal_data)
        entry_id = store_result['entry_id']
        
        # Search for the data
        search_result = await data_manager.search_data("Nguyễn Văn An")
        
        assert search_result['success'] is True
        assert search_result['total_results'] > 0
        assert len(search_result['results']) > 0
        
        # Check if our entry is in results
        found_entry = None
        for result in search_result['results']:
            if result['entry_id'] == entry_id:
                found_entry = result
                break
        
        assert found_entry is not None
        assert found_entry['content'] == sample_personal_data
        assert found_entry['data_type'] == DataType.PERSONAL_INFO.value
    
    @pytest.mark.asyncio
    async def test_search_data_with_filters(self, data_manager, sample_personal_data, sample_contact_data):
        """Test search with filters."""
        # Store different types of data
        await data_manager.store_data(sample_personal_data)
        await data_manager.store_data(sample_contact_data)
        
        # Search with data type filter
        search_result = await data_manager.search_data(
            "test", 
            filters={'data_type': DataType.CONTACT.value}
        )
        
        assert search_result['success'] is True
        # Should only return contact entries
        for result in search_result['results']:
            assert result['data_type'] == DataType.CONTACT.value
    
    @pytest.mark.asyncio
    async def test_search_data_empty_query(self, data_manager):
        """Test search with empty query raises error."""
        with pytest.raises(DataManagerError, match="Search query cannot be empty"):
            await data_manager.search_data("")
        
        with pytest.raises(DataManagerError, match="Search query cannot be empty"):
            await data_manager.search_data("   ")
    
    @pytest.mark.asyncio
    async def test_search_data_no_results(self, data_manager):
        """Test search with no matching results."""
        search_result = await data_manager.search_data("nonexistent_query_12345")
        
        assert search_result['success'] is True
        assert search_result['total_results'] == 0
        assert len(search_result['results']) == 0
        assert 'Không tìm thấy kết quả nào' in search_result['message']
    
    @pytest.mark.asyncio
    async def test_search_data_with_limit(self, data_manager):
        """Test search with result limit."""
        # Store multiple entries
        for i in range(5):
            await data_manager.store_data(f"Test data {i}")
        
        # Search with limit
        search_result = await data_manager.search_data("Test data", limit=3)
        
        assert search_result['success'] is True
        assert len(search_result['results']) <= 3
    
    @pytest.mark.asyncio
    async def test_update_data_success(self, data_manager, sample_personal_data):
        """Test successful data update."""
        # Store data first
        store_result = await data_manager.store_data(sample_personal_data)
        entry_id = store_result['entry_id']
        
        # Update the data
        new_data = "Tên: Nguyễn Văn Bình, tuổi: 35, địa chỉ: TP.HCM"
        update_result = await data_manager.update_data(entry_id, new_data)
        
        assert update_result['success'] is True
        assert update_result['entry_id'] == entry_id
        assert 'đã được cập nhật thành công' in update_result['message']
        
        # Verify the update
        updated_entry = await data_manager.knowledge_base.get_entry(entry_id)
        assert updated_entry.content == new_data
    
    @pytest.mark.asyncio
    async def test_update_data_with_tags_and_metadata(self, data_manager):
        """Test updating data with new tags and metadata."""
        # Store data first
        store_result = await data_manager.store_data("Original data")
        entry_id = store_result['entry_id']
        
        # Update with new tags and metadata
        new_data = "Updated data"
        new_tags = ["updated", "test"]
        new_metadata = {"version": "2.0"}
        
        update_result = await data_manager.update_data(
            entry_id, new_data, new_tags=new_tags, new_metadata=new_metadata
        )
        
        assert update_result['success'] is True
        assert update_result['tags'] == new_tags
        
        # Verify the update
        updated_entry = await data_manager.knowledge_base.get_entry(entry_id)
        assert updated_entry.content == new_data
        assert updated_entry.tags == new_tags
        assert updated_entry.metadata['version'] == "2.0"
    
    @pytest.mark.asyncio
    async def test_update_data_nonexistent_entry(self, data_manager):
        """Test updating non-existent entry raises error."""
        with pytest.raises(DataManagerError, match="Entry with ID 'nonexistent' not found"):
            await data_manager.update_data("nonexistent", "new data")
    
    @pytest.mark.asyncio
    async def test_update_data_empty_identifier(self, data_manager):
        """Test updating with empty identifier raises error."""
        with pytest.raises(DataManagerError, match="Entry identifier cannot be empty"):
            await data_manager.update_data("", "new data")
    
    @pytest.mark.asyncio
    async def test_update_data_empty_content(self, data_manager, sample_personal_data):
        """Test updating with empty content raises error."""
        # Store data first
        store_result = await data_manager.store_data(sample_personal_data)
        entry_id = store_result['entry_id']
        
        with pytest.raises(DataManagerError, match="New data content cannot be empty"):
            await data_manager.update_data(entry_id, "")
    
    @pytest.mark.asyncio
    async def test_delete_data_success(self, data_manager, sample_personal_data):
        """Test successful data deletion."""
        # Store data first
        store_result = await data_manager.store_data(sample_personal_data)
        entry_id = store_result['entry_id']
        
        # Delete the data
        delete_result = await data_manager.delete_data(entry_id)
        
        assert delete_result['success'] is True
        assert delete_result['entry_id'] == entry_id
        assert 'đã được xóa thành công' in delete_result['message']
        
        # Verify deletion
        deleted_entry = await data_manager.knowledge_base.get_entry(entry_id)
        assert deleted_entry is None
    
    @pytest.mark.asyncio
    async def test_delete_data_nonexistent_entry(self, data_manager):
        """Test deleting non-existent entry raises error."""
        with pytest.raises(DataManagerError, match="Entry with ID 'nonexistent' not found"):
            await data_manager.delete_data("nonexistent")
    
    @pytest.mark.asyncio
    async def test_delete_data_empty_identifier(self, data_manager):
        """Test deleting with empty identifier raises error."""
        with pytest.raises(DataManagerError, match="Entry identifier cannot be empty"):
            await data_manager.delete_data("")
    
    @pytest.mark.asyncio
    async def test_get_data_by_id_success(self, data_manager, sample_personal_data):
        """Test retrieving data by ID."""
        # Store data first
        store_result = await data_manager.store_data(sample_personal_data)
        entry_id = store_result['entry_id']
        
        # Retrieve the data
        retrieved_data = await data_manager.get_data_by_id(entry_id)
        
        assert retrieved_data is not None
        assert retrieved_data['entry_id'] == entry_id
        assert retrieved_data['content'] == sample_personal_data
        assert retrieved_data['data_type'] == DataType.PERSONAL_INFO.value
    
    @pytest.mark.asyncio
    async def test_get_data_by_id_nonexistent(self, data_manager):
        """Test retrieving non-existent data by ID."""
        result = await data_manager.get_data_by_id("nonexistent")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_data_by_type(self, data_manager, sample_personal_data, sample_contact_data):
        """Test retrieving data by type."""
        # Store different types of data
        await data_manager.store_data(sample_personal_data)
        await data_manager.store_data(sample_contact_data)
        
        # Get personal info entries
        personal_entries = await data_manager.get_data_by_type(DataType.PERSONAL_INFO.value)
        
        assert len(personal_entries) > 0
        for entry in personal_entries:
            assert entry['data_type'] == DataType.PERSONAL_INFO.value
    
    @pytest.mark.asyncio
    async def test_get_data_by_type_invalid(self, data_manager):
        """Test retrieving data with invalid type."""
        with pytest.raises(DataManagerError, match="Invalid data type"):
            await data_manager.get_data_by_type("invalid_type")
    
    @pytest.mark.asyncio
    async def test_get_data_by_tags(self, data_manager):
        """Test retrieving data by tags."""
        # Store data with tags
        await data_manager.store_data("Data 1", tags=["tag1", "tag2"])
        await data_manager.store_data("Data 2", tags=["tag2", "tag3"])
        await data_manager.store_data("Data 3", tags=["tag3"])
        
        # Get entries with tag2
        entries_with_tag2 = await data_manager.get_data_by_tags(["tag2"])
        
        assert len(entries_with_tag2) == 2
        for entry in entries_with_tag2:
            assert "tag2" in entry['tags']
        
        # Get entries with both tag1 and tag2 (match_all=True)
        entries_with_both = await data_manager.get_data_by_tags(["tag1", "tag2"], match_all=True)
        
        assert len(entries_with_both) == 1
        assert "tag1" in entries_with_both[0]['tags']
        assert "tag2" in entries_with_both[0]['tags']
    
    def test_get_statistics(self, data_manager):
        """Test getting system statistics."""
        stats = data_manager.get_statistics()
        
        assert 'total_entries' in stats
        assert 'encrypted_entries' in stats
        assert 'data_types' in stats
        assert 'storage_path' in stats
        assert stats['system_status'] == 'operational'
    
    @pytest.mark.asyncio
    async def test_backup_data(self, data_manager, sample_personal_data, temp_dir):
        """Test data backup functionality."""
        # Store some data first
        await data_manager.store_data(sample_personal_data)
        
        # Create backup
        backup_path = Path(temp_dir) / "backup"
        backup_result = await data_manager.backup_data(str(backup_path))
        
        assert backup_result['success'] is True
        assert 'backup_created_at' in backup_result
        assert Path(backup_result['backup_path']).exists()
        
        # Check backup contents
        backup_metadata_file = Path(backup_result['backup_path']) / "backup_metadata.json"
        assert backup_metadata_file.exists()
    
    @pytest.mark.asyncio
    async def test_data_workflow_integration(self, data_manager):
        """Test complete data management workflow."""
        # 1. Store data
        original_data = "Tên: Nguyễn Văn Test, tuổi: 25, nghề: developer"
        store_result = await data_manager.store_data(original_data, tags=["test", "developer"])
        entry_id = store_result['entry_id']
        
        assert store_result['success'] is True
        assert store_result['data_type'] == DataType.PERSONAL_INFO.value
        
        # 2. Search for the data
        search_result = await data_manager.search_data("Nguyễn Văn Test")
        assert search_result['success'] is True
        assert search_result['total_results'] > 0
        
        # 3. Update the data
        updated_data = "Tên: Nguyễn Văn Test, tuổi: 26, nghề: senior developer"
        update_result = await data_manager.update_data(entry_id, updated_data, new_tags=["test", "senior"])
        assert update_result['success'] is True
        
        # 4. Verify update by searching again
        search_result2 = await data_manager.search_data("senior developer")
        assert search_result2['success'] is True
        assert search_result2['total_results'] > 0
        
        # 5. Get by ID
        retrieved_data = await data_manager.get_data_by_id(entry_id)
        assert retrieved_data is not None
        assert retrieved_data['content'] == updated_data
        assert "senior" in retrieved_data['tags']
        
        # 6. Get by type
        personal_entries = await data_manager.get_data_by_type(DataType.PERSONAL_INFO.value)
        assert len(personal_entries) > 0
        
        # 7. Get by tags
        tagged_entries = await data_manager.get_data_by_tags(["senior"])
        assert len(tagged_entries) > 0
        
        # 8. Delete the data
        delete_result = await data_manager.delete_data(entry_id)
        assert delete_result['success'] is True
        
        # 9. Verify deletion
        deleted_entry = await data_manager.get_data_by_id(entry_id)
        assert deleted_entry is None
    
    @pytest.mark.asyncio
    async def test_error_handling_with_corrupted_data(self, data_manager):
        """Test error handling with various edge cases."""
        # Test with very long content
        long_content = "x" * 2000000  # 2MB content
        with pytest.raises(DataManagerError):
            await data_manager.store_data(long_content)
        
        # Test with None values
        with pytest.raises(DataManagerError):
            await data_manager.store_data(None)
    
    @pytest.mark.asyncio
    async def test_concurrent_operations(self, data_manager):
        """Test concurrent data operations."""
        # Create multiple concurrent store operations
        tasks = []
        for i in range(5):
            task = data_manager.store_data(f"Concurrent data {i}", tags=[f"tag{i}"])
            tasks.append(task)
        
        # Wait for all operations to complete
        results = await asyncio.gather(*tasks)
        
        # Verify all operations succeeded
        for result in results:
            assert result['success'] is True
        
        # Verify all data was stored
        search_result = await data_manager.search_data("Concurrent data")
        assert search_result['total_results'] == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])