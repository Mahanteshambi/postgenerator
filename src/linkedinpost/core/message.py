"""Message system for inter-agent communication."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class MessageType(str, Enum):
    """Types of messages that can be sent between agents."""
    
    # Content lifecycle messages
    CONTENT_READY = "content_ready"
    CONTENT_PROCESSED = "content_processed"
    POST_GENERATED = "post_generated"
    
    # Status messages
    STATUS_UPDATE = "status_update"
    PROGRESS_UPDATE = "progress_update"
    ERROR_REPORT = "error_report"
    
    # Control messages
    START_WORKFLOW = "start_workflow"
    STOP_WORKFLOW = "stop_workflow"
    PAUSE_WORKFLOW = "pause_workflow"
    RESUME_WORKFLOW = "resume_workflow"
    
    # Request/Response messages
    REQUEST = "request"
    RESPONSE = "response"
    
    # Health check messages
    HEALTH_CHECK = "health_check"
    HEALTH_RESPONSE = "health_response"


class MessagePriority(str, Enum):
    """Message priority levels."""
    
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class Message(BaseModel):
    """Message structure for inter-agent communication."""
    
    # Message identification
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: Optional[str] = Field(default=None)
    
    # Routing information
    sender: str = Field(..., description="Name of the sending agent")
    recipient: str = Field(..., description="Name of the receiving agent")
    
    # Message content
    message_type: MessageType = Field(..., description="Type of message")
    priority: MessagePriority = Field(default=MessagePriority.NORMAL)
    payload: Dict[str, Any] = Field(default_factory=dict, description="Message payload")
    
    # Metadata
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ttl: Optional[int] = Field(default=None, description="Time to live in seconds")
    retry_count: int = Field(default=0)
    max_retries: int = Field(default=3)
    
    # Status tracking
    status: str = Field(default="pending", description="Message status")
    error_message: Optional[str] = Field(default=None)
    
    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def is_expired(self) -> bool:
        """Check if the message has expired based on TTL."""
        if self.ttl is None:
            return False
        
        elapsed = (datetime.utcnow() - self.timestamp).total_seconds()
        return elapsed > self.ttl
    
    def can_retry(self) -> bool:
        """Check if the message can be retried."""
        return self.retry_count < self.max_retries
    
    def increment_retry(self) -> None:
        """Increment the retry count."""
        self.retry_count += 1
    
    def mark_as_sent(self) -> None:
        """Mark the message as sent."""
        self.status = "sent"
    
    def mark_as_delivered(self) -> None:
        """Mark the message as delivered."""
        self.status = "delivered"
    
    def mark_as_failed(self, error_message: str) -> None:
        """Mark the message as failed."""
        self.status = "failed"
        self.error_message = error_message
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return self.dict()
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create message from dictionary."""
        return cls(**data)
    
    def __str__(self) -> str:
        """String representation of the message."""
        return (
            f"Message(id={self.message_id[:8]}, "
            f"type={self.message_type}, "
            f"sender={self.sender}, "
            f"recipient={self.recipient}, "
            f"priority={self.priority})"
        )
