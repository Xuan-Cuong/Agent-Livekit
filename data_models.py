"""
Core data models for the User Data Management system.
Provides data structures and validation for storing and managing user data.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
import json
import uuid


class DataType(Enum):
    """Enumeration of supported data types for classification."""
    PERSONAL_INFO = "personal_info"
    DOCUMENT = "document"
    CONTACT = "contact"
    NOTE = "note"
    OTHER = "other"


@dataclass
class DataEntry:
    """
    Core data structure for storing user information.
    
    Attributes:
        id: Unique identifier for the entry
        content: The actual data content
        data_type: Classification of the data type
        metadata: Additional information about the data
        created_at: Timestamp when entry was created
        updated_at: Timestamp when entry was last modified
        is_encrypted: Whether the content is encrypted
        tags: List of tags for categorization
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content: str = ""
    data_type: DataType = DataType.OTHER
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    is_encrypted: bool = False
    tags: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate data after initialization."""
        self.validate()
    
    def validate(self) -> bool:
        """
        Validate the data entry for required fields and data integrity.
        
        Returns:
            bool: True if validation passes
            
        Raises:
            ValueError: If validation fails
        """
        if not self.content or not self.content.strip():
            raise ValueError("Content cannot be empty")
        
        if not isinstance(self.data_type, DataType):
            raise ValueError("data_type must be a valid DataType enum")
        
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary")
        
        if not isinstance(self.tags, list):
            raise ValueError("tags must be a list")
        
        # Validate tags are strings
        for tag in self.tags:
            if not isinstance(tag, str):
                raise ValueError("All tags must be strings")
        
        # Validate timestamps
        if not isinstance(self.created_at, datetime):
            raise ValueError("created_at must be a datetime object")
        
        if not isinstance(self.updated_at, datetime):
            raise ValueError("updated_at must be a datetime object")
        
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the data entry to a dictionary for serialization.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the data entry
        """
        return {
            "id": self.id,
            "content": self.content,
            "data_type": self.data_type.value,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_encrypted": self.is_encrypted,
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DataEntry':
        """
        Create a DataEntry from a dictionary.
        
        Args:
            data: Dictionary containing entry data
            
        Returns:
            DataEntry: New instance created from dictionary
        """
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            content=data.get("content", ""),
            data_type=DataType(data.get("data_type", DataType.OTHER.value)),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data.get("created_at", datetime.now().isoformat())),
            updated_at=datetime.fromisoformat(data.get("updated_at", datetime.now().isoformat())),
            is_encrypted=data.get("is_encrypted", False),
            tags=data.get("tags", [])
        )
    
    def update_content(self, new_content: str) -> None:
        """
        Update the content and refresh the updated_at timestamp.
        
        Args:
            new_content: New content to set
        """
        if not new_content or not new_content.strip():
            raise ValueError("New content cannot be empty")
        
        self.content = new_content
        self.updated_at = datetime.now()
    
    def add_tag(self, tag: str) -> None:
        """
        Add a tag to the entry if it doesn't already exist.
        
        Args:
            tag: Tag to add
        """
        if not isinstance(tag, str):
            raise ValueError("Tag must be a string")
        
        if tag not in self.tags:
            self.tags.append(tag)
            self.updated_at = datetime.now()
    
    def remove_tag(self, tag: str) -> bool:
        """
        Remove a tag from the entry.
        
        Args:
            tag: Tag to remove
            
        Returns:
            bool: True if tag was removed, False if not found
        """
        if tag in self.tags:
            self.tags.remove(tag)
            self.updated_at = datetime.now()
            return True
        return False


@dataclass
class SearchResult:
    """
    Represents a search result with relevance scoring.
    
    Attributes:
        entry: The data entry that matched the search
        relevance_score: Score indicating how well the entry matches the query (0.0 to 1.0)
        matched_fields: List of fields that contained matches
    """
    entry: DataEntry
    relevance_score: float = 0.0
    matched_fields: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate search result after initialization."""
        self.validate()
    
    def validate(self) -> bool:
        """
        Validate the search result data.
        
        Returns:
            bool: True if validation passes
            
        Raises:
            ValueError: If validation fails
        """
        if not isinstance(self.entry, DataEntry):
            raise ValueError("entry must be a DataEntry instance")
        
        if not isinstance(self.relevance_score, (int, float)):
            raise ValueError("relevance_score must be a number")
        
        if not 0.0 <= self.relevance_score <= 1.0:
            raise ValueError("relevance_score must be between 0.0 and 1.0")
        
        if not isinstance(self.matched_fields, list):
            raise ValueError("matched_fields must be a list")
        
        # Validate matched fields are strings
        for field_name in self.matched_fields:
            if not isinstance(field_name, str):
                raise ValueError("All matched_fields must be strings")
        
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the search result to a dictionary for serialization.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the search result
        """
        return {
            "entry": self.entry.to_dict(),
            "relevance_score": self.relevance_score,
            "matched_fields": self.matched_fields
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SearchResult':
        """
        Create a SearchResult from a dictionary.
        
        Args:
            data: Dictionary containing search result data
            
        Returns:
            SearchResult: New instance created from dictionary
        """
        return cls(
            entry=DataEntry.from_dict(data.get("entry", {})),
            relevance_score=data.get("relevance_score", 0.0),
            matched_fields=data.get("matched_fields", [])
        )


# Utility functions for data validation and processing

def validate_data_content(content: str) -> bool:
    """
    Validate that content is suitable for storage.
    
    Args:
        content: Content to validate
        
    Returns:
        bool: True if content is valid
        
    Raises:
        ValueError: If content is invalid
    """
    if not isinstance(content, str):
        raise ValueError("Content must be a string")
    
    if not content.strip():
        raise ValueError("Content cannot be empty or only whitespace")
    
    # Check for reasonable length limits
    if len(content) > 1000000:  # 1MB limit
        raise ValueError("Content exceeds maximum length limit")
    
    return True


def create_data_entry(content: str, data_type: DataType = DataType.OTHER, 
                     tags: Optional[List[str]] = None, 
                     metadata: Optional[Dict[str, Any]] = None) -> DataEntry:
    """
    Factory function to create a validated DataEntry.
    
    Args:
        content: The data content
        data_type: Type classification for the data
        tags: Optional list of tags
        metadata: Optional metadata dictionary
        
    Returns:
        DataEntry: New validated data entry
    """
    validate_data_content(content)
    
    return DataEntry(
        content=content,
        data_type=data_type,
        tags=tags or [],
        metadata=metadata or {}
    )