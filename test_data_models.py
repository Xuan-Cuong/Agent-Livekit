"""
Unit tests for data models in the User Data Management system.
Tests validation, serialization, and core functionality.
"""

import unittest
from datetime import datetime
from data_models import DataEntry, DataType, SearchResult, validate_data_content, create_data_entry


class TestDataType(unittest.TestCase):
    """Test cases for DataType enum."""
    
    def test_data_type_values(self):
        """Test that all expected data types are available."""
        self.assertEqual(DataType.PERSONAL_INFO.value, "personal_info")
        self.assertEqual(DataType.DOCUMENT.value, "document")
        self.assertEqual(DataType.CONTACT.value, "contact")
        self.assertEqual(DataType.NOTE.value, "note")
        self.assertEqual(DataType.OTHER.value, "other")


class TestDataEntry(unittest.TestCase):
    """Test cases for DataEntry class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.valid_content = "Tôi tên là Nguyễn Văn A, sinh năm 1990"
        self.valid_metadata = {"source": "user_input", "language": "vi"}
        self.valid_tags = ["personal", "info"]
    
    def test_create_valid_entry(self):
        """Test creating a valid data entry."""
        entry = DataEntry(
            content=self.valid_content,
            data_type=DataType.PERSONAL_INFO,
            metadata=self.valid_metadata,
            tags=self.valid_tags
        )
        
        self.assertEqual(entry.content, self.valid_content)
        self.assertEqual(entry.data_type, DataType.PERSONAL_INFO)
        self.assertEqual(entry.metadata, self.valid_metadata)
        self.assertEqual(entry.tags, self.valid_tags)
        self.assertIsInstance(entry.created_at, datetime)
        self.assertIsInstance(entry.updated_at, datetime)
        self.assertFalse(entry.is_encrypted)
        self.assertIsNotNone(entry.id)
    
    def test_empty_content_validation(self):
        """Test that empty content raises ValueError."""
        with self.assertRaises(ValueError) as context:
            DataEntry(content="")
        self.assertIn("Content cannot be empty", str(context.exception))
        
        with self.assertRaises(ValueError) as context:
            DataEntry(content="   ")
        self.assertIn("Content cannot be empty", str(context.exception))
    
    def test_invalid_data_type_validation(self):
        """Test that invalid data type raises ValueError."""
        with self.assertRaises(ValueError) as context:
            DataEntry(content=self.valid_content, data_type="invalid")
        self.assertIn("data_type must be a valid DataType enum", str(context.exception))
    
    def test_invalid_metadata_validation(self):
        """Test that invalid metadata raises ValueError."""
        with self.assertRaises(ValueError) as context:
            DataEntry(content=self.valid_content, metadata="not_a_dict")
        self.assertIn("metadata must be a dictionary", str(context.exception))
    
    def test_invalid_tags_validation(self):
        """Test that invalid tags raise ValueError."""
        with self.assertRaises(ValueError) as context:
            DataEntry(content=self.valid_content, tags="not_a_list")
        self.assertIn("tags must be a list", str(context.exception))
        
        with self.assertRaises(ValueError) as context:
            DataEntry(content=self.valid_content, tags=[1, 2, 3])
        self.assertIn("All tags must be strings", str(context.exception))
    
    def test_to_dict_serialization(self):
        """Test converting entry to dictionary."""
        entry = DataEntry(
            content=self.valid_content,
            data_type=DataType.PERSONAL_INFO,
            metadata=self.valid_metadata,
            tags=self.valid_tags
        )
        
        entry_dict = entry.to_dict()
        
        self.assertEqual(entry_dict["content"], self.valid_content)
        self.assertEqual(entry_dict["data_type"], "personal_info")
        self.assertEqual(entry_dict["metadata"], self.valid_metadata)
        self.assertEqual(entry_dict["tags"], self.valid_tags)
        self.assertIn("id", entry_dict)
        self.assertIn("created_at", entry_dict)
        self.assertIn("updated_at", entry_dict)
        self.assertFalse(entry_dict["is_encrypted"])
    
    def test_from_dict_deserialization(self):
        """Test creating entry from dictionary."""
        entry_dict = {
            "id": "test-id",
            "content": self.valid_content,
            "data_type": "personal_info",
            "metadata": self.valid_metadata,
            "created_at": "2024-01-01T10:00:00",
            "updated_at": "2024-01-01T10:00:00",
            "is_encrypted": False,
            "tags": self.valid_tags
        }
        
        entry = DataEntry.from_dict(entry_dict)
        
        self.assertEqual(entry.id, "test-id")
        self.assertEqual(entry.content, self.valid_content)
        self.assertEqual(entry.data_type, DataType.PERSONAL_INFO)
        self.assertEqual(entry.metadata, self.valid_metadata)
        self.assertEqual(entry.tags, self.valid_tags)
        self.assertFalse(entry.is_encrypted)
    
    def test_update_content(self):
        """Test updating entry content."""
        entry = DataEntry(content=self.valid_content)
        original_updated_at = entry.updated_at
        
        new_content = "Thông tin mới được cập nhật"
        entry.update_content(new_content)
        
        self.assertEqual(entry.content, new_content)
        self.assertGreater(entry.updated_at, original_updated_at)
    
    def test_update_content_empty(self):
        """Test that updating with empty content raises ValueError."""
        entry = DataEntry(content=self.valid_content)
        
        with self.assertRaises(ValueError) as context:
            entry.update_content("")
        self.assertIn("New content cannot be empty", str(context.exception))
    
    def test_add_tag(self):
        """Test adding tags to entry."""
        entry = DataEntry(content=self.valid_content)
        original_updated_at = entry.updated_at
        
        entry.add_tag("new_tag")
        
        self.assertIn("new_tag", entry.tags)
        self.assertGreater(entry.updated_at, original_updated_at)
    
    def test_add_duplicate_tag(self):
        """Test that adding duplicate tag doesn't create duplicates."""
        entry = DataEntry(content=self.valid_content, tags=["existing"])
        
        entry.add_tag("existing")
        
        self.assertEqual(entry.tags.count("existing"), 1)
    
    def test_add_invalid_tag(self):
        """Test that adding non-string tag raises ValueError."""
        entry = DataEntry(content=self.valid_content)
        
        with self.assertRaises(ValueError) as context:
            entry.add_tag(123)
        self.assertIn("Tag must be a string", str(context.exception))
    
    def test_remove_tag(self):
        """Test removing tags from entry."""
        entry = DataEntry(content=self.valid_content, tags=["tag1", "tag2"])
        original_updated_at = entry.updated_at
        
        result = entry.remove_tag("tag1")
        
        self.assertTrue(result)
        self.assertNotIn("tag1", entry.tags)
        self.assertIn("tag2", entry.tags)
        self.assertGreater(entry.updated_at, original_updated_at)
    
    def test_remove_nonexistent_tag(self):
        """Test removing non-existent tag returns False."""
        entry = DataEntry(content=self.valid_content, tags=["tag1"])
        
        result = entry.remove_tag("nonexistent")
        
        self.assertFalse(result)
        self.assertEqual(entry.tags, ["tag1"])


class TestSearchResult(unittest.TestCase):
    """Test cases for SearchResult class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.valid_entry = DataEntry(content="Test content")
        self.valid_score = 0.85
        self.valid_fields = ["content", "tags"]
    
    def test_create_valid_search_result(self):
        """Test creating a valid search result."""
        result = SearchResult(
            entry=self.valid_entry,
            relevance_score=self.valid_score,
            matched_fields=self.valid_fields
        )
        
        self.assertEqual(result.entry, self.valid_entry)
        self.assertEqual(result.relevance_score, self.valid_score)
        self.assertEqual(result.matched_fields, self.valid_fields)
    
    def test_invalid_entry_validation(self):
        """Test that invalid entry raises ValueError."""
        with self.assertRaises(ValueError) as context:
            SearchResult(entry="not_an_entry")
        self.assertIn("entry must be a DataEntry instance", str(context.exception))
    
    def test_invalid_score_validation(self):
        """Test that invalid relevance score raises ValueError."""
        with self.assertRaises(ValueError) as context:
            SearchResult(entry=self.valid_entry, relevance_score="not_a_number")
        self.assertIn("relevance_score must be a number", str(context.exception))
        
        with self.assertRaises(ValueError) as context:
            SearchResult(entry=self.valid_entry, relevance_score=-0.1)
        self.assertIn("relevance_score must be between 0.0 and 1.0", str(context.exception))
        
        with self.assertRaises(ValueError) as context:
            SearchResult(entry=self.valid_entry, relevance_score=1.1)
        self.assertIn("relevance_score must be between 0.0 and 1.0", str(context.exception))
    
    def test_invalid_matched_fields_validation(self):
        """Test that invalid matched fields raise ValueError."""
        with self.assertRaises(ValueError) as context:
            SearchResult(entry=self.valid_entry, matched_fields="not_a_list")
        self.assertIn("matched_fields must be a list", str(context.exception))
        
        with self.assertRaises(ValueError) as context:
            SearchResult(entry=self.valid_entry, matched_fields=[1, 2, 3])
        self.assertIn("All matched_fields must be strings", str(context.exception))
    
    def test_to_dict_serialization(self):
        """Test converting search result to dictionary."""
        result = SearchResult(
            entry=self.valid_entry,
            relevance_score=self.valid_score,
            matched_fields=self.valid_fields
        )
        
        result_dict = result.to_dict()
        
        self.assertIn("entry", result_dict)
        self.assertEqual(result_dict["relevance_score"], self.valid_score)
        self.assertEqual(result_dict["matched_fields"], self.valid_fields)
    
    def test_from_dict_deserialization(self):
        """Test creating search result from dictionary."""
        result_dict = {
            "entry": self.valid_entry.to_dict(),
            "relevance_score": self.valid_score,
            "matched_fields": self.valid_fields
        }
        
        result = SearchResult.from_dict(result_dict)
        
        self.assertEqual(result.entry.content, self.valid_entry.content)
        self.assertEqual(result.relevance_score, self.valid_score)
        self.assertEqual(result.matched_fields, self.valid_fields)


class TestUtilityFunctions(unittest.TestCase):
    """Test cases for utility functions."""
    
    def test_validate_data_content_valid(self):
        """Test validating valid content."""
        valid_content = "Đây là nội dung hợp lệ"
        self.assertTrue(validate_data_content(valid_content))
    
    def test_validate_data_content_invalid_type(self):
        """Test validating non-string content."""
        with self.assertRaises(ValueError) as context:
            validate_data_content(123)
        self.assertIn("Content must be a string", str(context.exception))
    
    def test_validate_data_content_empty(self):
        """Test validating empty content."""
        with self.assertRaises(ValueError) as context:
            validate_data_content("")
        self.assertIn("Content cannot be empty", str(context.exception))
        
        with self.assertRaises(ValueError) as context:
            validate_data_content("   ")
        self.assertIn("Content cannot be empty", str(context.exception))
    
    def test_validate_data_content_too_long(self):
        """Test validating content that exceeds length limit."""
        long_content = "x" * 1000001  # Exceeds 1MB limit
        with self.assertRaises(ValueError) as context:
            validate_data_content(long_content)
        self.assertIn("Content exceeds maximum length limit", str(context.exception))
    
    def test_create_data_entry_factory(self):
        """Test factory function for creating data entries."""
        content = "Test content"
        tags = ["test", "factory"]
        metadata = {"source": "test"}
        
        entry = create_data_entry(
            content=content,
            data_type=DataType.NOTE,
            tags=tags,
            metadata=metadata
        )
        
        self.assertEqual(entry.content, content)
        self.assertEqual(entry.data_type, DataType.NOTE)
        self.assertEqual(entry.tags, tags)
        self.assertEqual(entry.metadata, metadata)
    
    def test_create_data_entry_defaults(self):
        """Test factory function with default values."""
        content = "Test content"
        
        entry = create_data_entry(content)
        
        self.assertEqual(entry.content, content)
        self.assertEqual(entry.data_type, DataType.OTHER)
        self.assertEqual(entry.tags, [])
        self.assertEqual(entry.metadata, {})


if __name__ == "__main__":
    unittest.main()