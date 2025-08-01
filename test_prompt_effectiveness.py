"""
Test script to verify the effectiveness of updated prompts for data-aware responses.
This script tests various data management scenarios with Vietnamese language patterns.
"""

import asyncio
import json
from data_manager import DataManager
from data_tools import store_user_data, search_user_data, update_user_data, delete_user_data
from prompts import AGENT_INSTRUCTION, SESSION_INSTRUCTION

class MockRunContext:
    """Mock context for testing function tools"""
    pass

async def test_prompt_effectiveness():
    """Test the effectiveness of updated prompts with sample data scenarios"""
    
    print("🧪 Testing Prompt Effectiveness for Data-Aware Responses")
    print("=" * 60)
    
    # Initialize mock context
    context = MockRunContext()
    
    # Test scenarios with Vietnamese language patterns
    test_scenarios = [
        {
            "name": "Lưu trữ thông tin cá nhân",
            "action": "store",
            "data": "Tên mình là Nguyễn Văn An, 28 tuổi, làm việc tại công ty FPT Software, chuyên về AI và Machine Learning",
            "expected_patterns": ["lưu", "thành công", "knowledge base", "ID"]
        },
        {
            "name": "Lưu trữ thông tin liên hệ", 
            "action": "store",
            "data": "Số điện thoại: 0901234567, Email: an.nguyen@fpt.com.vn, Địa chỉ: 123 Lê Lợi, Quận 1, TP.HCM",
            "expected_patterns": ["lưu", "contact", "mã hóa"]
        },
        {
            "name": "Tìm kiếm thông tin đã lưu",
            "action": "search", 
            "query": "thông tin về công ty",
            "expected_patterns": ["tìm thấy", "FPT Software", "độ liên quan"]
        },
        {
            "name": "Tìm kiếm thông tin cá nhân",
            "action": "search",
            "query": "tên và tuổi của mình",
            "expected_patterns": ["Nguyễn Văn An", "28 tuổi"]
        },
        {
            "name": "Cập nhật thông tin",
            "action": "update",
            "identifier": "FPT Software",
            "new_data": "Làm việc tại công ty FPT Software, vị trí Senior AI Engineer, kinh nghiệm 5 năm",
            "expected_patterns": ["cập nhật", "thành công", "Senior AI Engineer"]
        },
        {
            "name": "Xóa thông tin không cần thiết",
            "action": "delete", 
            "identifier": "số điện thoại",
            "expected_patterns": ["xóa", "thành công", "knowledge base"]
        }
    ]
    
    print("📋 Kiểm tra các mẫu ngôn ngữ tiếng Việt trong AGENT_INSTRUCTION:")
    vietnamese_patterns = [
        "lưu thông tin này", "ghi nhớ điều này", "save thông tin",
        "tìm thông tin về", "search trong dữ liệu", 
        "cập nhật thông tin", "sửa lại thông tin",
        "xóa thông tin", "delete thông tin về"
    ]
    
    for pattern in vietnamese_patterns:
        if pattern in AGENT_INSTRUCTION:
            print(f"  ✅ Tìm thấy pattern: '{pattern}'")
        else:
            print(f"  ❌ Thiếu pattern: '{pattern}'")
    
    print("\n📋 Kiểm tra hướng dẫn sử dụng dữ liệu đã lưu:")
    data_usage_patterns = [
        "Như mình nhớ thì", "Theo thông tin bạn đã chia sẻ",
        "knowledge base", "dữ liệu đã lưu"
    ]
    
    for pattern in data_usage_patterns:
        if pattern in AGENT_INSTRUCTION:
            print(f"  ✅ Tìm thấy pattern: '{pattern}'")
        else:
            print(f"  ❌ Thiếu pattern: '{pattern}'")
    
    print("\n🔧 Kiểm tra SESSION_INSTRUCTION có hướng dẫn data-aware:")
    session_checks = [
        "search_user_data tool", "stored data", "Data-Aware Response Strategy"
    ]
    
    for check in session_checks:
        if check in SESSION_INSTRUCTION:
            print(f"  ✅ Có hướng dẫn: '{check}'")
        else:
            print(f"  ❌ Thiếu hướng dẫn: '{check}'")
    
    print("\n🧪 Thực hiện test scenarios với function tools:")
    print("-" * 50)
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{i}. {scenario['name']}")
        
        try:
            if scenario['action'] == 'store':
                result = await store_user_data(context, scenario['data'])
            elif scenario['action'] == 'search':
                result = await search_user_data(context, scenario['query'])
            elif scenario['action'] == 'update':
                result = await update_user_data(context, scenario['identifier'], scenario['new_data'])
            elif scenario['action'] == 'delete':
                result = await delete_user_data(context, scenario['identifier'])
            
            print(f"   Kết quả: {result}")
            
            # Check if expected patterns are in the result
            patterns_found = []
            for pattern in scenario['expected_patterns']:
                if pattern.lower() in result.lower():
                    patterns_found.append(pattern)
            
            if patterns_found:
                print(f"   ✅ Tìm thấy patterns: {', '.join(patterns_found)}")
            else:
                print(f"   ⚠️  Không tìm thấy expected patterns: {', '.join(scenario['expected_patterns'])}")
                
        except Exception as e:
            print(f"   ❌ Lỗi: {str(e)}")
    
    print("\n📊 Tổng kết kiểm tra prompt effectiveness:")
    print("-" * 50)
    
    # Check if prompts include all required elements
    required_elements = {
        "Vietnamese data management patterns": ["lưu", "tìm", "cập nhật", "xóa"],
        "English data management patterns": ["remember", "search", "update", "delete"], 
        "Data usage guidance": ["knowledge base", "dữ liệu đã lưu"],
        "Response confirmation patterns": ["Okela", "Roger", "Will do"],
        "Natural data reference": ["Như mình nhớ", "Theo thông tin"]
    }
    
    total_checks = 0
    passed_checks = 0
    
    for category, patterns in required_elements.items():
        print(f"\n{category}:")
        for pattern in patterns:
            total_checks += 1
            if pattern in AGENT_INSTRUCTION or pattern in SESSION_INSTRUCTION:
                print(f"  ✅ {pattern}")
                passed_checks += 1
            else:
                print(f"  ❌ {pattern}")
    
    success_rate = (passed_checks / total_checks) * 100
    print(f"\n🎯 Tỷ lệ thành công: {passed_checks}/{total_checks} ({success_rate:.1f}%)")
    
    if success_rate >= 80:
        print("✅ Prompts đã được cải thiện hiệu quả cho data-aware responses!")
    else:
        print("⚠️  Prompts cần được cải thiện thêm.")
    
    return success_rate >= 80

if __name__ == "__main__":
    asyncio.run(test_prompt_effectiveness())