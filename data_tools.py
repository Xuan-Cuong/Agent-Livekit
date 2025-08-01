"""
Function tools for integrating user data management with LiveKit Agent.
These tools allow the agent to store, search, update, and delete user data.
"""

from livekit.agents import function_tool, RunContext
from data_manager import DataManager
from error_handler import handle_error, log_operation, ValidationError
import logging
import json

# Initialize the data manager
data_manager = DataManager()

logger = logging.getLogger(__name__)


@function_tool()
async def store_user_data(context: RunContext, data: str, data_type: str = None) -> str:
    """
    Lưu trữ dữ liệu người dùng vào knowledge base.
    
    Args:
        data: Dữ liệu cần lưu trữ (văn bản tiếng Việt được hỗ trợ)
        data_type: Loại dữ liệu (tùy chọn) - personal_info, document, contact, note, other
    
    Returns:
        Thông báo xác nhận việc lưu trữ thành công hoặc thông báo lỗi
    """
    logger.info(f"Function tool called: store_user_data with data length: {len(data) if data else 0}")
    
    result = await data_manager.store_data(data, data_type)
    
    if result.get('success'):
        entry_id = result.get('entry_id')
        classified_type = result.get('data_type')
        return f"✅ Dữ liệu đã được lưu trữ thành công vào knowledge base với ID: {entry_id}. Loại dữ liệu: {classified_type}. Tôi sẽ sử dụng thông tin này để trả lời các câu hỏi của bạn trong tương lai."
    else:
        # Return the user-friendly error message from the enhanced error handler
        return f"❌ {result.get('message', 'Có lỗi xảy ra khi lưu trữ dữ liệu. Vui lòng thử lại.')}"


@function_tool()
async def search_user_data(context: RunContext, query: str) -> str:
    """
    Tìm kiếm dữ liệu người dùng trong knowledge base.
    
    Args:
        query: Truy vấn tìm kiếm (hỗ trợ tiếng Việt và ngôn ngữ tự nhiên)
    
    Returns:
        Kết quả tìm kiếm hoặc thông báo không tìm thấy
    """
    logger.info(f"Function tool called: search_user_data with query: {query}")
    
    search_result = await data_manager.search_data(query)
    
    if search_result.get('success') and search_result.get('results'):
        results = search_result['results']
        total_results = search_result['total_results']
        
        # Format results for user-friendly display
        response = f"🔍 Tìm thấy {total_results} kết quả:\n\n"
        
        for i, result in enumerate(results[:5], 1):  # Limit to top 5 results
            response += f"{i}. **{result['data_type']}** (Độ liên quan: {result['relevance_score']:.2f})\n"
            response += f"   {result['content'][:200]}{'...' if len(result['content']) > 200 else ''}\n"
            response += f"   _ID: {result['entry_id']} | Tạo lúc: {result['created_at'][:10]}_\n\n"
        
        if total_results > 5:
            response += f"... và {total_results - 5} kết quả khác."
            
        return response
    else:
        # Return the user-friendly error message from the enhanced error handler
        return f"🔍 {search_result.get('message', 'Không tìm thấy dữ liệu phù hợp với truy vấn của bạn.')}"


@function_tool()
async def update_user_data(context: RunContext, identifier: str, new_data: str) -> str:
    """
    Cập nhật dữ liệu người dùng đã lưu trữ.
    
    Args:
        identifier: ID hoặc mô tả của dữ liệu cần cập nhật
        new_data: Dữ liệu mới để thay thế
    
    Returns:
        Thông báo xác nhận cập nhật thành công hoặc thông báo lỗi
    """
    logger.info(f"Function tool called: update_user_data with identifier: {identifier}")
    
    result = await data_manager.update_data(identifier, new_data)
    
    if result.get('success'):
        entry_id = result.get('entry_id')
        data_type = result.get('data_type')
        return f"✅ Dữ liệu với ID {entry_id} đã được cập nhật thành công. Loại dữ liệu: {data_type}. Thông tin mới sẽ được sử dụng trong các phản hồi tiếp theo."
    else:
        # Return the user-friendly error message from the enhanced error handler
        return f"❌ {result.get('message', f'Không tìm thấy dữ liệu với identifier \'{identifier}\' để cập nhật.')}"


@function_tool()
async def delete_user_data(context: RunContext, identifier: str) -> str:
    """
    Xóa dữ liệu người dùng khỏi knowledge base.
    
    Args:
        identifier: ID hoặc mô tả của dữ liệu cần xóa
    
    Returns:
        Thông báo xác nhận xóa thành công hoặc thông báo lỗi
    """
    logger.info(f"Function tool called: delete_user_data with identifier: {identifier}")
    
    result = await data_manager.delete_data(identifier)
    
    if result.get('success'):
        entry_id = result.get('entry_id')
        return f"✅ Dữ liệu với ID {entry_id} đã được xóa thành công khỏi knowledge base."
    else:
        # Return the user-friendly error message from the enhanced error handler
        return f"❌ {result.get('message', f'Không tìm thấy dữ liệu với identifier \'{identifier}\' để xóa.')}"


@function_tool()
async def list_user_data_types(context: RunContext) -> str:
    """
    Liệt kê các loại dữ liệu có thể lưu trữ và số lượng entries cho mỗi loại.
    
    Returns:
        Danh sách các loại dữ liệu và thống kê
    """
    try:
        logger.info("Listing user data types and statistics")
        
        stats = data_manager.get_statistics()
        
        if not stats or stats.get('system_status') == 'error':
            return "📊 Chưa có dữ liệu nào được lưu trữ trong knowledge base hoặc có lỗi xảy ra."
        
        response = "📊 **Thống kê dữ liệu trong knowledge base:**\n\n"
        
        total_entries = stats.get('total_entries', 0)
        encrypted_entries = stats.get('encrypted_entries', 0)
        data_types = stats.get('data_types', {})
        
        if data_types:
            for data_type, count in data_types.items():
                response += f"• **{data_type}**: {count} entries\n"
        else:
            response += "• Chưa có dữ liệu nào được phân loại\n"
        
        response += f"\n**Tổng cộng**: {total_entries} entries"
        response += f"\n**Dữ liệu được mã hóa**: {encrypted_entries} entries"
        response += f"\n**Trạng thái hệ thống**: {stats.get('system_status', 'unknown')}"
        
        return response
        
    except Exception as e:
        logger.error(f"Error listing user data types: {str(e)}")
        return f"❌ Lỗi khi lấy thống kê dữ liệu: {str(e)}"


# Export all function tools for easy import
__all__ = [
    'store_user_data',
    'search_user_data', 
    'update_user_data',
    'delete_user_data',
    'list_user_data_types'
]