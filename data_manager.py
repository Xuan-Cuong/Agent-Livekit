"""
Data Manager for coordinating user data management operations.
Provides high-level interface for storing, searching, updating, and deleting user data.
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

from data_models import DataEntry, DataType, SearchResult, create_data_entry, validate_data_content
from knowledge_base import KnowledgeBase
from data_classifier import DataClassifier
from search_engine import SearchEngine
from error_handler import (
    ErrorHandler, DataManagementError, ValidationError, StorageError, 
    SearchError, handle_error, log_operation, SecurityEventType
)


class DataManager:
    """
    High-level coordinator for user data management operations.
    Integrates KnowledgeBase, DataClassifier, and SearchEngine components.
    """
    
    def __init__(self, storage_path: str = "user_data", encryption_password: str = "default_password"):
        """
        Initialize DataManager with required components.
        
        Args:
            storage_path: Directory path for data storage
            encryption_password: Password for encrypting sensitive data
        """
        self.storage_path = storage_path
        self.encryption_password = encryption_password
        
        # Initialize error handler
        self.error_handler = ErrorHandler()
        
        try:
            # Initialize components
            self.knowledge_base = KnowledgeBase(storage_path, encryption_password)
            self.classifier = DataClassifier()
            self.search_engine = SearchEngine(self.knowledge_base)
            
            # Setup logging
            self.logger = self.error_handler.logger
            
            log_operation("data_manager_init", {
                "storage_path": storage_path,
                "components_initialized": ["knowledge_base", "classifier", "search_engine"]
            }, success=True)
            
            self.logger.info(f"DataManager initialized with storage path: {storage_path}")
            
        except Exception as e:
            error_response = handle_error(StorageError(f"Failed to initialize DataManager: {str(e)}"))
            self.logger.error(f"DataManager initialization failed: {error_response}")
            raise
    
    async def store_data(self, data: str, data_type: Optional[str] = None, 
                        tags: Optional[List[str]] = None, 
                        metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Store user data with automatic classification and validation.
        
        Args:
            data: Text data to store
            data_type: Optional explicit data type (will auto-classify if not provided)
            tags: Optional list of tags for categorization
            metadata: Optional additional metadata
            
        Returns:
            Dict[str, Any]: Result containing entry_id, classification info, and status
        """
        operation_context = {
            "operation": "store_data",
            "data_length": len(data) if data else 0,
            "data_type": data_type,
            "has_tags": bool(tags),
            "has_metadata": bool(metadata)
        }
        
        try:
            # Validate input data
            if not data or not data.strip():
                raise ValidationError("Data content cannot be empty")
            
            validate_data_content(data)
            
            # Auto-classify data type if not provided
            if data_type:
                try:
                    classified_type = DataType(data_type)
                except ValueError:
                    self.logger.warning(f"Invalid data_type '{data_type}', using auto-classification")
                    classified_type = self.classifier.classify_data(data)
            else:
                classified_type = self.classifier.classify_data(data)
            
            # Extract metadata from content
            extracted_metadata = self.classifier.extract_metadata(data, classified_type)
            
            # Merge provided metadata with extracted metadata
            final_metadata = extracted_metadata.copy()
            if metadata:
                final_metadata.update(metadata)
            
            # Add classification confidence
            confidence = self.classifier.get_classification_confidence(data, classified_type)
            final_metadata['classification_confidence'] = confidence
            
            # Create data entry
            entry = create_data_entry(
                content=data,
                data_type=classified_type,
                tags=tags or [],
                metadata=final_metadata
            )
            
            # Save to knowledge base
            entry_id = await self.knowledge_base.save_entry(entry)
            
            # Log successful operation
            log_operation("store_data", {
                **operation_context,
                "entry_id": entry_id,
                "classified_type": classified_type.value,
                "is_encrypted": entry.is_encrypted,
                "confidence": confidence
            }, success=True)
            
            # Log security event for sensitive data
            if entry.is_encrypted:
                self.error_handler._log_security_event(SecurityEventType.DATA_ACCESS, {
                    "entry_id": entry_id,
                    "operation": "store_encrypted_data",
                    "data_type": classified_type.value
                })
            
            # Prepare result
            result = {
                'success': True,
                'entry_id': entry_id,
                'data_type': classified_type.value,
                'classification_confidence': confidence,
                'is_encrypted': entry.is_encrypted,
                'tags': entry.tags,
                'created_at': entry.created_at.isoformat(),
                'message': f'Dữ liệu đã được lưu trữ thành công với ID: {entry_id}'
            }
            
            self.logger.info(f"Successfully stored data entry {entry_id} of type {classified_type.value}")
            return result
            
        except ValidationError as e:
            log_operation("store_data", operation_context, success=False)
            return handle_error(e, operation_context)
        except Exception as e:
            log_operation("store_data", operation_context, success=False)
            storage_error = StorageError(f"Failed to store data: {str(e)}")
            return handle_error(storage_error, operation_context)
    
    async def search_data(self, query: str, filters: Optional[Dict[str, Any]] = None, 
                         limit: Optional[int] = 10) -> Dict[str, Any]:
        """
        Search for data entries with formatted results.
        
        Args:
            query: Search query string
            filters: Optional filters (data_type, tags, date_range, etc.)
            limit: Maximum number of results to return
            
        Returns:
            Dict[str, Any]: Formatted search results with metadata
        """
        operation_context = {
            "operation": "search_data",
            "query_length": len(query) if query else 0,
            "has_filters": bool(filters),
            "limit": limit
        }
        
        try:
            if not query or not query.strip():
                raise ValidationError("Search query cannot be empty")
            
            # Perform search
            search_results = await self.search_engine.search(query, filters)
            
            # Apply limit
            if limit and len(search_results) > limit:
                search_results = search_results[:limit]
            
            # Log data access for each result
            for result in search_results:
                self.error_handler.log_data_access(result.entry.id, "search_access")
            
            # Format results
            formatted_results = []
            for result in search_results:
                entry = result.entry
                formatted_result = {
                    'entry_id': entry.id,
                    'content': entry.content,
                    'data_type': entry.data_type.value,
                    'relevance_score': round(result.relevance_score, 3),
                    'matched_fields': result.matched_fields,
                    'tags': entry.tags,
                    'created_at': entry.created_at.isoformat(),
                    'updated_at': entry.updated_at.isoformat(),
                    'is_encrypted': entry.is_encrypted
                }
                
                # Include relevant metadata
                if entry.metadata:
                    # Filter out internal metadata for user display
                    display_metadata = {
                        k: v for k, v in entry.metadata.items()
                        if not k.startswith('_') and k not in ['extracted_at', 'data_length']
                    }
                    if display_metadata:
                        formatted_result['metadata'] = display_metadata
                
                formatted_results.append(formatted_result)
            
            # Log successful operation
            log_operation("search_data", {
                **operation_context,
                "results_count": len(formatted_results),
                "filters_applied": filters or {}
            }, success=True)
            
            # Prepare response
            response = {
                'success': True,
                'query': query,
                'total_results': len(formatted_results),
                'results': formatted_results,
                'filters_applied': filters or {},
                'message': f'Tìm thấy {len(formatted_results)} kết quả cho truy vấn: "{query}"'
            }
            
            if not formatted_results:
                response['message'] = f'Không tìm thấy kết quả nào cho truy vấn: "{query}"'
            
            self.logger.info(f"Search for '{query}' returned {len(formatted_results)} results")
            return response
            
        except ValidationError as e:
            log_operation("search_data", operation_context, success=False)
            return handle_error(e, operation_context)
        except Exception as e:
            log_operation("search_data", operation_context, success=False)
            search_error = SearchError(f"Search failed: {str(e)}")
            return handle_error(search_error, operation_context)
    
    async def update_data(self, identifier: str, new_data: str, 
                         new_tags: Optional[List[str]] = None,
                         new_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Update existing data entry with validation.
        
        Args:
            identifier: ID of the entry to update
            new_data: New content for the entry
            new_tags: Optional new tags (will replace existing tags)
            new_metadata: Optional new metadata (will merge with existing)
            
        Returns:
            Dict[str, Any]: Update result with status and updated entry info
        """
        operation_context = {
            "operation": "update_data",
            "identifier": identifier,
            "new_data_length": len(new_data) if new_data else 0,
            "has_new_tags": bool(new_tags),
            "has_new_metadata": bool(new_metadata)
        }
        
        try:
            if not identifier:
                raise ValidationError("Entry identifier cannot be empty")
            
            if not new_data or not new_data.strip():
                raise ValidationError("New data content cannot be empty")
            
            validate_data_content(new_data)
            
            # Check if entry exists
            existing_entry = await self.knowledge_base.get_entry(identifier)
            if not existing_entry:
                raise ValidationError(f"Entry with ID '{identifier}' not found")
            
            # Re-classify the new data
            new_data_type = self.classifier.classify_data(new_data)
            
            # Extract new metadata
            extracted_metadata = self.classifier.extract_metadata(new_data, new_data_type)
            
            # Merge metadata
            final_metadata = existing_entry.metadata.copy()
            final_metadata.update(extracted_metadata)
            if new_metadata:
                final_metadata.update(new_metadata)
            
            # Add classification confidence
            confidence = self.classifier.get_classification_confidence(new_data, new_data_type)
            final_metadata['classification_confidence'] = confidence
            final_metadata['last_updated'] = datetime.now().isoformat()
            
            # Create updated entry
            updated_entry = DataEntry(
                id=identifier,
                content=new_data,
                data_type=new_data_type,
                metadata=final_metadata,
                created_at=existing_entry.created_at,
                updated_at=datetime.now(),
                is_encrypted=existing_entry.is_encrypted,  # Preserve encryption status
                tags=new_tags if new_tags is not None else existing_entry.tags
            )
            
            # Update in knowledge base
            success = await self.knowledge_base.update_entry(identifier, updated_entry)
            
            if not success:
                raise StorageError(f"Failed to update entry '{identifier}' in knowledge base")
            
            # Log data modification
            changes = {
                "content_changed": new_data != existing_entry.content,
                "data_type_changed": new_data_type != existing_entry.data_type,
                "tags_changed": new_tags is not None and new_tags != existing_entry.tags,
                "metadata_changed": bool(new_metadata)
            }
            
            self.error_handler.log_data_modification(identifier, "update", changes)
            
            # Log successful operation
            log_operation("update_data", {
                **operation_context,
                "old_data_type": existing_entry.data_type.value,
                "new_data_type": new_data_type.value,
                "changes": changes
            }, success=True)
            
            # Prepare result
            result = {
                'success': True,
                'entry_id': identifier,
                'data_type': new_data_type.value,
                'classification_confidence': confidence,
                'tags': updated_entry.tags,
                'updated_at': updated_entry.updated_at.isoformat(),
                'message': f'Dữ liệu với ID {identifier} đã được cập nhật thành công'
            }
            
            self.logger.info(f"Successfully updated data entry {identifier}")
            return result
            
        except ValidationError as e:
            log_operation("update_data", operation_context, success=False)
            return handle_error(e, operation_context)
        except Exception as e:
            log_operation("update_data", operation_context, success=False)
            storage_error = StorageError(f"Failed to update data: {str(e)}")
            return handle_error(storage_error, operation_context)
    
    async def delete_data(self, identifier: str) -> Dict[str, Any]:
        """
        Delete data entry with validation.
        
        Args:
            identifier: ID of the entry to delete
            
        Returns:
            Dict[str, Any]: Deletion result with status
        """
        operation_context = {
            "operation": "delete_data",
            "identifier": identifier
        }
        
        try:
            if not identifier:
                raise ValidationError("Entry identifier cannot be empty")
            
            # Check if entry exists
            existing_entry = await self.knowledge_base.get_entry(identifier)
            if not existing_entry:
                raise ValidationError(f"Entry with ID '{identifier}' not found")
            
            # Log data deletion security event
            self.error_handler._log_security_event(SecurityEventType.DATA_DELETION, {
                "entry_id": identifier,
                "data_type": existing_entry.data_type.value,
                "was_encrypted": existing_entry.is_encrypted
            })
            
            # Delete from knowledge base
            success = await self.knowledge_base.delete_entry(identifier)
            
            if not success:
                raise StorageError(f"Failed to delete entry '{identifier}' from knowledge base")
            
            # Log successful operation
            log_operation("delete_data", {
                **operation_context,
                "data_type": existing_entry.data_type.value,
                "was_encrypted": existing_entry.is_encrypted
            }, success=True)
            
            # Prepare result
            result = {
                'success': True,
                'entry_id': identifier,
                'deleted_at': datetime.now().isoformat(),
                'message': f'Dữ liệu với ID {identifier} đã được xóa thành công'
            }
            
            self.logger.info(f"Successfully deleted data entry {identifier}")
            return result
            
        except ValidationError as e:
            log_operation("delete_data", operation_context, success=False)
            return handle_error(e, operation_context)
        except Exception as e:
            log_operation("delete_data", operation_context, success=False)
            storage_error = StorageError(f"Failed to delete data: {str(e)}")
            return handle_error(storage_error, operation_context)
    
    async def get_data_by_id(self, identifier: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific data entry by ID.
        
        Args:
            identifier: ID of the entry to retrieve
            
        Returns:
            Dict[str, Any] or None: Entry data or None if not found
        """
        try:
            entry = await self.knowledge_base.get_entry(identifier)
            if not entry:
                return None
            
            return {
                'entry_id': entry.id,
                'content': entry.content,
                'data_type': entry.data_type.value,
                'tags': entry.tags,
                'metadata': entry.metadata,
                'created_at': entry.created_at.isoformat(),
                'updated_at': entry.updated_at.isoformat(),
                'is_encrypted': entry.is_encrypted
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get entry {identifier}: {e}")
            return None
    
    async def get_data_by_type(self, data_type: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get all entries of a specific data type.
        
        Args:
            data_type: Type of data to retrieve
            limit: Optional limit on number of results
            
        Returns:
            List[Dict[str, Any]]: List of entries of the specified type
        """
        try:
            # Convert string to DataType enum
            try:
                type_enum = DataType(data_type)
            except ValueError:
                raise DataManagerError(f"Invalid data type: {data_type}")
            
            entries = await self.search_engine.search_by_type(type_enum, limit)
            
            return [
                {
                    'entry_id': entry.id,
                    'content': entry.content,
                    'data_type': entry.data_type.value,
                    'tags': entry.tags,
                    'created_at': entry.created_at.isoformat(),
                    'updated_at': entry.updated_at.isoformat(),
                    'is_encrypted': entry.is_encrypted
                }
                for entry in entries
            ]
            
        except Exception as e:
            self.logger.error(f"Failed to get entries by type {data_type}: {e}")
            return []
    
    async def get_data_by_tags(self, tags: List[str], match_all: bool = True) -> List[Dict[str, Any]]:
        """
        Get entries that match specified tags.
        
        Args:
            tags: List of tags to search for
            match_all: If True, entry must have all tags; if False, any tag matches
            
        Returns:
            List[Dict[str, Any]]: List of entries matching the tag criteria
        """
        try:
            entries = await self.search_engine.search_by_tags(tags, match_all)
            
            return [
                {
                    'entry_id': entry.id,
                    'content': entry.content,
                    'data_type': entry.data_type.value,
                    'tags': entry.tags,
                    'created_at': entry.created_at.isoformat(),
                    'updated_at': entry.updated_at.isoformat(),
                    'is_encrypted': entry.is_encrypted
                }
                for entry in entries
            ]
            
        except Exception as e:
            self.logger.error(f"Failed to get entries by tags {tags}: {e}")
            return []
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the data management system.
        
        Returns:
            Dict[str, Any]: System statistics
        """
        try:
            kb_stats = self.knowledge_base.get_stats()
            
            return {
                'total_entries': kb_stats['total_entries'],
                'encrypted_entries': kb_stats['encrypted_entries'],
                'data_types': kb_stats['data_types'],
                'total_words_indexed': kb_stats['total_words_indexed'],
                'storage_path': self.storage_path,
                'system_status': 'operational'
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get statistics: {e}")
            return {
                'system_status': 'error',
                'error': str(e)
            }
    
    async def backup_data(self, backup_path: str) -> Dict[str, Any]:
        """
        Create a backup of all data.
        
        Args:
            backup_path: Path where backup should be created
            
        Returns:
            Dict[str, Any]: Backup operation result
        """
        try:
            import shutil
            import os
            from pathlib import Path
            
            backup_dir = Path(backup_path)
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy knowledge base files
            source_dir = Path(self.storage_path)
            if source_dir.exists():
                shutil.copytree(source_dir, backup_dir / "knowledge_base", dirs_exist_ok=True)
            
            # Create backup metadata
            backup_metadata = {
                'backup_created_at': datetime.now().isoformat(),
                'source_path': self.storage_path,
                'statistics': self.get_statistics()
            }
            
            import json
            with open(backup_dir / "backup_metadata.json", 'w', encoding='utf-8') as f:
                json.dump(backup_metadata, f, ensure_ascii=False, indent=2)
            
            return {
                'success': True,
                'backup_path': str(backup_dir),
                'backup_created_at': backup_metadata['backup_created_at'],
                'message': f'Backup created successfully at {backup_dir}'
            }
            
        except Exception as e:
            error_msg = f"Backup failed: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'message': 'Backup operation failed'
            }