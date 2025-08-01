"""
Comprehensive error handling and logging system for User Data Management.
Provides centralized error handling, logging, and user-friendly error messages in Vietnamese.
"""

import logging
import traceback
import json
from datetime import datetime
from typing import Dict, Any, Optional, Union
from enum import Enum
from pathlib import Path


class ErrorType(Enum):
    """Types of errors that can occur in the system."""
    VALIDATION_ERROR = "validation_error"
    STORAGE_ERROR = "storage_error"
    ENCRYPTION_ERROR = "encryption_error"
    SEARCH_ERROR = "search_error"
    CLASSIFICATION_ERROR = "classification_error"
    PERMISSION_ERROR = "permission_error"
    NETWORK_ERROR = "network_error"
    SYSTEM_ERROR = "system_error"
    DATA_CORRUPTION_ERROR = "data_corruption_error"
    AUTHENTICATION_ERROR = "authentication_error"


class SecurityEventType(Enum):
    """Types of security events to log."""
    DATA_ACCESS = "data_access"
    DATA_MODIFICATION = "data_modification"
    DATA_DELETION = "data_deletion"
    ENCRYPTION_FAILURE = "encryption_failure"
    DECRYPTION_FAILURE = "decryption_failure"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    SYSTEM_BREACH_ATTEMPT = "system_breach_attempt"


class DataManagementError(Exception):
    """Base exception class for data management operations."""
    
    def __init__(self, message: str, error_type: ErrorType, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.error_type = error_type
        self.details = details or {}
        self.timestamp = datetime.now()
        super().__init__(message)


class ValidationError(DataManagementError):
    """Exception for data validation errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.VALIDATION_ERROR, details)


class StorageError(DataManagementError):
    """Exception for storage-related errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.STORAGE_ERROR, details)


class EncryptionError(DataManagementError):
    """Exception for encryption/decryption errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.ENCRYPTION_ERROR, details)


class SearchError(DataManagementError):
    """Exception for search-related errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.SEARCH_ERROR, details)


class SecurityError(DataManagementError):
    """Exception for security-related errors."""
    
    def __init__(self, message: str, error_type: ErrorType, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, error_type, details)


class ErrorHandler:
    """Centralized error handler with logging and user-friendly messages."""
    
    def __init__(self, log_file_path: str = "KMS/logs/data_management.log"):
        """
        Initialize error handler with logging configuration.
        
        Args:
            log_file_path: Path to the log file
        """
        self.log_file_path = Path(log_file_path)
        self.log_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self._setup_logging()
        
        # Vietnamese error messages
        self._vietnamese_messages = {
            ErrorType.VALIDATION_ERROR: "Dữ liệu không hợp lệ",
            ErrorType.STORAGE_ERROR: "Lỗi lưu trữ dữ liệu",
            ErrorType.ENCRYPTION_ERROR: "Lỗi mã hóa dữ liệu",
            ErrorType.SEARCH_ERROR: "Lỗi tìm kiếm dữ liệu",
            ErrorType.CLASSIFICATION_ERROR: "Lỗi phân loại dữ liệu",
            ErrorType.PERMISSION_ERROR: "Không có quyền truy cập",
            ErrorType.NETWORK_ERROR: "Lỗi kết nối mạng",
            ErrorType.SYSTEM_ERROR: "Lỗi hệ thống",
            ErrorType.DATA_CORRUPTION_ERROR: "Dữ liệu bị hỏng",
            ErrorType.AUTHENTICATION_ERROR: "Lỗi xác thực"
        }
        
        # Detailed Vietnamese error explanations
        self._detailed_messages = {
            "empty_data": "Dữ liệu không được để trống. Vui lòng nhập nội dung cần lưu trữ.",
            "invalid_data_type": "Loại dữ liệu không hợp lệ. Các loại được hỗ trợ: personal_info, document, contact, note, other.",
            "entry_not_found": "Không tìm thấy dữ liệu với ID được chỉ định.",
            "storage_full": "Không đủ dung lượng lưu trữ. Vui lòng xóa một số dữ liệu cũ.",
            "permission_denied": "Bạn không có quyền thực hiện thao tác này.",
            "encryption_failed": "Không thể mã hóa dữ liệu nhạy cảm. Vui lòng thử lại.",
            "decryption_failed": "Không thể giải mã dữ liệu. Dữ liệu có thể bị hỏng.",
            "search_timeout": "Tìm kiếm mất quá nhiều thời gian. Vui lòng thử với từ khóa ngắn hơn.",
            "invalid_query": "Truy vấn tìm kiếm không hợp lệ. Vui lòng nhập từ khóa tìm kiếm.",
            "classification_failed": "Không thể phân loại dữ liệu tự động. Vui lòng chỉ định loại dữ liệu.",
            "file_corrupted": "File dữ liệu bị hỏng. Vui lòng khôi phục từ bản sao lưu.",
            "backup_failed": "Không thể tạo bản sao lưu. Vui lòng kiểm tra quyền ghi file.",
            "restore_failed": "Không thể khôi phục dữ liệu từ bản sao lưu.",
            "network_timeout": "Kết nối mạng bị gián đoạn. Vui lòng thử lại.",
            "system_overload": "Hệ thống đang quá tải. Vui lòng thử lại sau ít phút."
        }
    
    def _setup_logging(self):
        """Setup logging configuration with multiple handlers."""
        # Create logger
        self.logger = logging.getLogger('data_management')
        self.logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # File handler for all logs
        file_handler = logging.FileHandler(self.log_file_path, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # Console handler for errors and warnings
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        
        # Security log handler
        security_log_path = self.log_file_path.parent / "security.log"
        security_handler = logging.FileHandler(security_log_path, encoding='utf-8')
        security_handler.setLevel(logging.INFO)
        
        # Formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        simple_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        
        file_handler.setFormatter(detailed_formatter)
        console_handler.setFormatter(simple_formatter)
        security_handler.setFormatter(detailed_formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # Create security logger
        self.security_logger = logging.getLogger('security')
        self.security_logger.setLevel(logging.INFO)
        self.security_logger.addHandler(security_handler)
    
    def handle_error(self, error: Union[Exception, DataManagementError], 
                    context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Handle and log errors with user-friendly messages.
        
        Args:
            error: Exception or DataManagementError to handle
            context: Additional context information
            
        Returns:
            Dict[str, Any]: Error response with user-friendly message
        """
        context = context or {}
        
        # Extract error information
        if isinstance(error, DataManagementError):
            error_type = error.error_type
            error_message = error.message
            error_details = error.details
        else:
            error_type = ErrorType.SYSTEM_ERROR
            error_message = str(error)
            error_details = {"exception_type": type(error).__name__}
        
        # Log the error
        log_data = {
            "error_type": error_type.value,
            "error_message": error_message,
            "error_details": error_details,
            "context": context,
            "timestamp": datetime.now().isoformat(),
            "traceback": traceback.format_exc() if not isinstance(error, DataManagementError) else None
        }
        
        self.logger.error(f"Error occurred: {json.dumps(log_data, ensure_ascii=False, indent=2)}")
        
        # Log security events if applicable
        if error_type in [ErrorType.PERMISSION_ERROR, ErrorType.AUTHENTICATION_ERROR, ErrorType.ENCRYPTION_ERROR]:
            self._log_security_event(SecurityEventType.SUSPICIOUS_ACTIVITY, {
                "error_type": error_type.value,
                "error_message": error_message,
                "context": context
            })
        
        # Generate user-friendly response
        user_message = self._get_user_friendly_message(error_type, error_message, error_details)
        
        return {
            "success": False,
            "error_type": error_type.value,
            "message": user_message,
            "technical_details": error_message if context.get("include_technical_details") else None,
            "timestamp": datetime.now().isoformat(),
            "error_id": self._generate_error_id()
        }
    
    def _get_user_friendly_message(self, error_type: ErrorType, 
                                  error_message: str, error_details: Dict[str, Any]) -> str:
        """
        Generate user-friendly error message in Vietnamese.
        
        Args:
            error_type: Type of error
            error_message: Technical error message
            error_details: Additional error details
            
        Returns:
            str: User-friendly error message in Vietnamese
        """
        # Get base message
        base_message = self._vietnamese_messages.get(error_type, "Đã xảy ra lỗi không xác định")
        
        # Check for specific error patterns
        error_lower = error_message.lower()
        
        if "empty" in error_lower or "cannot be empty" in error_lower:
            return self._detailed_messages["empty_data"]
        elif "not found" in error_lower:
            return self._detailed_messages["entry_not_found"]
        elif "invalid data type" in error_lower:
            return self._detailed_messages["invalid_data_type"]
        elif "permission" in error_lower or "access" in error_lower:
            return self._detailed_messages["permission_denied"]
        elif "encrypt" in error_lower and "fail" in error_lower:
            return self._detailed_messages["encryption_failed"]
        elif "decrypt" in error_lower and "fail" in error_lower:
            return self._detailed_messages["decryption_failed"]
        elif "timeout" in error_lower:
            return self._detailed_messages["search_timeout"]
        elif "query" in error_lower and ("empty" in error_lower or "invalid" in error_lower):
            return self._detailed_messages["invalid_query"]
        elif "corrupt" in error_lower:
            return self._detailed_messages["file_corrupted"]
        elif "space" in error_lower or "full" in error_lower:
            return self._detailed_messages["storage_full"]
        elif "backup" in error_lower and "fail" in error_lower:
            return self._detailed_messages["backup_failed"]
        elif "restore" in error_lower and "fail" in error_lower:
            return self._detailed_messages["restore_failed"]
        elif "network" in error_lower:
            return self._detailed_messages["network_timeout"]
        elif "overload" in error_lower:
            return self._detailed_messages["system_overload"]
        
        # Return base message with suggestion
        return f"{base_message}. Vui lòng thử lại hoặc liên hệ hỗ trợ nếu lỗi tiếp tục xảy ra."
    
    def _generate_error_id(self) -> str:
        """Generate unique error ID for tracking."""
        import uuid
        return f"ERR-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8]}"
    
    def log_operation(self, operation: str, details: Dict[str, Any], 
                     success: bool = True, user_id: Optional[str] = None):
        """
        Log data operations for audit trail.
        
        Args:
            operation: Operation name (store, search, update, delete)
            details: Operation details
            success: Whether operation was successful
            user_id: Optional user identifier
        """
        log_data = {
            "operation": operation,
            "success": success,
            "details": details,
            "user_id": user_id,
            "timestamp": datetime.now().isoformat()
        }
        
        if success:
            self.logger.info(f"Operation completed: {json.dumps(log_data, ensure_ascii=False)}")
        else:
            self.logger.warning(f"Operation failed: {json.dumps(log_data, ensure_ascii=False)}")
    
    def _log_security_event(self, event_type: SecurityEventType, details: Dict[str, Any]):
        """
        Log security events for monitoring.
        
        Args:
            event_type: Type of security event
            details: Event details
        """
        security_data = {
            "event_type": event_type.value,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "severity": self._get_security_severity(event_type)
        }
        
        self.security_logger.warning(f"Security event: {json.dumps(security_data, ensure_ascii=False)}")
    
    def _get_security_severity(self, event_type: SecurityEventType) -> str:
        """Get security event severity level."""
        high_severity = [
            SecurityEventType.SYSTEM_BREACH_ATTEMPT,
            SecurityEventType.UNAUTHORIZED_ACCESS,
            SecurityEventType.ENCRYPTION_FAILURE
        ]
        
        if event_type in high_severity:
            return "HIGH"
        elif event_type in [SecurityEventType.SUSPICIOUS_ACTIVITY, SecurityEventType.DECRYPTION_FAILURE]:
            return "MEDIUM"
        else:
            return "LOW"
    
    def log_data_access(self, entry_id: str, operation: str, user_id: Optional[str] = None):
        """Log data access for security monitoring."""
        self._log_security_event(SecurityEventType.DATA_ACCESS, {
            "entry_id": entry_id,
            "operation": operation,
            "user_id": user_id
        })
    
    def log_data_modification(self, entry_id: str, operation: str, 
                            changes: Dict[str, Any], user_id: Optional[str] = None):
        """Log data modifications for audit trail."""
        self._log_security_event(SecurityEventType.DATA_MODIFICATION, {
            "entry_id": entry_id,
            "operation": operation,
            "changes": changes,
            "user_id": user_id
        })
    
    def log_encryption_event(self, success: bool, entry_id: Optional[str] = None, 
                           error_details: Optional[str] = None):
        """Log encryption/decryption events."""
        event_type = SecurityEventType.ENCRYPTION_FAILURE if not success else SecurityEventType.DATA_ACCESS
        
        self._log_security_event(event_type, {
            "entry_id": entry_id,
            "encryption_success": success,
            "error_details": error_details
        })
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get error statistics from logs."""
        try:
            stats = {
                "total_errors": 0,
                "error_types": {},
                "recent_errors": [],
                "security_events": 0
            }
            
            # Read and analyze log file
            if self.log_file_path.exists():
                with open(self.log_file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        if "ERROR" in line:
                            stats["total_errors"] += 1
                            # Extract error type if possible
                            if "error_type" in line:
                                try:
                                    # Simple extraction - could be improved with proper parsing
                                    parts = line.split("error_type")
                                    if len(parts) > 1:
                                        error_type = parts[1].split('"')[2]
                                        stats["error_types"][error_type] = stats["error_types"].get(error_type, 0) + 1
                                except:
                                    pass
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get error statistics: {e}")
            return {"error": "Failed to retrieve statistics"}


# Global error handler instance
error_handler = ErrorHandler()


def handle_error(error: Union[Exception, DataManagementError], 
                context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Convenience function for error handling."""
    return error_handler.handle_error(error, context)


def log_operation(operation: str, details: Dict[str, Any], 
                 success: bool = True, user_id: Optional[str] = None):
    """Convenience function for operation logging."""
    error_handler.log_operation(operation, details, success, user_id)


def log_security_event(event_type: SecurityEventType, details: Dict[str, Any]):
    """Convenience function for security event logging."""
    error_handler._log_security_event(event_type, details)