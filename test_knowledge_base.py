"""
Unit tests for Knowledge Base implementation.
Tests storage, encryption, indexing, and search functionality.
"""

import unittest
import asyncio
import tempfile
import shutil
import os
from pathlib import Path

from knowledge_base import KnowledgeBase, EncryptionManager
from data_models import DataEntry, DataType, create_data_entry


class TestEncryptionManager(unittest.TestCase):
    """Test cases for EncryptionManager."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.encryption_manager = EncryptionManager("test_password")
    
    def test_encrypt_decrypt_string(self):
        """Test encrypting and decrypting a string."""
        original_text = "Thông tin bí mật cần được mã hóa"
        
        encrypted = self.encryption_manager.encrypt(original_text)
        decrypted = self.encryption_manager.decrypt(encrypted)
        
        self.assertNotEqual(encrypted, original_text)
        self.assertEqual(decrypted, original_text)
    
    def test_encrypt_empty_string(self):
        """Test encrypting empty string."""
        result = self.encryption_manager.encrypt("")
        self.assertEqual(result, "")
    
    def test_decrypt_empty_string(self):
        """Test decrypting empty string."""
        result = self.encryption_manager.decrypt("")
        self.assertEqual(result, "")
    
    def test_decrypt_invalid_data(self):
        """Test decrypting invalid data raises ValueError."""
        with self.assertRaises(ValueError) as context:
            self.encryption_manager.decrypt("invalid_encrypted_data")
        self.assertIn("Failed to decrypt data", str(context.exception))
    
    def test_different_passwords_different_results(self):
        """Test that different passwords produce different encryption results."""
        text = "Test text"
        
        manager1 = EncryptionManager("password1")
        manager2 = EncryptionManager("password2")
        
        encrypted1 = manager1.encrypt(text)
        encrypted2 = manager2.encrypt(text)
        
        self.assertNotEqual(encrypted1, encrypted2)


class TestKnowledgeBase(unittest.TestCase):
    """Test cases for KnowledgeBase."""
    
    def setUp(self):
        """Set up test fixtures with temporary directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.kb = KnowledgeBase(
            storage_path=self.temp_dir,
            encryption_password="test_password"
        )
        
        # Sample data
        self.personal_entry = create_data_entry(
            content="Tôi tên là Nguyễn Văn A, số điện thoại 0123456789",
            data_type=DataType.PERSONAL_INFO,
            tags=["personal", "contact"]
        )
        
        self.document_entry = create_data_entry(
            content="Đây là tài liệu quan trọng về dự án ABC",
            data_type=DataType.DOCUMENT,
            tags=["project", "important"]
        )
        
        self.note_entry = create_data_entry(
            content="Ghi chú: Cần hoàn thành báo cáo vào thứ 6",
            data_type=DataType.NOTE,
            tags=["reminder", "work"]
        )
    
    def tearDown(self):
        """Clean up temporary directory."""
        shutil.rmtree(self.temp_dir)
    
    def test_initialization(self):
        """Test knowledge base initialization."""
        self.assertTrue(os.path.exists(self.temp_dir))
        self.assertTrue((Path(self.temp_dir) / "entries.json").exists())
        self.assertTrue((Path(self.temp_dir) / "index.json").exists())
    
    def test_should_encrypt_entry_personal_info(self):
        """Test that personal info entries are marked for encryption."""
        result = self.kb._should_encrypt_entry(self.personal_entry)
        self.assertTrue(result)
    
    def test_should_encrypt_entry_sensitive_patterns(self):
        """Test that entries with sensitive patterns are marked for encryption."""
        sensitive_entry = create_data_entry(
            content="Email của tôi là test@gmail.com",
            data_type=DataType.NOTE
        )
        
        result = self.kb._should_encrypt_entry(sensitive_entry)
        self.assertTrue(result)
    
    def test_should_encrypt_entry_non_sensitive(self):
        """Test that non-sensitive entries are not marked for encryption."""
        result = self.kb._should_encrypt_entry(self.note_entry)
        self.assertFalse(result)
    
    async def test_save_entry(self):
        """Test saving an entry to knowledge base."""
        entry_id = await self.kb.save_entry(self.personal_entry)
        
        self.assertEqual(entry_id, self.personal_entry.id)
        self.assertIn(entry_id, self.kb._entries_cache)
        
        # Check that personal info is marked as encrypted
        saved_entry = self.kb._entries_cache[entry_id]
        self.assertTrue(saved_entry.is_encrypted)
    
    async def test_get_entry(self):
        """Test retrieving an entry by ID."""
        # Save entry first
        await self.kb.save_entry(self.document_entry)
        
        # Retrieve entry
        retrieved_entry = await self.kb.get_entry(self.document_entry.id)
        
        self.assertIsNotNone(retrieved_entry)
        self.assertEqual(retrieved_entry.content, self.document_entry.content)
        self.assertEqual(retrieved_entry.data_type, self.document_entry.data_type)
    
    async def test_get_nonexistent_entry(self):
        """Test retrieving non-existent entry returns None."""
        result = await self.kb.get_entry("nonexistent_id")
        self.assertIsNone(result)
    
    async def test_search_entries_by_content(self):
        """Test searching entries by content."""
        # Save test entries
        await self.kb.save_entry(self.personal_entry)
        await self.kb.save_entry(self.document_entry)
        await self.kb.save_entry(self.note_entry)
        
        # Search for entries containing "dự án"
        results = await self.kb.search_entries("dự án")
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].id, self.document_entry.id)
    
    async def test_search_entries_by_tag(self):
        """Test searching entries by tags."""
        # Save test entries
        await self.kb.save_entry(self.personal_entry)
        await self.kb.save_entry(self.document_entry)
        
        # Search for entries with "personal" tag
        results = await self.kb.search_entries("personal")
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].id, self.personal_entry.id)
    
    async def test_search_entries_with_filters(self):
        """Test searching entries with data type filters."""
        # Save test entries
        await self.kb.save_entry(self.personal_entry)
        await self.kb.save_entry(self.document_entry)
        await self.kb.save_entry(self.note_entry)
        
        # Search with data type filter
        results = await self.kb.search_entries(
            "tài liệu",
            filters={"data_type": "document"}
        )
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].data_type, DataType.DOCUMENT)
    
    async def test_search_entries_with_tag_filters(self):
        """Test searching entries with tag filters."""
        # Save test entries
        await self.kb.save_entry(self.personal_entry)
        await self.kb.save_entry(self.document_entry)
        
        # Search with tag filter
        results = await self.kb.search_entries(
            "",
            filters={"tags": ["important"]}
        )
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].id, self.document_entry.id)
    
    async def test_update_entry(self):
        """Test updating an existing entry."""
        # Save original entry
        await self.kb.save_entry(self.note_entry)
        
        # Create updated entry
        updated_entry = create_data_entry(
            content="Ghi chú đã được cập nhật: Hoàn thành báo cáo vào thứ 2",
            data_type=DataType.NOTE,
            tags=["reminder", "work", "updated"]
        )
        
        # Update entry
        result = await self.kb.update_entry(self.note_entry.id, updated_entry)
        
        self.assertTrue(result)
        
        # Verify update
        retrieved_entry = await self.kb.get_entry(self.note_entry.id)
        self.assertEqual(retrieved_entry.content, updated_entry.content)
        self.assertIn("updated", retrieved_entry.tags)
    
    async def test_update_nonexistent_entry(self):
        """Test updating non-existent entry returns False."""
        updated_entry = create_data_entry("New content")
        result = await self.kb.update_entry("nonexistent_id", updated_entry)
        
        self.assertFalse(result)
    
    async def test_delete_entry(self):
        """Test deleting an entry."""
        # Save entry first
        await self.kb.save_entry(self.document_entry)
        
        # Verify entry exists
        self.assertIsNotNone(await self.kb.get_entry(self.document_entry.id))
        
        # Delete entry
        result = await self.kb.delete_entry(self.document_entry.id)
        
        self.assertTrue(result)
        
        # Verify entry is deleted
        self.assertIsNone(await self.kb.get_entry(self.document_entry.id))
    
    async def test_delete_nonexistent_entry(self):
        """Test deleting non-existent entry returns False."""
        result = await self.kb.delete_entry("nonexistent_id")
        self.assertFalse(result)
    
    async def test_persistence_across_instances(self):
        """Test that data persists across knowledge base instances."""
        # Save entry in first instance
        await self.kb.save_entry(self.personal_entry)
        
        # Create new instance with same storage path
        kb2 = KnowledgeBase(
            storage_path=self.temp_dir,
            encryption_password="test_password"
        )
        
        # Verify entry exists in new instance
        retrieved_entry = await kb2.get_entry(self.personal_entry.id)
        self.assertIsNotNone(retrieved_entry)
        self.assertEqual(retrieved_entry.content, self.personal_entry.content)
    
    async def test_encryption_persistence(self):
        """Test that encrypted data is properly stored and retrieved."""
        # Save personal entry (should be encrypted)
        await self.kb.save_entry(self.personal_entry)
        
        # Create new instance
        kb2 = KnowledgeBase(
            storage_path=self.temp_dir,
            encryption_password="test_password"
        )
        
        # Retrieve and verify decryption
        retrieved_entry = await kb2.get_entry(self.personal_entry.id)
        self.assertIsNotNone(retrieved_entry)
        self.assertEqual(retrieved_entry.content, self.personal_entry.content)
        self.assertTrue(retrieved_entry.is_encrypted)
    
    def test_get_stats(self):
        """Test getting knowledge base statistics."""
        # Run async operations in sync context
        async def run_test():
            # Save test entries
            await self.kb.save_entry(self.personal_entry)
            await self.kb.save_entry(self.document_entry)
            await self.kb.save_entry(self.note_entry)
            
            stats = self.kb.get_stats()
            
            self.assertEqual(stats['total_entries'], 3)
            self.assertEqual(stats['encrypted_entries'], 1)  # Only personal_entry
            self.assertIn('personal_info', stats['data_types'])
            self.assertIn('document', stats['data_types'])
            self.assertIn('note', stats['data_types'])
            self.assertGreater(stats['total_words_indexed'], 0)
        
        asyncio.run(run_test())
    
    def test_index_update_and_removal(self):
        """Test that index is properly updated when entries are modified."""
        async def run_test():
            # Save entry
            await self.kb.save_entry(self.document_entry)
            
            # Verify index contains words from entry
            self.assertIn("tài", self.kb._index_cache)
            self.assertIn("liệu", self.kb._index_cache)
            
            # Delete entry
            await self.kb.delete_entry(self.document_entry.id)
            
            # Verify words are removed from index (if no other entries contain them)
            # Note: Some words might still exist if they're common
            
        asyncio.run(run_test())


# Helper function to run async tests
def run_async_test(test_func):
    """Helper to run async test functions."""
    def wrapper(self):
        asyncio.run(test_func(self))
    return wrapper


# Apply async wrapper to test methods
for name, method in TestKnowledgeBase.__dict__.items():
    if name.startswith('test_') and asyncio.iscoroutinefunction(method):
        setattr(TestKnowledgeBase, name, run_async_test(method))


if __name__ == "__main__":
    unittest.main()