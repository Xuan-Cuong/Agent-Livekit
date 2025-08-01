# Design Document

## Overview

Hệ thống User Data Management sẽ mở rộng agent Friday hiện tại để có khả năng nhận, lưu trữ và sử dụng dữ liệu người dùng cung cấp. Hệ thống sẽ tích hợp với kiến trúc LiveKit Agent hiện có và sử dụng knowledge base để lưu trữ thông tin.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    A[User Input] --> B[Friday Agent]
    B --> C[Data Manager]
    C --> D[Knowledge Base]
    C --> E[Data Classifier]
    C --> F[Search Engine]
    D --> G[Local Storage]
    D --> H[Encrypted Storage]
    F --> I[Query Processor]
    I --> J[Response Generator]
    J --> B
```

### Integration with Current System

Hệ thống sẽ tích hợp với:
- **LiveKit Agent Framework**: Sử dụng existing agent structure
- **Google Realtime Model**: Leverage existing LLM capabilities
- **Function Tools**: Thêm data management tools vào existing tool set
- **Prompts System**: Mở rộng AGENT_INSTRUCTION để handle data queries

## Components and Interfaces

### 1. Data Manager (`data_manager.py`)

**Responsibilities:**
- Nhận và xử lý dữ liệu từ user input
- Phân loại và validate dữ liệu
- Gọi Knowledge Base để lưu trữ
- Coordinate với Search Engine

**Key Methods:**
```python
class DataManager:
    async def store_data(self, data: str, data_type: str = None) -> bool
    async def update_data(self, identifier: str, new_data: str) -> bool
    async def delete_data(self, identifier: str) -> bool
    async def search_data(self, query: str) -> List[DataEntry]
```

### 2. Knowledge Base (`knowledge_base.py`)

**Responsibilities:**
- Lưu trữ dữ liệu với metadata
- Indexing và retrieval
- Data encryption cho thông tin nhạy cảm
- Backup và recovery

**Key Methods:**
```python
class KnowledgeBase:
    def __init__(self, storage_path: str)
    async def save_entry(self, entry: DataEntry) -> str
    async def get_entry(self, identifier: str) -> DataEntry
    async def search_entries(self, query: str, filters: dict = None) -> List[DataEntry]
    async def update_entry(self, identifier: str, entry: DataEntry) -> bool
    async def delete_entry(self, identifier: str) -> bool
```

### 3. Data Classifier (`data_classifier.py`)

**Responsibilities:**
- Tự động nhận diện loại dữ liệu
- Extract metadata từ raw data
- Categorize information

**Key Methods:**
```python
class DataClassifier:
    def classify_data(self, data: str) -> DataType
    def extract_metadata(self, data: str, data_type: DataType) -> dict
    def is_sensitive_data(self, data: str) -> bool
```

### 4. Search Engine (`search_engine.py`)

**Responsibilities:**
- Full-text search trong knowledge base
- Semantic search capabilities
- Ranking và relevance scoring

**Key Methods:**
```python
class SearchEngine:
    def __init__(self, knowledge_base: KnowledgeBase)
    async def search(self, query: str, filters: dict = None) -> List[SearchResult]
    def rank_results(self, results: List[DataEntry], query: str) -> List[SearchResult]
```

### 5. Data Tools (`data_tools.py`)

**Responsibilities:**
- Function tools để tích hợp với LiveKit Agent
- Handle user commands về data management

**Function Tools:**
```python
@function_tool()
async def store_user_data(context: RunContext, data: str) -> str

@function_tool()
async def search_user_data(context: RunContext, query: str) -> str

@function_tool()
async def update_user_data(context: RunContext, identifier: str, new_data: str) -> str

@function_tool()
async def delete_user_data(context: RunContext, identifier: str) -> str
```

## Data Models

### DataEntry
```python
@dataclass
class DataEntry:
    id: str
    content: str
    data_type: DataType
    metadata: dict
    created_at: datetime
    updated_at: datetime
    is_encrypted: bool
    tags: List[str]
```

### DataType
```python
class DataType(Enum):
    PERSONAL_INFO = "personal_info"
    DOCUMENT = "document"
    CONTACT = "contact"
    NOTE = "note"
    OTHER = "other"
```

### SearchResult
```python
@dataclass
class SearchResult:
    entry: DataEntry
    relevance_score: float
    matched_fields: List[str]
```

## Error Handling

### Data Validation Errors
- Invalid data format
- Missing required fields
- Data type mismatch

### Storage Errors
- Disk space issues
- Permission errors
- Corruption detection

### Search Errors
- Query parsing errors
- Index corruption
- Performance timeouts

### Security Errors
- Encryption/decryption failures
- Access control violations
- Data breach detection

## Testing Strategy

### Unit Tests
- Test individual components (DataManager, KnowledgeBase, etc.)
- Mock external dependencies
- Test error conditions và edge cases

### Integration Tests
- Test component interactions
- Test với LiveKit Agent framework
- Test data flow end-to-end

### Performance Tests
- Search performance với large datasets
- Memory usage optimization
- Concurrent access testing

### Security Tests
- Encryption/decryption correctness
- Access control enforcement
- Data sanitization

### User Acceptance Tests
- Test với real user scenarios
- Vietnamese language support
- Data accuracy verification

## Security Considerations

### Data Encryption
- Encrypt sensitive personal information
- Use AES-256 encryption
- Secure key management

### Access Control
- Session-based access control
- Data isolation per user session
- Audit logging

### Data Sanitization
- Input validation và sanitization
- Prevent injection attacks
- Safe data serialization

## Performance Considerations

### Indexing Strategy
- Create indexes cho frequently searched fields
- Optimize search performance
- Balance storage vs. speed

### Caching
- Cache frequently accessed data
- LRU cache implementation
- Memory management

### Scalability
- Design for growing datasets
- Efficient data structures
- Pagination for large result sets