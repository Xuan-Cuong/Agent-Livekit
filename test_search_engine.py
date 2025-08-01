"""
Unit tests for the SearchEngine class.
Tests search functionality, relevance scoring, and filtering capabilities.
"""

import unittest
import asyncio
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path

from search_engine import SearchEngine
from knowledge_base import KnowledgeBase
from data_models import DataEntry, DataType, SearchResult


class TestSearchEngine(unittest.TestCase):
    """Test cases for SearchEngine functionality."""
    
    def setUp(self):
        """Set up test environment with temporary storage."""
        self.temp_dir = tempfile.mkdtemp()
        self.knowledge_base = KnowledgeBase(
            storage_path=self.temp_dir,
            encryption_password="test_password"
        )
        self.search_engine = SearchEngine(self.knowledge_base)
        
        # Create test data
        self.test_entries = [
            DataEntry(
                content="Tôi tên là Nguyễn Văn A, sinh năm 1990, sống tại Hà Nội",
                data_type=DataType.PERSONAL_INFO,
                tags=["cá nhân", "thông tin"],
                metadata={"source": "user_input"}
            ),
            DataEntry(
                content="Số điện thoại: 0123456789, email: test@gmail.com",
                data_type=DataType.CONTACT,
                tags=["liên hệ", "contact"],
                metadata={"verified": True}
            ),
            DataEntry(
                content="Báo cáo tài chính quý 1 năm 2024 với doanh thu 100 triệu",
                data_type=DataType.DOCUMENT,
                tags=["tài chính", "báo cáo"],
                metadata={"year": 2024, "quarter": 1}
            ),
            DataEntry(
                content="Ghi chú về cuộc họp ngày 15/3/2024 với khách hàng ABC",
                data_type=DataType.NOTE,
                tags=["cuộc họp", "khách hàng"],
                metadata={"date": "2024-03-15"}
            ),
            DataEntry(
                content="Python programming tutorial for beginners",
                data_type=DataType.DOCUMENT,
                tags=["programming", "tutorial"],
                metadata={"language": "en"}
            )
        ]
    
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    async def _setup_test_data(self):
        """Add test entries to knowledge base."""
        for entry in self.test_entries:
            await self.knowledge_base.save_entry(entry)
    
    def test_tokenize_vietnamese(self):
        """Test tokenization of Vietnamese text."""
        text = "Tôi tên là Nguyễn Văn A, sinh năm 1990"
        tokens = self.search_engine._tokenize(text)
        
        # Should include Vietnamese words but exclude stop words
        self.assertIn("nguyễn", tokens)
        self.assertIn("văn", tokens)
        self.assertIn("sinh", tokens)
        self.assertIn("năm", tokens)
        self.assertIn("1990", tokens)
        
        # Should exclude stop words
        self.assertNotIn("tôi", tokens)
        self.assertNotIn("tên", tokens)
        self.assertNotIn("là", tokens)
    
    def test_tokenize_english(self):
        """Test tokenization of English text."""
        text = "Python programming tutorial for beginners"
        tokens = self.search_engine._tokenize(text)
        
        # Should include meaningful words
        self.assertIn("python", tokens)
        self.assertIn("programming", tokens)
        self.assertIn("tutorial", tokens)
        self.assertIn("beginners", tokens)
        
        # Should exclude stop words
        self.assertNotIn("for", tokens)
    
    def test_tokenize_mixed_language(self):
        """Test tokenization of mixed Vietnamese-English text."""
        text = "Học Python programming rất thú vị"
        tokens = self.search_engine._tokenize(text)
        
        self.assertIn("học", tokens)
        self.assertIn("python", tokens)
        self.assertIn("programming", tokens)
        self.assertIn("thú", tokens)
        # Note: "vị" might be filtered as a short word, so we check for "thú" instead
        self.assertNotIn("rất", tokens)  # Stop word
    
    def test_calculate_field_matches(self):
        """Test field matching functionality."""
        entry = self.test_entries[0]  # Personal info entry
        query_tokens = ["nguyễn", "hà", "nội"]
        
        matched_fields = self.search_engine._calculate_field_matches(query_tokens, entry)
        
        self.assertIn("content", matched_fields)
        # Tags don't contain these tokens
        self.assertNotIn("tags", matched_fields)
    
    def test_apply_filters_data_type(self):
        """Test filtering by data type."""
        filters = {"data_type": DataType.PERSONAL_INFO}
        filtered = self.search_engine._apply_filters(self.test_entries, filters)
        
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].data_type, DataType.PERSONAL_INFO)
    
    def test_apply_filters_tags(self):
        """Test filtering by tags."""
        filters = {"tags": ["liên hệ"]}
        filtered = self.search_engine._apply_filters(self.test_entries, filters)
        
        self.assertEqual(len(filtered), 1)
        self.assertIn("liên hệ", filtered[0].tags)
    
    def test_apply_filters_multiple_tags(self):
        """Test filtering by multiple tags (all must match)."""
        filters = {"tags": ["liên hệ", "contact"]}
        filtered = self.search_engine._apply_filters(self.test_entries, filters)
        
        self.assertEqual(len(filtered), 1)
        self.assertIn("liên hệ", filtered[0].tags)
        self.assertIn("contact", filtered[0].tags)
    
    def test_apply_filters_date_range(self):
        """Test filtering by date range."""
        # Create entry with specific date
        old_entry = DataEntry(
            content="Old content",
            data_type=DataType.NOTE,
            created_at=datetime.now() - timedelta(days=30)
        )
        
        entries = self.test_entries + [old_entry]
        
        # Filter for recent entries
        filters = {"created_after": datetime.now() - timedelta(days=7)}
        filtered = self.search_engine._apply_filters(entries, filters)
        
        # Should exclude the old entry
        self.assertEqual(len(filtered), len(self.test_entries))
    
    def test_apply_filters_encryption_status(self):
        """Test filtering by encryption status."""
        # Mark one entry as encrypted
        self.test_entries[0].is_encrypted = True
        
        filters = {"is_encrypted": True}
        filtered = self.search_engine._apply_filters(self.test_entries, filters)
        
        self.assertEqual(len(filtered), 1)
        self.assertTrue(filtered[0].is_encrypted)
    
    def test_apply_filters_content_length(self):
        """Test filtering by content length."""
        filters = {"min_length": 50, "max_length": 100}
        filtered = self.search_engine._apply_filters(self.test_entries, filters)
        
        for entry in filtered:
            self.assertGreaterEqual(len(entry.content), 50)
            self.assertLessEqual(len(entry.content), 100)
    
    async def test_search_basic(self):
        """Test basic search functionality."""
        await self._setup_test_data()
        
        results = await self.search_engine.search("Nguyễn Văn")
        
        self.assertGreater(len(results), 0)
        self.assertIsInstance(results[0], SearchResult)
        self.assertGreater(results[0].relevance_score, 0)
    
    async def test_search_vietnamese_query(self):
        """Test search with Vietnamese query."""
        await self._setup_test_data()
        
        results = await self.search_engine.search("sinh năm 1990")
        
        self.assertGreater(len(results), 0)
        # Should find the personal info entry
        found_personal_info = any(
            result.entry.data_type == DataType.PERSONAL_INFO 
            for result in results
        )
        self.assertTrue(found_personal_info)
    
    async def test_search_english_query(self):
        """Test search with English query."""
        await self._setup_test_data()
        
        results = await self.search_engine.search("Python programming")
        
        self.assertGreater(len(results), 0)
        # Should find the programming tutorial entry
        found_tutorial = any(
            "programming" in result.entry.content.lower()
            for result in results
        )
        self.assertTrue(found_tutorial)
    
    async def test_search_with_filters(self):
        """Test search with filters applied."""
        await self._setup_test_data()
        
        filters = {"data_type": DataType.CONTACT}
        results = await self.search_engine.search("điện thoại", filters)
        
        self.assertGreater(len(results), 0)
        # All results should be contact type
        for result in results:
            self.assertEqual(result.entry.data_type, DataType.CONTACT)
    
    async def test_search_no_results(self):
        """Test search with no matching results."""
        await self._setup_test_data()
        
        results = await self.search_engine.search("nonexistent query xyz")
        
        self.assertEqual(len(results), 0)
    
    async def test_search_empty_query(self):
        """Test search with empty query."""
        await self._setup_test_data()
        
        results = await self.search_engine.search("")
        
        self.assertEqual(len(results), 0)
    
    def test_rank_results_relevance_order(self):
        """Test that results are ranked by relevance score."""
        # Create mock search results with different scores
        entry1 = self.test_entries[0]
        entry2 = self.test_entries[1]
        
        results = [
            SearchResult(entry=entry1, relevance_score=0.3, matched_fields=["content"]),
            SearchResult(entry=entry2, relevance_score=0.8, matched_fields=["content"])
        ]
        
        ranked = self.search_engine.rank_results(results, "test query")
        
        # Higher score should come first
        self.assertGreater(ranked[0].relevance_score, ranked[1].relevance_score)
    
    def test_rank_results_boost_factors(self):
        """Test that ranking applies boost factors correctly."""
        entry = self.test_entries[0]  # Personal info entry
        
        result = SearchResult(
            entry=entry,
            relevance_score=0.5,
            matched_fields=["content", "tags"]  # Multiple fields
        )
        
        ranked = self.search_engine.rank_results([result], "Nguyễn Văn A")
        
        # Score should be boosted due to:
        # 1. Personal info type boost
        # 2. Multiple field matches
        # 3. Exact phrase match
        self.assertGreater(ranked[0].relevance_score, 0.5)
    
    async def test_search_by_type(self):
        """Test searching entries by data type."""
        await self._setup_test_data()
        
        results = await self.search_engine.search_by_type(DataType.DOCUMENT)
        
        self.assertEqual(len(results), 2)  # Two document entries
        for entry in results:
            self.assertEqual(entry.data_type, DataType.DOCUMENT)
    
    async def test_search_by_type_with_limit(self):
        """Test searching entries by type with limit."""
        await self._setup_test_data()
        
        results = await self.search_engine.search_by_type(DataType.DOCUMENT, limit=1)
        
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].data_type, DataType.DOCUMENT)
    
    async def test_search_by_tags_match_all(self):
        """Test searching by tags with match_all=True."""
        await self._setup_test_data()
        
        results = await self.search_engine.search_by_tags(["liên hệ", "contact"], match_all=True)
        
        self.assertEqual(len(results), 1)
        entry = results[0]
        self.assertIn("liên hệ", entry.tags)
        self.assertIn("contact", entry.tags)
    
    async def test_search_by_tags_match_any(self):
        """Test searching by tags with match_all=False."""
        await self._setup_test_data()
        
        results = await self.search_engine.search_by_tags(["cá nhân", "programming"], match_all=False)
        
        self.assertGreaterEqual(len(results), 2)  # At least personal info and programming entries
        
        # Check that each result has at least one of the specified tags
        for entry in results:
            has_tag = any(tag in entry.tags for tag in ["cá nhân", "programming"])
            self.assertTrue(has_tag)
    
    async def test_search_by_tags_empty_list(self):
        """Test searching by tags with empty tag list."""
        await self._setup_test_data()
        
        results = await self.search_engine.search_by_tags([])
        
        self.assertEqual(len(results), 0)
    
    def test_get_search_suggestions(self):
        """Test search suggestions functionality."""
        # Add some entries to get suggestions from
        asyncio.run(self._setup_test_data())
        
        suggestions = self.search_engine.get_search_suggestions("ngu", limit=3)
        
        # Should suggest "nguyễn" from the personal info entry
        self.assertIn("nguyễn", suggestions)
        self.assertLessEqual(len(suggestions), 3)
    
    def test_get_search_suggestions_short_query(self):
        """Test search suggestions with short query."""
        suggestions = self.search_engine.get_search_suggestions("a", limit=5)
        
        # Should return empty list for very short queries
        self.assertEqual(len(suggestions), 0)
    
    def test_get_search_suggestions_empty_query(self):
        """Test search suggestions with empty query."""
        suggestions = self.search_engine.get_search_suggestions("", limit=5)
        
        self.assertEqual(len(suggestions), 0)
    
    async def test_search_performance(self):
        """Test search performance with larger dataset."""
        # Create more test data
        large_dataset = []
        for i in range(100):
            entry = DataEntry(
                content=f"Test entry number {i} with content about topic {i % 10}",
                data_type=DataType.NOTE,
                tags=[f"tag{i % 5}", f"category{i % 3}"]
            )
            large_dataset.append(entry)
            await self.knowledge_base.save_entry(entry)
        
        # Measure search time
        import time
        start_time = time.time()
        
        results = await self.search_engine.search("topic")
        
        end_time = time.time()
        search_time = end_time - start_time
        
        # Search should complete within reasonable time (< 1 second)
        self.assertLess(search_time, 1.0)
        self.assertGreater(len(results), 0)
    
    async def test_search_accuracy(self):
        """Test search accuracy with specific queries."""
        await self._setup_test_data()
        
        # Test exact phrase matching
        results = await self.search_engine.search("Nguyễn Văn A")
        self.assertGreater(len(results), 0)
        
        # The personal info entry should have highest relevance
        top_result = results[0]
        self.assertEqual(top_result.entry.data_type, DataType.PERSONAL_INFO)
        
        # Test partial matching
        results = await self.search_engine.search("điện thoại")
        self.assertGreater(len(results), 0)
        
        # Contact entry should be found
        found_contact = any(
            result.entry.data_type == DataType.CONTACT
            for result in results
        )
        self.assertTrue(found_contact)


class TestSearchEngineIntegration(unittest.TestCase):
    """Integration tests for SearchEngine with KnowledgeBase."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.knowledge_base = KnowledgeBase(
            storage_path=self.temp_dir,
            encryption_password="integration_test"
        )
        self.search_engine = SearchEngine(self.knowledge_base)
    
    def tearDown(self):
        """Clean up integration test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    async def test_search_with_encrypted_data(self):
        """Test search functionality with encrypted entries."""
        # Create entry with sensitive data (should be auto-encrypted)
        sensitive_entry = DataEntry(
            content="Số điện thoại: 0987654321, email: sensitive@example.com",
            data_type=DataType.PERSONAL_INFO
        )
        
        await self.knowledge_base.save_entry(sensitive_entry)
        
        # Search should work even with encrypted data
        results = await self.search_engine.search("điện thoại")
        
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0].entry.data_type, DataType.PERSONAL_INFO)
    
    async def test_search_persistence(self):
        """Test that search works after data persistence."""
        # Add entry
        entry = DataEntry(
            content="Persistent test data for search",
            data_type=DataType.NOTE,
            tags=["persistent", "test"]
        )
        
        await self.knowledge_base.save_entry(entry)
        
        # Create new search engine instance (simulates restart)
        new_search_engine = SearchEngine(
            KnowledgeBase(storage_path=self.temp_dir, encryption_password="integration_test")
        )
        
        # Search should still work
        results = await new_search_engine.search("persistent test")
        
        self.assertGreater(len(results), 0)
        self.assertIn("persistent", results[0].entry.tags)


if __name__ == '__main__':
    # Run async tests
    def run_async_test(test_func):
        """Helper to run async test functions."""
        return asyncio.run(test_func())
    
    # Patch async test methods to run with asyncio
    for test_class in [TestSearchEngine, TestSearchEngineIntegration]:
        for attr_name in dir(test_class):
            attr = getattr(test_class, attr_name)
            if callable(attr) and attr_name.startswith('test_') and asyncio.iscoroutinefunction(attr):
                # Wrap async test method
                def make_sync_test(async_method):
                    def sync_test(self):
                        return asyncio.run(async_method(self))
                    return sync_test
                
                setattr(test_class, attr_name, make_sync_test(attr))
    
    unittest.main()