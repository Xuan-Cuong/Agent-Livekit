# Design Document

## Overview

Trang web demo LiveKit Voice Agent sẽ là một ứng dụng web full-stack cho phép người dùng tương tác với Friday AI assistant qua voice interface và cung cấp admin panel để quản lý knowledge base. Hệ thống sẽ tích hợp với LiveKit infrastructure hiện có và mở rộng agent với khả năng truy xuất dữ liệu tùy chỉnh.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    subgraph "Frontend (React)"
        A[Demo Page] --> B[Voice Interface]
        A --> C[Chat Transcript]
        D[Admin Panel] --> E[Knowledge Manager]
        D --> F[Data Upload]
    end
    
    subgraph "Backend (FastAPI)"
        G[Web Server] --> H[LiveKit Integration]
        G --> I[Knowledge Base API]
        G --> J[Admin Auth]
    end
    
    subgraph "LiveKit Agent"
        K[Friday Agent] --> L[Existing Tools]
        K --> M[Knowledge Tool]
        L --> N[Weather/Email/Search]
    end
    
    subgraph "Data Layer"
        O[JSON Knowledge Base]
        P[Conversation Logs]
    end
    
    B --> H
    E --> I
    H --> K
    M --> O
    I --> O
    G --> P
```

### Component Architecture

**Frontend Components:**
- **Demo Interface**: React SPA với LiveKit client integration
- **Admin Panel**: Protected admin interface cho knowledge management
- **Voice Controls**: Microphone controls và audio visualization
- **Transcript Display**: Real-time conversation display

**Backend Services:**
- **FastAPI Web Server**: Main web server với REST APIs
- **LiveKit Room Manager**: Quản lý LiveKit rooms và connections
- **Knowledge Base Service**: CRUD operations cho custom data
- **Authentication Service**: Simple admin authentication

**Agent Extensions:**
- **Knowledge Tool**: New function tool để query custom data
- **Enhanced Agent**: Mở rộng existing Friday agent với knowledge capabilities

## Components and Interfaces

### Frontend Components

#### 1. Demo Page Component
```typescript
interface DemoPageProps {
  onConnect: () => void;
  connectionStatus: 'disconnected' | 'connecting' | 'connected';
  transcript: ConversationEntry[];
}
```

**Responsibilities:**
- Hiển thị main demo interface
- Quản lý LiveKit connection state
- Render voice controls và transcript

#### 2. Voice Interface Component
```typescript
interface VoiceInterfaceProps {
  isConnected: boolean;
  onStartTalking: () => void;
  onStopTalking: () => void;
  audioLevel: number;
}
```

**Responsibilities:**
- Voice input/output controls
- Audio level visualization
- Microphone permissions handling

#### 3. Admin Panel Component
```typescript
interface AdminPanelProps {
  knowledgeEntries: KnowledgeEntry[];
  onAddEntry: (entry: KnowledgeEntry) => void;
  onUpdateEntry: (id: string, entry: KnowledgeEntry) => void;
  onDeleteEntry: (id: string) => void;
}
```

**Responsibilities:**
- Knowledge base CRUD operations
- File upload interface
- Data validation và error handling

### Backend APIs

#### 1. LiveKit Integration API
```python
class LiveKitService:
    async def create_room(self) -> RoomInfo
    async def generate_token(self, room_name: str) -> str
    async def get_room_status(self, room_name: str) -> RoomStatus
```

**Responsibilities:**
- Tạo và quản lý LiveKit rooms
- Generate access tokens cho clients
- Monitor room status và participants

#### 2. Knowledge Base API
```python
class KnowledgeBaseAPI:
    async def get_entries(self) -> List[KnowledgeEntry]
    async def add_entry(self, entry: KnowledgeEntry) -> str
    async def update_entry(self, id: str, entry: KnowledgeEntry) -> bool
    async def delete_entry(self, id: str) -> bool
    async def search_entries(self, query: str) -> List[KnowledgeEntry]
```

**Responsibilities:**
- CRUD operations cho knowledge entries
- Search functionality
- Data validation và persistence

#### 3. Agent Integration Service
```python
class AgentService:
    async def start_agent_session(self, room_name: str) -> None
    async def update_knowledge_base(self) -> None
    async def get_conversation_history(self, room_name: str) -> List[Message]
```

**Responsibilities:**
- Start/stop agent sessions
- Update agent knowledge base
- Retrieve conversation logs

## Data Models

### Knowledge Entry Model
```python
class KnowledgeEntry(BaseModel):
    id: str
    question: str
    answer: str
    category: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime
    is_active: bool
```

### Conversation Entry Model
```python
class ConversationEntry(BaseModel):
    id: str
    room_name: str
    speaker: str  # 'user' | 'agent'
    message: str
    timestamp: datetime
    audio_duration: Optional[float]
```

### Room Info Model
```python
class RoomInfo(BaseModel):
    room_name: str
    status: str
    participant_count: int
    created_at: datetime
    agent_connected: bool
```

## Error Handling

### Frontend Error Handling
- **Connection Errors**: Retry mechanism với exponential backoff
- **Audio Errors**: Fallback to text input nếu microphone không available
- **API Errors**: User-friendly error messages với retry options

### Backend Error Handling
- **LiveKit Errors**: Graceful degradation và error logging
- **Knowledge Base Errors**: Data validation với detailed error messages
- **Agent Errors**: Error recovery và notification system

### Agent Error Handling
- **Tool Execution Errors**: Fallback responses và error logging
- **Knowledge Query Errors**: Default responses khi không tìm thấy data
- **Connection Errors**: Automatic reconnection attempts

## Testing Strategy

### Unit Tests
- **Frontend Components**: React Testing Library cho UI components
- **Backend Services**: Pytest cho API endpoints và business logic
- **Agent Tools**: Test function tools với mock data

### Integration Tests
- **LiveKit Integration**: Test room creation và agent connection
- **Knowledge Base Flow**: Test full CRUD operations
- **Voice Interaction**: Test end-to-end voice conversation flow

### E2E Tests
- **Demo Flow**: User connects và có conversation với agent
- **Admin Flow**: Admin adds knowledge và agent sử dụng trong conversation
- **Error Scenarios**: Test error handling và recovery

## Security Considerations

### Authentication
- **Admin Panel**: Simple password-based authentication
- **API Security**: Rate limiting và input validation
- **LiveKit Security**: Token-based access với expiration

### Data Protection
- **Knowledge Base**: Input sanitization và XSS protection
- **Conversation Logs**: Optional encryption cho sensitive data
- **File Uploads**: File type validation và size limits

## Performance Considerations

### Frontend Optimization
- **Code Splitting**: Lazy load admin panel
- **Audio Optimization**: Efficient audio streaming và buffering
- **State Management**: Optimized React state updates

### Backend Optimization
- **Caching**: Cache knowledge base queries
- **Connection Pooling**: Efficient database connections
- **Async Processing**: Non-blocking I/O operations

### Agent Performance
- **Knowledge Search**: Efficient search algorithms
- **Memory Management**: Optimize agent memory usage
- **Response Time**: Fast tool execution và response generation