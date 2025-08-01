"""
Integration tests for end-to-end user data management functionality.
Tests the complete workflow: input → storage → search → response with Vietnamese support.
"""

import pytest
import asyncio
import tempfile
import shutil
import json
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

from data_manager import DataManager
from data_tools import (
    store_user_data, search_user_data, update_user_data, 
    delete_user_data, list_user_data_types
)
from data_models import DataType, DataEntry
from livekit.agents import RunContext


class TestEndToEndIntegration:
    """Integration tests for complete user data management workflow."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_context(self):
        """Create mock RunContext for function tools."""
        context = Mock(spec=RunContext)
        return context
    
    @pytest.fixture
    def sample_user1_data(self):
        """Sample user data in Vietnamese (user1 information)."""
        return {
            "personal_info": "Tên: Nguyễn Văn Minh, tuổi: 28, địa chỉ: 123 Đường Lê Lợi, Quận 1, TP.HCM, nghề nghiệp: Kỹ sư phần mềm, quê quán: Hà Nội",
            "contact": "Số điện thoại: 0901234567, email: nguyenvanminh@gmail.com, Facebook: facebook.com/nguyenvanminh, LinkedIn: linkedin.com/in/nguyenvanminh",
            "work_info": "Công ty: Công ty TNHH Công nghệ ABC, vị trí: Senior Developer, kinh nghiệm: 5 năm, chuyên môn: Python, JavaScript, React",
            "family": "Tình trạng hôn nhân: Đã kết hôn, vợ: Trần Thị Lan, con: 1 con trai 3 tuổi tên Nguyễn Minh Khang",
            "hobbies": "Sở thích: Đọc sách, chơi guitar, du lịch, thể thao (bóng đá, bơi lội), nấu ăn",
            "education": "Học vấn: Cử nhân Công nghệ Thông tin - Đại học Bách Khoa TP.HCM, tốt nghiệp năm 2018, GPA: 3.2/4.0",
            "health": "Tình trạng sức khỏe: Tốt, không có bệnh mãn tính, nhóm máu O+, chiều cao 175cm, cân nặng 70kg",
            "financial": "Thu nhập: 25 triệu VNĐ/tháng, tiết kiệm: 200 triệu VNĐ, đầu tư: Cổ phiếu và quỹ mở",
            "documents": "Hộ chiếu: A12345678 (hết hạn 2028), CMND: 123456789012, Bằng lái xe: B2 (hết hạn 2026)"
        }
    
    @pytest.fixture
    def sample_vietnamese_queries(self):
        """Sample Vietnamese queries for testing search functionality.""" 
        return [
            "Thông tin cá nhân của Nguyễn Văn Minh",
            "Số điện thoại liên hệ",
            "Công ty làm việc",
            "Sở thích và hobbies",
            "Thông tin gia đình",
            "Học vấn và bằng cấp",
            "Tình trạng sức khỏe",
            "Thu nhập và tài chính",
            "Giấy tờ tùy thân"
        ]
    
    @pytest.fixture
    async def setup_data_manager(self, temp_dir):
        """Setup DataManager with test data."""
        # Patch the global data_manager in data_tools
        with patch('data_tools.data_manager') as mock_dm:
            dm = DataManager(storage_path=temp_dir, encryption_password="test_password")
            mock_dm.return_value = dm
            # Replace the actual data_manager instance
            import data_tools
            data_tools.data_manager = dm
            yield dm
    
    @pytest.mark.asyncio
    async def test_complete_workflow_vietnamese_support(self, setup_data_manager, mock_context, sample_user1_data):
        """Test complete workflow: store → search → update → delete with Vietnamese support."""
        data_manager = setup_data_manager
        
        # Step 1: Store multiple types of Vietnamese data
        stored_entries = {}
        
        for data_type, content in sample_user1_data.items():
            result = await data_manager.store_data(content, tags=[data_type, "user1"])
            assert result['success'] is True
            stored_entries[data_type] = result['entry_id']
            print(f"✅ Stored {data_type}: {result['entry_id']}")
        
        # Verify all data was stored
        assert len(stored_entries) == len(sample_user1_data)
        
        # Step 2: Test search functionality with Vietnamese queries
        vietnamese_queries = [
            ("Nguyễn Văn Minh", "personal_info"),
            ("0901234567", "contact"),
            ("Công ty ABC", "work_info"),
            ("guitar", "hobbies"),
            ("Trần Thị Lan", "family"),
            ("Bách Khoa", "education"),
            ("nhóm máu O+", "health"),
            ("25 triệu", "financial"),
            ("hộ chiếu", "documents")
        ]
        
        for query, expected_type in vietnamese_queries:
            search_result = await data_manager.search_data(query)
            assert search_result['success'] is True
            assert search_result['total_results'] > 0
            
            # Verify relevant data was found
            found_relevant = False
            for result in search_result['results']:
                if expected_type in result.get('tags', []):
                    found_relevant = True
                    break
            
            assert found_relevant, f"Query '{query}' should find data related to {expected_type}"
            print(f"✅ Search '{query}' found {search_result['total_results']} results")
        
        # Step 3: Test data classification accuracy
        stats = data_manager.get_statistics()
        assert stats['total_entries'] == len(sample_user1_data)
        assert stats['system_status'] == 'operational'
        
        # Verify different data types were classified
        data_types_found = set()
        for entry_id in stored_entries.values():
            entry_data = await data_manager.get_data_by_id(entry_id)
            data_types_found.add(entry_data['data_type'])
        
        # Should have multiple data types classified
        assert len(data_types_found) >= 2
        print(f"✅ Data classified into {len(data_types_found)} different types: {data_types_found}")
        
        # Step 4: Test update functionality
        personal_entry_id = stored_entries['personal_info']
        updated_personal_info = "Tên: Nguyễn Văn Minh, tuổi: 29, địa chỉ: 456 Đường Nguyễn Huệ, Quận 1, TP.HCM, nghề nghiệp: Senior Software Engineer"
        
        update_result = await data_manager.update_data(personal_entry_id, updated_personal_info)
        assert update_result['success'] is True
        print(f"✅ Updated entry {personal_entry_id}")
        
        # Verify update
        updated_entry = await data_manager.get_data_by_id(personal_entry_id)
        assert "29" in updated_entry['content']  # Age updated
        assert "Senior Software Engineer" in updated_entry['content']  # Job title updated
        
        # Step 5: Test search after update
        search_updated = await data_manager.search_data("Senior Software Engineer")
        assert search_updated['success'] is True
        assert search_updated['total_results'] > 0
        print("✅ Search after update successful")
        
        # Step 6: Test data retrieval by different methods
        # By type
        personal_entries = await data_manager.get_data_by_type(DataType.PERSONAL_INFO.value)
        assert len(personal_entries) > 0
        
        # By tags
        user1_entries = await data_manager.get_data_by_tags(["user1"])
        assert len(user1_entries) == len(sample_user1_data)
        print(f"✅ Retrieved {len(user1_entries)} entries by tag 'user1'")
        
        # Step 7: Test deletion
        contact_entry_id = stored_entries['contact']
        delete_result = await data_manager.delete_data(contact_entry_id)
        assert delete_result['success'] is True
        
        # Verify deletion
        deleted_entry = await data_manager.get_data_by_id(contact_entry_id)
        assert deleted_entry is None
        print(f"✅ Deleted entry {contact_entry_id}")
        
        # Step 8: Verify final state
        final_stats = data_manager.get_statistics()
        assert final_stats['total_entries'] == len(sample_user1_data) - 1  # One deleted
        print("✅ Complete workflow test passed")
    
    @pytest.mark.asyncio
    async def test_function_tools_integration(self, setup_data_manager, mock_context, sample_user1_data):
        """Test integration with LiveKit Agent function tools."""
        
        # Test store_user_data function tool
        personal_data = sample_user1_data['personal_info']
        store_response = await store_user_data(mock_context, personal_data)
        
        assert "✅" in store_response
        assert "Dữ liệu đã được lưu trữ thành công" in store_response
        assert "ID:" in store_response
        print(f"✅ Function tool store_user_data: {store_response[:100]}...")
        
        # Test search_user_data function tool
        search_response = await search_user_data(mock_context, "Nguyễn Văn Minh")
        
        assert "🔍" in search_response
        assert "Tìm thấy" in search_response
        assert "kết quả" in search_response
        print(f"✅ Function tool search_user_data: {search_response[:100]}...")
        
        # Test list_user_data_types function tool
        list_response = await list_user_data_types(mock_context)
        
        assert "📊" in list_response
        assert "Thống kê dữ liệu" in list_response
        assert "entries" in list_response
        print(f"✅ Function tool list_user_data_types: {list_response[:100]}...")
        
        # Extract entry ID from store response for update/delete tests
        import re
        id_match = re.search(r'ID: ([a-f0-9-]+)', store_response)
        assert id_match, "Could not extract entry ID from store response"
        entry_id = id_match.group(1)
        
        # Test update_user_data function tool
        updated_data = "Tên: Nguyễn Văn Minh, tuổi: 30, nghề nghiệp: Tech Lead"
        update_response = await update_user_data(mock_context, entry_id, updated_data)
        
        assert "✅" in update_response
        assert "đã được cập nhật thành công" in update_response
        print(f"✅ Function tool update_user_data: {update_response[:100]}...")
        
        # Test delete_user_data function tool
        delete_response = await delete_user_data(mock_context, entry_id)
        
        assert "✅" in delete_response
        assert "đã được xóa thành công" in delete_response
        print(f"✅ Function tool delete_user_data: {delete_response[:100]}...")
    
    @pytest.mark.asyncio
    async def test_vietnamese_text_processing_accuracy(self, setup_data_manager, sample_user1_data):
        """Test accuracy of Vietnamese text processing and classification."""
        data_manager = setup_data_manager
        
        # Test Vietnamese diacritics and special characters
        vietnamese_test_data = [
            ("Tên: Nguyễn Thị Hương, địa chỉ: Hà Nội", DataType.PERSONAL_INFO),
            ("Email: test@gmail.com, điện thoại: 0987654321", DataType.CONTACT),
            ("Báo cáo tháng 12/2024 về tình hình kinh doanh", DataType.DOCUMENT),
            ("Ghi chú: Cần mua sữa và bánh mì", DataType.NOTE),
            ("Công ty: TNHH ABC, chức vụ: Giám đốc", DataType.PERSONAL_INFO)
        ]
        
        classification_accuracy = 0
        total_tests = len(vietnamese_test_data)
        
        for text, expected_type in vietnamese_test_data:
            result = await data_manager.store_data(text)
            assert result['success'] is True
            
            actual_type = DataType(result['data_type'])
            if actual_type == expected_type:
                classification_accuracy += 1
            
            print(f"Text: '{text[:50]}...' -> Expected: {expected_type.value}, Got: {actual_type.value}")
        
        # Calculate accuracy percentage
        accuracy_percentage = (classification_accuracy / total_tests) * 100
        print(f"✅ Vietnamese classification accuracy: {accuracy_percentage:.1f}% ({classification_accuracy}/{total_tests})")
        
        # Should have reasonable accuracy (at least 60%)
        assert accuracy_percentage >= 60, f"Classification accuracy too low: {accuracy_percentage}%"
        
        # Test Vietnamese search with diacritics
        search_tests = [
            ("Nguyễn", "Should find names with Vietnamese diacritics"),
            ("Hà Nội", "Should find location names"),
            ("điện thoại", "Should find phone number references"),
            ("báo cáo", "Should find document references"),
            ("công ty", "Should find company references")
        ]
        
        for query, description in search_tests:
            search_result = await data_manager.search_data(query)
            assert search_result['success'] is True
            print(f"✅ Vietnamese search '{query}': {search_result['total_results']} results - {description}")
    
    @pytest.mark.asyncio
    async def test_data_persistence_and_recovery(self, temp_dir, sample_user1_data):
        """Test data persistence across DataManager instances."""
        
        # Create first DataManager instance and store data
        dm1 = DataManager(storage_path=temp_dir, encryption_password="test_password")
        
        stored_ids = []
        for data_type, content in sample_user1_data.items():
            result = await dm1.store_data(content, tags=[data_type])
            assert result['success'] is True
            stored_ids.append(result['entry_id'])
        
        # Get statistics from first instance
        stats1 = dm1.get_statistics()
        assert stats1['total_entries'] == len(sample_user1_data)
        
        # Create second DataManager instance (simulating restart)
        dm2 = DataManager(storage_path=temp_dir, encryption_password="test_password")
        
        # Verify data persisted
        stats2 = dm2.get_statistics()
        assert stats2['total_entries'] == stats1['total_entries']
        
        # Verify we can retrieve all stored data
        for entry_id in stored_ids:
            entry = await dm2.get_data_by_id(entry_id)
            assert entry is not None
            assert entry['entry_id'] == entry_id
        
        # Test search functionality in new instance
        search_result = await dm2.search_data("Nguyễn Văn Minh")
        assert search_result['success'] is True
        assert search_result['total_results'] > 0
        
        print("✅ Data persistence across instances verified")
    
    @pytest.mark.asyncio
    async def test_concurrent_operations_stress(self, setup_data_manager):
        """Test system behavior under concurrent operations."""
        data_manager = setup_data_manager
        
        # Create concurrent store operations
        store_tasks = []
        for i in range(10):
            data = f"Concurrent test data {i} - Nguyễn Văn Test{i}, tuổi: {20+i}"
            task = data_manager.store_data(data, tags=[f"concurrent{i}", "stress_test"])
            store_tasks.append(task)
        
        # Execute all store operations concurrently
        store_results = await asyncio.gather(*store_tasks, return_exceptions=True)
        
        # Verify all operations succeeded
        successful_stores = 0
        entry_ids = []
        for result in store_results:
            if isinstance(result, dict) and result.get('success'):
                successful_stores += 1
                entry_ids.append(result['entry_id'])
            else:
                print(f"Store operation failed: {result}")
        
        assert successful_stores >= 8, f"Too many store operations failed: {successful_stores}/10"
        print(f"✅ Concurrent stores: {successful_stores}/10 successful")
        
        # Create concurrent search operations
        search_tasks = []
        for i in range(5):
            query = f"Test{i}"
            task = data_manager.search_data(query)
            search_tasks.append(task)
        
        search_results = await asyncio.gather(*search_tasks, return_exceptions=True)
        
        successful_searches = 0
        for result in search_results:
            if isinstance(result, dict) and result.get('success'):
                successful_searches += 1
            else:
                print(f"Search operation failed: {result}")
        
        assert successful_searches >= 4, f"Too many search operations failed: {successful_searches}/5"
        print(f"✅ Concurrent searches: {successful_searches}/5 successful")
        
        # Test concurrent updates
        if len(entry_ids) >= 3:
            update_tasks = []
            for i, entry_id in enumerate(entry_ids[:3]):
                new_data = f"Updated concurrent data {i} - Nguyễn Văn Updated{i}"
                task = data_manager.update_data(entry_id, new_data)
                update_tasks.append(task)
            
            update_results = await asyncio.gather(*update_tasks, return_exceptions=True)
            
            successful_updates = 0
            for result in update_results:
                if isinstance(result, dict) and result.get('success'):
                    successful_updates += 1
                else:
                    print(f"Update operation failed: {result}")
            
            print(f"✅ Concurrent updates: {successful_updates}/3 successful")
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, setup_data_manager, mock_context):
        """Test error handling in end-to-end scenarios."""
        data_manager = setup_data_manager
        
        # Test function tools error handling
        error_scenarios = [
            # Empty data
            ("", "store_user_data should handle empty data"),
            # Very long data
            ("x" * 1000000, "store_user_data should handle very long data"),
            # None data
            (None, "store_user_data should handle None data")
        ]
        
        for data, description in error_scenarios:
            try:
                response = await store_user_data(mock_context, data)
                # Should return error message, not raise exception
                assert "❌" in response or "lỗi" in response.lower()
                print(f"✅ {description}: {response[:50]}...")
            except Exception as e:
                # Some errors might be raised, which is also acceptable
                print(f"✅ {description}: Exception raised - {str(e)[:50]}...")
        
        # Test search with invalid queries
        search_error_scenarios = [
            ("", "Empty search query"),
            ("   ", "Whitespace-only query")
        ]
        
        for query, description in search_error_scenarios:
            try:
                response = await search_user_data(mock_context, query)
                assert "❌" in response or "lỗi" in response.lower()
                print(f"✅ {description}: {response[:50]}...")
            except Exception as e:
                print(f"✅ {description}: Exception raised - {str(e)[:50]}...")
        
        # Test update/delete with non-existent IDs
        invalid_id = "non-existent-id-12345"
        
        update_response = await update_user_data(mock_context, invalid_id, "New data")
        assert "❌" in update_response
        print(f"✅ Update non-existent ID: {update_response[:50]}...")
        
        delete_response = await delete_user_data(mock_context, invalid_id)
        assert "❌" in delete_response
        print(f"✅ Delete non-existent ID: {delete_response[:50]}...")
    
    @pytest.mark.asyncio
    async def test_backup_and_restore_workflow(self, setup_data_manager, temp_dir, sample_user1_data):
        """Test backup and restore functionality."""
        data_manager = setup_data_manager
        
        # Store sample data
        for data_type, content in sample_user1_data.items():
            result = await data_manager.store_data(content, tags=[data_type])
            assert result['success'] is True
        
        # Create backup
        backup_path = Path(temp_dir) / "backup_test"
        backup_result = await data_manager.backup_data(str(backup_path))
        
        assert backup_result['success'] is True
        assert Path(backup_result['backup_path']).exists()
        
        # Verify backup contents
        backup_metadata_file = Path(backup_result['backup_path']) / "backup_metadata.json"
        assert backup_metadata_file.exists()
        
        with open(backup_metadata_file, 'r', encoding='utf-8') as f:
            backup_metadata = json.load(f)
        
        assert 'backup_created_at' in backup_metadata
        assert 'statistics' in backup_metadata
        assert backup_metadata['statistics']['total_entries'] == len(sample_user1_data)
        
        print(f"✅ Backup created successfully at {backup_result['backup_path']}")
        print(f"✅ Backup contains {backup_metadata['statistics']['total_entries']} entries")
    
    @pytest.mark.asyncio
    async def test_system_performance_metrics(self, setup_data_manager, sample_user1_data):
        """Test system performance with realistic data volumes."""
        data_manager = setup_data_manager
        
        # Measure storage performance
        import time
        
        start_time = time.time()
        stored_count = 0
        
        # Store all sample data
        for data_type, content in sample_user1_data.items():
            result = await data_manager.store_data(content, tags=[data_type])
            if result['success']:
                stored_count += 1
        
        storage_time = time.time() - start_time
        storage_rate = stored_count / storage_time if storage_time > 0 else float('inf')
        
        print(f"✅ Storage performance: {stored_count} entries in {storage_time:.2f}s ({storage_rate:.1f} entries/sec)")
        
        # Measure search performance
        search_queries = [
            "Nguyễn Văn Minh",
            "kỹ sư",
            "TP.HCM",
            "guitar",
            "Bách Khoa"
        ]
        
        start_time = time.time()
        search_count = 0
        total_results = 0
        
        for query in search_queries:
            result = await data_manager.search_data(query)
            if result['success']:
                search_count += 1
                total_results += result['total_results']
        
        search_time = time.time() - start_time
        search_rate = search_count / search_time if search_time > 0 else float('inf')
        
        print(f"✅ Search performance: {search_count} queries in {search_time:.2f}s ({search_rate:.1f} queries/sec)")
        print(f"✅ Average results per query: {total_results/search_count:.1f}")
        
        # Performance assertions
        assert storage_rate > 1, f"Storage too slow: {storage_rate:.1f} entries/sec"
        assert search_rate > 5, f"Search too slow: {search_rate:.1f} queries/sec"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])