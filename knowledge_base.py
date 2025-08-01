"""
Knowledge Base implementation for the User Data Management system.
Provides persistent storage with JSON files and encryption for sensitive data.
"""

import json
import os
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import logging

from data_models import DataEntry, DataType, SearchResult
from error_handler import (
    ErrorHandler, EncryptionError, StorageError, handle_error, 
    log_operation, SecurityEventType
)


class EncryptionManager:
    """Handles encryption and decryption of sensitive data."""
    
    def __init__(self, password: str = "default_password"):
        """
        Initialize encryption manager with password-based key derivation.
        
        Args:
            password: Password for key derivation
        """
        self.password = password.encode()
        self._fernet = None
        self._initialize_encryption()
    
    def _initialize_encryption(self):
        """Initialize Fernet encryption with derived key."""
        # Use a fixed salt for consistency (in production, use random salt per user)
        salt = b'salt_1234567890'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.password))
        self._fernet = Fernet(key)
    
    def encrypt(self, data: str) -> str:
        """
        Encrypt string data.
        
        Args:
            data: String to encrypt
            
        Returns:
            str: Base64 encoded encrypted data
            
        Raises:
            EncryptionError: If encryption fails
        """
        if not data:
            return data
        
        try:
            encrypted_data = self._fernet.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted_data).decode()
        except Exception as e:
            error_handler = ErrorHandler()
            error_handler.log_encryption_event(False, error_details=str(e))
            raise EncryptionError(f"Failed to encrypt data: {str(e)}")
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt string data.
        
        Args:
            encrypted_data: Base64 encoded encrypted data
            
        Returns:
            str: Decrypted string
            
        Raises:
            EncryptionError: If decryption fails
        """
        if not encrypted_data:
            return encrypted_data
        
        try:
            decoded_data = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted_data = self._fernet.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            error_handler = ErrorHandler()
            error_handler.log_encryption_event(False, error_details=str(e))
            raise EncryptionError(f"Failed to decrypt data: {str(e)}")


class KnowledgeBase:
    """
    File-based knowledge base with JSON storage and encryption support.
    """
    
    def __init__(self, storage_path: str = "knowledge_base", encryption_password: str = "default_password"):
        """
        Initialize knowledge base with storage path and encryption.
        
        Args:
            storage_path: Directory path for storing data files
            encryption_password: Password for encrypting sensitive data
        """
        self.storage_path = Path(storage_path)
        self.error_handler = ErrorHandler()
        
        try:
            self.storage_path.mkdir(exist_ok=True)
            
            self.data_file = self.storage_path / "entries.json"
            self.index_file = self.storage_path / "index.json"
            
            self.encryption_manager = EncryptionManager(encryption_password)
            self._entries_cache: Dict[str, DataEntry] = {}
            self._index_cache: Dict[str, List[str]] = {}
            
            # Initialize storage files
            self._initialize_storage()
            self._load_data()
            
            log_operation("knowledge_base_init", {
                "storage_path": str(storage_path),
                "entries_loaded": len(self._entries_cache),
                "index_size": len(self._index_cache)
            }, success=True)
            
        except Exception as e:
            raise StorageError(f"Failed to initialize KnowledgeBase: {str(e)}")
    
    def _initialize_storage(self):
        """Initialize storage files if they don't exist."""
        if not self.data_file.exists():
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump({}, f, ensure_ascii=False, indent=2)
        
        if not self.index_file.exists():
            with open(self.index_file, 'w', encoding='utf-8') as f:
                json.dump({}, f, ensure_ascii=False, indent=2)
    
    def _load_data(self):
        """Load data and index from storage files."""
        try:
            # Load entries
            with open(self.data_file, 'r', encoding='utf-8') as f:
                entries_data = json.load(f)
            
            self._entries_cache = {}
            for entry_id, entry_dict in entries_data.items():
                entry = DataEntry.from_dict(entry_dict)
                
                # Decrypt content if encrypted
                if entry.is_encrypted:
                    try:
                        entry.content = self.encryption_manager.decrypt(entry.content)
                    except Exception as e:
                        logging.error(f"Failed to decrypt entry {entry_id}: {e}")
                        continue
                
                self._entries_cache[entry_id] = entry
            
            # Load index
            with open(self.index_file, 'r', encoding='utf-8') as f:
                self._index_cache = json.load(f)
                
        except Exception as e:
            logging.error(f"Failed to load data: {e}")
            self._entries_cache = {}
            self._index_cache = {}
    
    def _save_data(self):
        """Save data and index to storage files."""
        try:
            # Prepare entries for saving
            entries_to_save = {}
            for entry_id, entry in self._entries_cache.items():
                entry_dict = entry.to_dict()
                
                # Encrypt content if marked as encrypted
                if entry.is_encrypted:
                    entry_dict['content'] = self.encryption_manager.encrypt(entry.content)
                
                entries_to_save[entry_id] = entry_dict
            
            # Save entries
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(entries_to_save, f, ensure_ascii=False, indent=2)
            
            # Save index
            with open(self.index_file, 'w', encoding='utf-8') as f:
                json.dump(self._index_cache, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logging.error(f"Failed to save data: {e}")
            raise
    
    def _should_encrypt_entry(self, entry: DataEntry) -> bool:
        """
        Determine if an entry should be encrypted based on its content and type.
        
        Args:
            entry: Data entry to check
            
        Returns:
            bool: True if entry should be encrypted
        """
        # Encrypt personal information by default
        if entry.data_type == DataType.PERSONAL_INFO:
            return True
        
        # Check for sensitive patterns in content (Vietnamese context)
        sensitive_patterns = [
            'số điện thoại', 'phone', 'sdt',
            'email', 'gmail', '@',
            'địa chỉ', 'address',
            'cmnd', 'cccd', 'passport',
            'ngày sinh', 'sinh năm',
            'lương', 'salary', 'thu nhập'
        ]
        
        content_lower = entry.content.lower()
        for pattern in sensitive_patterns:
            if pattern in content_lower:
                return True
        
        return False
    
    def _update_index(self, entry: DataEntry):
        """
        Update search index for an entry.
        
        Args:
            entry: Data entry to index
        """
        # Simple word-based indexing
        words = entry.content.lower().split()
        
        for word in words:
            if len(word) > 2:  # Index words longer than 2 characters
                if word not in self._index_cache:
                    self._index_cache[word] = []
                
                if entry.id not in self._index_cache[word]:
                    self._index_cache[word].append(entry.id)
        
        # Index tags
        for tag in entry.tags:
            tag_lower = tag.lower()
            if tag_lower not in self._index_cache:
                self._index_cache[tag_lower] = []
            
            if entry.id not in self._index_cache[tag_lower]:
                self._index_cache[tag_lower].append(entry.id)
        
        # Index data type
        type_key = f"type:{entry.data_type.value}"
        if type_key not in self._index_cache:
            self._index_cache[type_key] = []
        
        if entry.id not in self._index_cache[type_key]:
            self._index_cache[type_key].append(entry.id)
    
    def _remove_from_index(self, entry: DataEntry):
        """
        Remove entry from search index.
        
        Args:
            entry: Data entry to remove from index
        """
        # Remove from word index
        words = entry.content.lower().split()
        for word in words:
            if word in self._index_cache and entry.id in self._index_cache[word]:
                self._index_cache[word].remove(entry.id)
                if not self._index_cache[word]:
                    del self._index_cache[word]
        
        # Remove from tag index
        for tag in entry.tags:
            tag_lower = tag.lower()
            if tag_lower in self._index_cache and entry.id in self._index_cache[tag_lower]:
                self._index_cache[tag_lower].remove(entry.id)
                if not self._index_cache[tag_lower]:
                    del self._index_cache[tag_lower]
        
        # Remove from type index
        type_key = f"type:{entry.data_type.value}"
        if type_key in self._index_cache and entry.id in self._index_cache[type_key]:
            self._index_cache[type_key].remove(entry.id)
            if not self._index_cache[type_key]:
                del self._index_cache[type_key]
    
    async def save_entry(self, entry: DataEntry) -> str:
        """
        Save a data entry to the knowledge base.
        
        Args:
            entry: Data entry to save
            
        Returns:
            str: ID of the saved entry
            
        Raises:
            ValueError: If entry validation fails
            Exception: If save operation fails
        """
        try:
            # Validate entry
            entry.validate()
            
            # Determine if entry should be encrypted
            if self._should_encrypt_entry(entry):
                entry.is_encrypted = True
            
            # Update timestamp
            entry.updated_at = datetime.now()
            
            # Save to cache
            self._entries_cache[entry.id] = entry
            
            # Update index
            self._update_index(entry)
            
            # Persist to disk
            self._save_data()
            
            logging.info(f"Saved entry {entry.id} to knowledge base")
            return entry.id
            
        except Exception as e:
            logging.error(f"Failed to save entry: {e}")
            raise
    
    async def get_entry(self, identifier: str) -> Optional[DataEntry]:
        """
        Retrieve a data entry by ID.
        
        Args:
            identifier: Entry ID to retrieve
            
        Returns:
            DataEntry or None: Retrieved entry or None if not found
        """
        try:
            return self._entries_cache.get(identifier)
        except Exception as e:
            logging.error(f"Failed to get entry {identifier}: {e}")
            return None
    
    async def search_entries(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[DataEntry]:
        """
        Search for entries matching the query and filters.
        
        Args:
            query: Search query string
            filters: Optional filters (data_type, tags, etc.)
            
        Returns:
            List[DataEntry]: List of matching entries
        """
        try:
            matching_ids = set()
            query_words = query.lower().split()
            
            # Search in index
            for word in query_words:
                if word in self._index_cache:
                    if not matching_ids:
                        matching_ids = set(self._index_cache[word])
                    else:
                        matching_ids &= set(self._index_cache[word])
            
            # If no index matches, do full-text search
            if not matching_ids:
                for entry_id, entry in self._entries_cache.items():
                    if query.lower() in entry.content.lower():
                        matching_ids.add(entry_id)
            
            # Apply filters
            if filters:
                filtered_ids = set()
                for entry_id in matching_ids:
                    entry = self._entries_cache[entry_id]
                    
                    # Filter by data type
                    if 'data_type' in filters:
                        if entry.data_type.value != filters['data_type']:
                            continue
                    
                    # Filter by tags
                    if 'tags' in filters:
                        required_tags = filters['tags']
                        if not all(tag in entry.tags for tag in required_tags):
                            continue
                    
                    filtered_ids.add(entry_id)
                
                matching_ids = filtered_ids
            
            # Return matching entries
            return [self._entries_cache[entry_id] for entry_id in matching_ids if entry_id in self._entries_cache]
            
        except Exception as e:
            logging.error(f"Search failed: {e}")
            return []
    
    async def update_entry(self, identifier: str, entry: DataEntry) -> bool:
        """
        Update an existing entry.
        
        Args:
            identifier: ID of entry to update
            entry: New entry data
            
        Returns:
            bool: True if update successful, False if entry not found
        """
        try:
            if identifier not in self._entries_cache:
                return False
            
            # Remove old entry from index
            old_entry = self._entries_cache[identifier]
            self._remove_from_index(old_entry)
            
            # Update entry
            entry.id = identifier  # Preserve ID
            entry.updated_at = datetime.now()
            
            # Determine encryption
            if self._should_encrypt_entry(entry):
                entry.is_encrypted = True
            
            # Save updated entry
            self._entries_cache[identifier] = entry
            self._update_index(entry)
            self._save_data()
            
            logging.info(f"Updated entry {identifier}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to update entry {identifier}: {e}")
            return False
    
    async def delete_entry(self, identifier: str) -> bool:
        """
        Delete an entry from the knowledge base.
        
        Args:
            identifier: ID of entry to delete
            
        Returns:
            bool: True if deletion successful, False if entry not found
        """
        try:
            if identifier not in self._entries_cache:
                return False
            
            # Remove from index
            entry = self._entries_cache[identifier]
            self._remove_from_index(entry)
            
            # Remove from cache
            del self._entries_cache[identifier]
            
            # Persist changes
            self._save_data()
            
            logging.info(f"Deleted entry {identifier}")
            return True
            
        except Exception as e:
            logging.error(f"Failed to delete entry {identifier}: {e}")
            return False
    
    async def get_all_entries(self) -> List[DataEntry]:
        """
        Get all entries from the knowledge base.
        
        Returns:
            List[DataEntry]: List of all entries
        """
        try:
            return list(self._entries_cache.values())
        except Exception as e:
            logging.error(f"Failed to get all entries: {e}")
            return []
    
    async def rebuild_index(self):
        """
        Rebuild the search index from scratch.
        This is useful for maintenance and optimization.
        """
        try:
            # Clear existing index
            self._index_cache = {}
            
            # Rebuild index for all entries
            for entry in self._entries_cache.values():
                self._update_index(entry)
            
            # Save updated index
            self._save_data()
            
            logging.info(f"Rebuilt index with {len(self._index_cache)} terms")
            
        except Exception as e:
            logging.error(f"Failed to rebuild index: {e}")
            raise StorageError(f"Failed to rebuild index: {str(e)}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the knowledge base.
        
        Returns:
            Dict[str, Any]: Statistics including entry count, types, etc.
        """
        stats = {
            'total_entries': len(self._entries_cache),
            'encrypted_entries': sum(1 for entry in self._entries_cache.values() if entry.is_encrypted),
            'data_types': {},
            'total_words_indexed': len(self._index_cache)
        }
        
        # Count by data type
        for entry in self._entries_cache.values():
            data_type = entry.data_type.value
            stats['data_types'][data_type] = stats['data_types'].get(data_type, 0) + 1
        
        return stats