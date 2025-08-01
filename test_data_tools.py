"""
Unit tests for data_tools.py function tools.
Tests the integration between LiveKit Agent function tools and data management system.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from livekit.agents import RunContext

# Import the function tools to test
from data_tools import (
    store_user_data,
    search_user_data,
    update_user_data,
    delete_user_data,
    list_user_data_types
)


class TestDataTools:
    """Test class for data management function tools."""
    
    @pytest.fixture
    def mock_context(self):
        """Create a mock RunContext for testing."""
        context = Mock(spec=RunContext)
        return context
    
    @pytest.fixture
    def mock_data_manager(self):
        """Create a mock DataManager for testing."""
        with patch('data_tools.data_manager') as mock_dm:
            yield mock_dm
    
    @pytest.mark.asyncio
    async def test_store_user_data_success(self, mock_context, mock_data_manager):
        """Test successful data storage."""
        # Arrange
        test_data = "Tên tôi là Nguyễn Văn A, số điện thoại 0123456789"
        test_data_type = "personal_info"
        
        mock_data_manager.store_data = AsyncMock(return_value={
            'success': True,
            'entry_id': 'test_id_123',
            'data_type': 'personal_info',
            'message': 'Data stored successfully'
        })
        
        # Act
        result = await store_user_data(mock_context, test_data, test_data_type)
        
        # Assert
        assert "✅" in result
        assert "test_id_123" in result
        assert "personal_info" in result
        assert "thành công" in result
        mock_data_manager.store_data.assert_called_once_with(test_data, test_data_type)
    
    @pytest.mark.asyncio
    async def test_store_user_data_failure(self, mock_context, mock_data_manager):
        """Test data storage failure."""
        # Arrange
        test_data = "Test data"
        mock_data_manager.store_data = AsyncMock(return_value={
            'success': False,
            'error': 'Storage failed'
        })
        
        # Act
        result = await store_user_data(mock_context, test_data)
        
        # Assert
        assert "❌" in result
        assert "lỗi" in result.lower()
        mock_data_manager.store_data.assert_called_once_with(test_data, None)
    
    @pytest.mark.asyncio
    async def test_store_user_data_exception(self, mock_context, mock_data_manager):
        """Test data storage with exception."""
        # Arrange
        test_data = "Test data"
        mock_data_manager.store_data.side_effect = Exception("Database error")
        
        # Act
        result = await store_user_data(mock_context, test_data)
        
        # Assert
        assert "❌" in result
        assert "Database error" in result
    
    @pytest.mark.asyncio
    async def test_search_user_data_success(self, mock_context, mock_data_manager):
        """Test successful data search."""
        # Arrange
        test_query = "tìm thông tin cá nhân"
        mock_search_results = {
            'success': True,
            'total_results': 2,
            'results': [
                {
                    'entry_id': 'id1',
                    'content': 'Tên: Nguyễn Văn A, SĐT: 0123456789',
                    'data_type': 'personal_info',
                    'relevance_score': 0.95,
                    'created_at': '2024-01-15T10:30:00'
                },
                {
                    'entry_id': 'id2', 
                    'content': 'Email: test@example.com',
                    'data_type': 'contact',
                    'relevance_score': 0.87,
                    'created_at': '2024-01-16T14:20:00'
                }
            ]
        }
        
        mock_data_manager.search_data = AsyncMock(return_value=mock_search_results)
        
        # Act
        result = await search_user_data(mock_context, test_query)
        
        # Assert
        assert "🔍" in result
        assert "Tìm thấy 2 kết quả" in result
        assert "personal_info" in result
        assert "0.95" in result
        assert "id1" in result
        mock_data_manager.search_data.assert_called_once_with(test_query)
    
    @pytest.mark.asyncio
    async def test_search_user_data_no_results(self, mock_context, mock_data_manager):
        """Test search with no results."""
        # Arrange
        test_query = "không tìm thấy gì"
        mock_data_manager.search_data = AsyncMock(return_value={
            'success': True,
            'total_results': 0,
            'results': []
        })
        
        # Act
        result = await search_user_data(mock_context, test_query)
        
        # Assert
        assert "🔍" in result
        assert "Không tìm thấy" in result
        mock_data_manager.search_data.assert_called_once_with(test_query)
    
    @pytest.mark.asyncio
    async def test_search_user_data_exception(self, mock_context, mock_data_manager):
        """Test search with exception."""
        # Arrange
        test_query = "test query"
        mock_data_manager.search_data.side_effect = Exception("Search error")
        
        # Act
        result = await search_user_data(mock_context, test_query)
        
        # Assert
        assert "❌" in result
        assert "Search error" in result
    
    @pytest.mark.asyncio
    async def test_update_user_data_success(self, mock_context, mock_data_manager):
        """Test successful data update."""
        # Arrange
        test_identifier = "test_id_123"
        test_new_data = "Tên mới: Nguyễn Văn B"
        
        mock_data_manager.update_data = AsyncMock(return_value={
            'success': True,
            'entry_id': test_identifier,
            'data_type': 'personal_info',
            'message': 'Updated successfully'
        })
        
        # Act
        result = await update_user_data(mock_context, test_identifier, test_new_data)
        
        # Assert
        assert "✅" in result
        assert test_identifier in result
        assert "personal_info" in result
        assert "cập nhật thành công" in result
        mock_data_manager.update_data.assert_called_once_with(test_identifier, test_new_data)
    
    @pytest.mark.asyncio
    async def test_update_user_data_not_found(self, mock_context, mock_data_manager):
        """Test update with non-existent identifier."""
        # Arrange
        test_identifier = "non_existent_id"
        test_new_data = "New data"
        
        mock_data_manager.update_data = AsyncMock(return_value={
            'success': False,
            'error': 'Entry not found'
        })
        
        # Act
        result = await update_user_data(mock_context, test_identifier, test_new_data)
        
        # Assert
        assert "❌" in result
        assert "Không tìm thấy" in result
        assert test_identifier in result
    
    @pytest.mark.asyncio
    async def test_delete_user_data_success(self, mock_context, mock_data_manager):
        """Test successful data deletion."""
        # Arrange
        test_identifier = "test_id_123"
        
        mock_data_manager.delete_data = AsyncMock(return_value={
            'success': True,
            'entry_id': test_identifier,
            'message': 'Deleted successfully'
        })
        
        # Act
        result = await delete_user_data(mock_context, test_identifier)
        
        # Assert
        assert "✅" in result
        assert test_identifier in result
        assert "xóa thành công" in result
        mock_data_manager.delete_data.assert_called_once_with(test_identifier)
    
    @pytest.mark.asyncio
    async def test_delete_user_data_not_found(self, mock_context, mock_data_manager):
        """Test deletion with non-existent identifier."""
        # Arrange
        test_identifier = "non_existent_id"
        
        mock_data_manager.delete_data = AsyncMock(return_value={
            'success': False,
            'error': 'Entry not found'
        })
        
        # Act
        result = await delete_user_data(mock_context, test_identifier)
        
        # Assert
        assert "❌" in result
        assert "Không tìm thấy" in result
        assert test_identifier in result
    
    @pytest.mark.asyncio
    async def test_list_user_data_types_success(self, mock_context, mock_data_manager):
        """Test successful data types listing."""
        # Arrange
        mock_stats = {
            'total_entries': 10,
            'encrypted_entries': 3,
            'data_types': {
                'personal_info': 4,
                'document': 3,
                'contact': 2,
                'note': 1
            },
            'system_status': 'operational'
        }
        
        mock_data_manager.get_statistics.return_value = mock_stats
        
        # Act
        result = await list_user_data_types(mock_context)
        
        # Assert
        assert "📊" in result
        assert "personal_info**: 4 entries" in result
        assert "document**: 3 entries" in result
        assert "Tổng cộng**: 10 entries" in result
        assert "Dữ liệu được mã hóa**: 3 entries" in result
        assert "operational" in result
        mock_data_manager.get_statistics.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_list_user_data_types_empty(self, mock_context, mock_data_manager):
        """Test data types listing with no data."""
        # Arrange
        mock_stats = {
            'total_entries': 0,
            'encrypted_entries': 0,
            'data_types': {},
            'system_status': 'operational'
        }
        
        mock_data_manager.get_statistics.return_value = mock_stats
        
        # Act
        result = await list_user_data_types(mock_context)
        
        # Assert
        assert "📊" in result
        assert "Chưa có dữ liệu nào được phân loại" in result
        assert "Tổng cộng**: 0 entries" in result
    
    @pytest.mark.asyncio
    async def test_list_user_data_types_error(self, mock_context, mock_data_manager):
        """Test data types listing with system error."""
        # Arrange
        mock_stats = {
            'system_status': 'error',
            'error': 'Database connection failed'
        }
        
        mock_data_manager.get_statistics.return_value = mock_stats
        
        # Act
        result = await list_user_data_types(mock_context)
        
        # Assert
        assert "📊" in result
        assert "có lỗi xảy ra" in result
    
    @pytest.mark.asyncio
    async def test_list_user_data_types_exception(self, mock_context, mock_data_manager):
        """Test data types listing with exception."""
        # Arrange
        mock_data_manager.get_statistics.side_effect = Exception("Stats error")
        
        # Act
        result = await list_user_data_types(mock_context)
        
        # Assert
        assert "❌" in result
        assert "Stats error" in result


class TestDataToolsIntegration:
    """Integration tests for data tools with Vietnamese language support."""
    
    @pytest.fixture
    def mock_context(self):
        """Create a mock RunContext for testing."""
        context = Mock(spec=RunContext)
        return context
    
    @pytest.mark.asyncio
    async def test_vietnamese_text_handling(self, mock_context):
        """Test handling of Vietnamese text in function tools."""
        with patch('data_tools.data_manager') as mock_dm:
            # Test Vietnamese personal information
            vietnamese_data = "Tên tôi là Nguyễn Thị Hương, sinh năm 1990, quê ở Hà Nội"
            
            mock_dm.store_data = AsyncMock(return_value={
                'success': True,
                'entry_id': 'vn_test_123',
                'data_type': 'personal_info'
            })
            
            result = await store_user_data(mock_context, vietnamese_data)
            
            assert "✅" in result
            assert "vn_test_123" in result
            assert "thành công" in result
    
    @pytest.mark.asyncio
    async def test_error_messages_in_vietnamese(self, mock_context):
        """Test that error messages are displayed in Vietnamese."""
        with patch('data_tools.data_manager') as mock_dm:
            mock_dm.search_data = AsyncMock(return_value={
                'success': True,
                'total_results': 0,
                'results': []
            })
            
            result = await search_user_data(mock_context, "test query")
            
            assert "Không tìm thấy" in result
            assert "🔍" in result


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])