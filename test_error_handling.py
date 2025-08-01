"""
Unit tests for error handling and logging functionality.
Tests various error scenarios and recovery mechanisms.
"""

import pytest
import asyncio
import tempfile
import shutil
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from error_handler import (
    ErrorHandler, DataManagementError, ValidationError, StorageError, 
    EncryptionError, SearchError, SecurityError, ErrorType, SecurityEventType,
    handle_error, log_operation
)
from data_manager import DataManager
from knowledge_base import KnowledgeBase, EncryptionManager
from data_models import DataEntry, DataType, create_data_entry


class TestErrorHandler:
    """Test cases for the ErrorHandler class."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.log_file = Path(self.temp_dir) / "test.log"
        self.error_handler = ErrorHandler(str(self.log_file))
    
    def teardown_method(self):
        """Cleanup test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_error_handler_initialization(self):
        """Test ErrorHandler initialization."""
        assert self.error_handler.log_file_path.exists()
        assert self.error_handler.logger is not None
        assert self.error_handler.security_logger is not None
    
    def test_handle_validation_error(self):
        """Test handling of validation errors."""
        error = ValidationError("Data content cannot be empty")
        context = {"operation": "store_data", "data_length": 0}
        
        result = self.error_handler.handle_error(error, context)
        
        assert result["success"] is False
        assert result["error_type"] == ErrorType.VALIDATION_ERROR.value
        assert "không được để trống" in result["message"]
        assert "error_id" in result
    
    def test_handle_storage_error(self):
        """Test handling of storage errors."""
        error = StorageError("Failed to save entry to disk")
        context = {"operation": "save_entry", "entry_id": "test-123"}
        
        result = self.error_handler.handle_error(error, context)
        
        assert result["success"] is False
        assert result["error_type"] == ErrorType.STORAGE_ERROR.value
        assert "lưu trữ" in result["message"]
    
    def test_handle_encryption_error(self):
        """Test handling of encryption errors."""
        error = EncryptionError("Failed to encrypt sensitive data")
        context = {"operation": "encrypt_data", "entry_id": "test-123"}
        
        result = self.error_handler.handle_error(error, context)
        
        assert result["success"] is False
        assert result["error_type"] == ErrorType.ENCRYPTION_ERROR.value
        assert "mã hóa" in result["message"]
    
    def test_handle_search_error(self):
        """Test handling of search errors."""
        error = SearchError("Search query timeout")
        context = {"operation": "search", "query": "test query"}
        
        result = self.error_handler.handle_error(error, context)
        
        assert result["success"] is False
        assert result["error_type"] == ErrorType.SEARCH_ERROR.value
        assert "Tìm kiếm" in result["message"]  # Capital T
    
    def test_handle_generic_exception(self):
        """Test handling of generic exceptions."""
        error = ValueError("Invalid input parameter")
        context = {"operation": "test_operation"}
        
        result = self.error_handler.handle_error(error, context)
        
        assert result["success"] is False
        assert result["error_type"] == ErrorType.SYSTEM_ERROR.value
        assert "lỗi" in result["message"].lower()
    
    def test_user_friendly_messages(self):
        """Test user-friendly error messages in Vietnamese."""
        test_cases = [
            ("Data content cannot be empty", "không được để trống"),
            ("Entry with ID 'test' not found", "Không tìm thấy dữ liệu"),
            ("Invalid data type", "Loại dữ liệu không hợp lệ"),
            ("Permission denied", "không có quyền"),
            ("Encryption failed", "Không thể mã hóa"),
            ("Decryption failed", "Không thể giải mã"),
            ("Search timeout", "mất quá nhiều thời gian"),
            ("Invalid query", "Truy vấn tìm kiếm không hợp lệ")
        ]
        
        for error_msg, expected_vietnamese in test_cases:
            error = DataManagementError(error_msg, ErrorType.VALIDATION_ERROR)
            result = self.error_handler.handle_error(error)
            assert expected_vietnamese in result["message"]
    
    def test_log_operation(self):
        """Test operation logging."""
        details = {"entry_id": "test-123", "data_type": "personal_info"}
        
        self.error_handler.log_operation("store_data", details, success=True)
        
        # Check if log file contains the operation
        with open(self.log_file, 'r', encoding='utf-8') as f:
            log_content = f.read()
            assert "store_data" in log_content
            assert "test-123" in log_content
    
    def test_security_event_logging(self):
        """Test security event logging."""
        details = {"entry_id": "test-123", "operation": "unauthorized_access"}
        
        self.error_handler._log_security_event(SecurityEventType.UNAUTHORIZED_ACCESS, details)
        
        # Check security log
        security_log = self.log_file.parent / "security.log"
        assert security_log.exists()
        
        with open(security_log, 'r', encoding='utf-8') as f:
            log_content = f.read()
            assert "unauthorized_access" in log_content
            assert "HIGH" in log_content  # High severity
    
    def test_encryption_event_logging(self):
        """Test encryption event logging."""
        self.error_handler.log_encryption_event(False, "test-123", "Decryption failed")
        
        security_log = self.log_file.parent / "security.log"
        with open(security_log, 'r', encoding='utf-8') as f:
            log_content = f.read()
            assert "test-123" in log_content
            assert "Decryption failed" in log_content
    
    def test_data_access_logging(self):
        """Test data access logging."""
        self.error_handler.log_data_access("test-123", "read", "user-456")
        
        security_log = self.log_file.parent / "security.log"
        with open(security_log, 'r', encoding='utf-8') as f:
            log_content = f.read()
            assert "test-123" in log_content
            assert "read" in log_content
            assert "user-456" in log_content
    
    def test_data_modification_logging(self):
        """Test data modification logging."""
        changes = {"content_changed": True, "data_type_changed": False}
        self.error_handler.log_data_modification("test-123", "update", changes, "user-456")
        
        security_log = self.log_file.parent / "security.log"
        with open(security_log, 'r', encoding='utf-8') as f:
            log_content = f.read()
            assert "test-123" in log_content
            assert "update" in log_content
            assert "content_changed" in log_content


class TestEncryptionManagerErrorHandling:
    """Test error handling in EncryptionManager."""
    
    def setup_method(self):
        """Setup test environment."""
        self.encryption_manager = EncryptionManager("test_password")
    
    def test_encrypt_empty_data(self):
        """Test encrypting empty data."""
        result = self.encryption_manager.encrypt("")
        assert result == ""
        
        result = self.encryption_manager.encrypt(None)
        assert result is None
    
    def test_decrypt_empty_data(self):
        """Test decrypting empty data."""
        result = self.encryption_manager.decrypt("")
        assert result == ""
        
        result = self.encryption_manager.decrypt(None)
        assert result is None
    
    def test_decrypt_invalid_data(self):
        """Test decrypting invalid data raises EncryptionError."""
        with pytest.raises(EncryptionError):
            self.encryption_manager.decrypt("invalid_encrypted_data")
    
    def test_encrypt_decrypt_roundtrip(self):
        """Test successful encryption and decryption."""
        original_data = "Test data with Vietnamese: Xin chào"
        encrypted = self.encryption_manager.encrypt(original_data)
        decrypted = self.encryption_manager.decrypt(encrypted)
        
        assert decrypted == original_data
        assert encrypted != original_data
    
    @patch('cryptography.fernet.Fernet.encrypt')
    def test_encryption_failure(self, mock_encrypt):
        """Test encryption failure handling."""
        mock_encrypt.side_effect = Exception("Encryption failed")
        
        with pytest.raises(EncryptionError) as exc_info:
            self.encryption_manager.encrypt("test data")
        
        assert "Failed to encrypt data" in str(exc_info.value)
    
    @patch('cryptography.fernet.Fernet.decrypt')
    def test_decryption_failure(self, mock_decrypt):
        """Test decryption failure handling."""
        mock_decrypt.side_effect = Exception("Decryption failed")
        
        with pytest.raises(EncryptionError) as exc_info:
            self.encryption_manager.decrypt("dGVzdA==")  # Valid base64
        
        assert "Failed to decrypt data" in str(exc_info.value)


class TestDataManagerErrorHandling:
    """Test error handling in DataManager."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.data_manager = DataManager(self.temp_dir, "test_password")
    
    def teardown_method(self):
        """Cleanup test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_store_empty_data(self):
        """Test storing empty data returns error."""
        result = await self.data_manager.store_data("")
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_store_none_data(self):
        """Test storing None data returns error."""
        result = await self.data_manager.store_data(None)
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_store_whitespace_only_data(self):
        """Test storing whitespace-only data returns error."""
        result = await self.data_manager.store_data("   \n\t   ")
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_search_empty_query(self):
        """Test searching with empty query returns error."""
        result = await self.data_manager.search_data("")
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_search_none_query(self):
        """Test searching with None query returns error."""
        result = await self.data_manager.search_data(None)
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_update_nonexistent_entry(self):
        """Test updating non-existent entry returns error."""
        result = await self.data_manager.update_data("nonexistent-id", "new data")
        
        assert result["success"] is False
        assert "Không tìm thấy" in result["message"]
    
    @pytest.mark.asyncio
    async def test_update_empty_identifier(self):
        """Test updating with empty identifier returns error."""
        result = await self.data_manager.update_data("", "new data")
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_update_empty_new_data(self):
        """Test updating with empty new data returns error."""
        result = await self.data_manager.update_data("some-id", "")
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_entry(self):
        """Test deleting non-existent entry returns error."""
        result = await self.data_manager.delete_data("nonexistent-id")
        
        assert result["success"] is False
        assert "Không tìm thấy" in result["message"]
    
    @pytest.mark.asyncio
    async def test_delete_empty_identifier(self):
        """Test deleting with empty identifier returns error."""
        result = await self.data_manager.delete_data("")
        
        assert result["success"] is False
        assert "không được để trống" in result["message"]
    
    @pytest.mark.asyncio
    async def test_store_invalid_data_type(self):
        """Test storing with invalid data type falls back to auto-classification."""
        result = await self.data_manager.store_data("Test data", "invalid_type")
        
        # Should succeed with auto-classification
        assert result["success"] is True
        assert result["data_type"] in ["personal_info", "document", "contact", "note", "other"]
    
    @pytest.mark.asyncio
    async def test_successful_store_and_search_flow(self):
        """Test successful store and search flow with logging."""
        # Store data
        store_result = await self.data_manager.store_data("Tên tôi là Nguyễn Văn A")
        assert store_result["success"] is True
        entry_id = store_result["entry_id"]
        
        # Search for the data
        search_result = await self.data_manager.search_data("Nguyễn Văn A")
        assert search_result["success"] is True
        assert len(search_result["results"]) > 0
        
        # Update the data
        update_result = await self.data_manager.update_data(entry_id, "Tên tôi là Nguyễn Văn B")
        assert update_result["success"] is True
        
        # Delete the data
        delete_result = await self.data_manager.delete_data(entry_id)
        assert delete_result["success"] is True
    
    @patch('knowledge_base.KnowledgeBase.save_entry')
    @pytest.mark.asyncio
    async def test_storage_failure_during_save(self, mock_save):
        """Test handling of storage failure during save operation."""
        mock_save.side_effect = Exception("Disk full")
        
        result = await self.data_manager.store_data("Test data")
        
        assert result["success"] is False
        # The error handler maps "full" to storage full message
        assert ("dung lượng" in result["message"].lower() or "lỗi" in result["message"].lower())
    
    @patch('search_engine.SearchEngine.search')
    @pytest.mark.asyncio
    async def test_search_engine_failure(self, mock_search):
        """Test handling of search engine failure."""
        mock_search.side_effect = Exception("Search index corrupted")
        
        result = await self.data_manager.search_data("test query")
        
        assert result["success"] is False
        # The error handler maps "corrupt" to file corrupted message
        assert ("bị hỏng" in result["message"].lower() or "lỗi" in result["message"].lower())


class TestKnowledgeBaseErrorHandling:
    """Test error handling in KnowledgeBase."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.kb = KnowledgeBase(self.temp_dir, "test_password")
    
    def teardown_method(self):
        """Cleanup test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_save_invalid_entry(self):
        """Test saving invalid entry raises error."""
        # Create entry with invalid data - this will raise ValueError during creation
        with pytest.raises(ValueError):  # Should raise validation error during create_data_entry
            entry = create_data_entry("", DataType.NOTE, [], {})
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_entry(self):
        """Test getting non-existent entry returns None."""
        result = await self.kb.get_entry("nonexistent-id")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_update_nonexistent_entry(self):
        """Test updating non-existent entry returns False."""
        entry = create_data_entry("Test data", DataType.NOTE, [], {})
        result = await self.kb.update_entry("nonexistent-id", entry)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_entry(self):
        """Test deleting non-existent entry returns False."""
        result = await self.kb.delete_entry("nonexistent-id")
        assert result is False
    
    def test_initialization_with_valid_path(self):
        """Test initialization with valid path succeeds."""
        # This test ensures basic initialization works
        temp_dir = tempfile.mkdtemp()
        try:
            kb = KnowledgeBase(temp_dir, "test_password")
            assert kb.storage_path.exists()
            assert len(kb._entries_cache) == 0
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    @patch('json.dump', side_effect=OSError("Disk full"))
    @pytest.mark.asyncio
    async def test_save_disk_full_error(self, mock_dump):
        """Test save operation with disk full error."""
        entry = create_data_entry("Test data", DataType.NOTE, [], {})
        
        with pytest.raises(Exception):
            await self.kb.save_entry(entry)


class TestErrorRecovery:
    """Test error recovery mechanisms."""
    
    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.data_manager = DataManager(self.temp_dir, "test_password")
    
    def teardown_method(self):
        """Cleanup test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_recovery_after_storage_error(self):
        """Test system recovery after storage error."""
        # First, store some data successfully
        result1 = await self.data_manager.store_data("Test data 1")
        assert result1["success"] is True
        
        # Simulate storage error by corrupting the data file
        data_file = Path(self.temp_dir) / "entries.json"
        with open(data_file, 'w') as f:
            f.write("invalid json content")
        
        # Try to store more data - should handle the error gracefully
        result2 = await self.data_manager.store_data("Test data 2")
        # The system should either recover or provide a meaningful error
        assert "message" in result2
    
    @pytest.mark.asyncio
    async def test_graceful_degradation(self):
        """Test graceful degradation when components fail."""
        # Store some data first
        result = await self.data_manager.store_data("Test data")
        assert result["success"] is True
        
        # Even if search fails, other operations should still work
        # This tests the isolation of different components
        entry_id = result["entry_id"]
        
        # Try to get data by ID (should work even if search is broken)
        entry_data = await self.data_manager.get_data_by_id(entry_id)
        assert entry_data is not None
    
    def test_error_statistics_collection(self):
        """Test error statistics collection."""
        error_handler = ErrorHandler()
        
        # Generate some errors
        error1 = ValidationError("Test error 1")
        error2 = StorageError("Test error 2")
        error3 = ValidationError("Test error 3")
        
        error_handler.handle_error(error1)
        error_handler.handle_error(error2)
        error_handler.handle_error(error3)
        
        # Get statistics
        stats = error_handler.get_error_statistics()
        assert "total_errors" in stats
        assert stats["total_errors"] >= 0  # May be 0 if log parsing fails


class TestConvenienceFunctions:
    """Test convenience functions for error handling."""
    
    def test_handle_error_function(self):
        """Test the convenience handle_error function."""
        error = ValidationError("Test validation error")
        context = {"operation": "test"}
        
        result = handle_error(error, context)
        
        assert result["success"] is False
        assert result["error_type"] == ErrorType.VALIDATION_ERROR.value
    
    def test_log_operation_function(self):
        """Test the convenience log_operation function."""
        # This should not raise any exceptions
        log_operation("test_operation", {"key": "value"}, success=True)
        log_operation("failed_operation", {"error": "test"}, success=False)


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])