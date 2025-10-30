"""Database storage implementation."""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    create_engine, Column, String, Text, DateTime, Integer, Float, 
    Boolean, JSON, ForeignKey, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON

from ..core.config import Config, get_config
from ..core.exceptions import StorageError

Base = declarative_base()


class ContentItem(Base):
    """Content items table."""
    __tablename__ = "content_items"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    source_platform = Column(String(50), nullable=False)
    source_url = Column(Text, nullable=False)
    content_type = Column(String(50), nullable=False)  # video, image, text
    title = Column(Text)
    description = Column(Text)
    metadata = Column(JSON)
    file_path = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    
    # Relationships
    processing_results = relationship("ProcessingResult", back_populates="content_item")
    linkedin_posts = relationship("LinkedInPost", back_populates="content_item")
    
    # Indexes
    __table_args__ = (
        Index('idx_content_platform', 'source_platform'),
        Index('idx_content_status', 'status'),
        Index('idx_content_created', 'created_at'),
    )


class ProcessingResult(Base):
    """Processing results table."""
    __tablename__ = "processing_results"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    content_id = Column(String, ForeignKey("content_items.id"), nullable=False)
    transcript = Column(Text)
    summary = Column(Text)
    insights = Column(JSON)
    vector_id = Column(String)  # Reference to vector store
    processing_type = Column(String(50))  # whisper, analysis, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    content_item = relationship("ContentItem", back_populates="processing_results")


class LinkedInPost(Base):
    """Generated LinkedIn posts table."""
    __tablename__ = "linkedin_posts"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    content_id = Column(String, ForeignKey("content_items.id"), nullable=False)
    post_text = Column(Text, nullable=False)
    hashtags = Column(JSON)  # List of hashtags
    engagement_score = Column(Float)
    quality_score = Column(Float)
    status = Column(String(50), default="draft")  # draft, published, archived
    created_at = Column(DateTime, default=datetime.utcnow)
    published_at = Column(DateTime)
    
    # Relationships
    content_item = relationship("ContentItem", back_populates="linkedin_posts")
    
    # Indexes
    __table_args__ = (
        Index('idx_post_status', 'status'),
        Index('idx_post_engagement', 'engagement_score'),
        Index('idx_post_created', 'created_at'),
    )


class WorkflowRun(Base):
    """Workflow execution tracking."""
    __tablename__ = "workflow_runs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_type = Column(String(50), nullable=False)
    status = Column(String(50), default="running")  # running, completed, failed
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Indexes
    __table_args__ = (
        Index('idx_workflow_status', 'status'),
        Index('idx_workflow_type', 'workflow_type'),
        Index('idx_workflow_started', 'started_at'),
    )


class Database(ABC):
    """Abstract base class for database operations."""
    
    @abstractmethod
    async def create_content_item(self, data: Dict[str, Any]) -> str:
        """Create a new content item."""
        pass
    
    @abstractmethod
    async def get_content_item(self, content_id: str) -> Optional[Dict[str, Any]]:
        """Get a content item by ID."""
        pass
    
    @abstractmethod
    async def update_content_item(self, content_id: str, data: Dict[str, Any]) -> bool:
        """Update a content item."""
        pass
    
    @abstractmethod
    async def create_processing_result(self, data: Dict[str, Any]) -> str:
        """Create a processing result."""
        pass
    
    @abstractmethod
    async def create_linkedin_post(self, data: Dict[str, Any]) -> str:
        """Create a LinkedIn post."""
        pass
    
    @abstractmethod
    async def get_linkedin_posts(self, content_id: str) -> List[Dict[str, Any]]:
        """Get LinkedIn posts for a content item."""
        pass


class SQLiteDatabase(Database):
    """SQLite implementation of database operations."""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self.db_config = self.config.database
        
        # Create engine
        self.engine = create_engine(
            self.db_config.url,
            echo=self.db_config.echo,
            pool_size=self.db_config.pool_size,
            max_overflow=self.db_config.max_overflow
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # Create tables
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get a database session."""
        return self.SessionLocal()
    
    async def create_content_item(self, data: Dict[str, Any]) -> str:
        """Create a new content item."""
        try:
            with self.get_session() as session:
                content_item = ContentItem(**data)
                session.add(content_item)
                session.commit()
                return content_item.id
        except Exception as e:
            raise StorageError(f"Failed to create content item: {e}")
    
    async def get_content_item(self, content_id: str) -> Optional[Dict[str, Any]]:
        """Get a content item by ID."""
        try:
            with self.get_session() as session:
                content_item = session.query(ContentItem).filter(
                    ContentItem.id == content_id
                ).first()
                
                if not content_item:
                    return None
                
                return {
                    "id": content_item.id,
                    "source_platform": content_item.source_platform,
                    "source_url": content_item.source_url,
                    "content_type": content_item.content_type,
                    "title": content_item.title,
                    "description": content_item.description,
                    "metadata": content_item.metadata,
                    "file_path": content_item.file_path,
                    "created_at": content_item.created_at,
                    "processed_at": content_item.processed_at,
                    "status": content_item.status
                }
        except Exception as e:
            raise StorageError(f"Failed to get content item {content_id}: {e}")
    
    async def update_content_item(self, content_id: str, data: Dict[str, Any]) -> bool:
        """Update a content item."""
        try:
            with self.get_session() as session:
                content_item = session.query(ContentItem).filter(
                    ContentItem.id == content_id
                ).first()
                
                if not content_item:
                    return False
                
                for key, value in data.items():
                    if hasattr(content_item, key):
                        setattr(content_item, key, value)
                
                session.commit()
                return True
        except Exception as e:
            raise StorageError(f"Failed to update content item {content_id}: {e}")
    
    async def create_processing_result(self, data: Dict[str, Any]) -> str:
        """Create a processing result."""
        try:
            with self.get_session() as session:
                processing_result = ProcessingResult(**data)
                session.add(processing_result)
                session.commit()
                return processing_result.id
        except Exception as e:
            raise StorageError(f"Failed to create processing result: {e}")
    
    async def create_linkedin_post(self, data: Dict[str, Any]) -> str:
        """Create a LinkedIn post."""
        try:
            with self.get_session() as session:
                linkedin_post = LinkedInPost(**data)
                session.add(linkedin_post)
                session.commit()
                return linkedin_post.id
        except Exception as e:
            raise StorageError(f"Failed to create LinkedIn post: {e}")
    
    async def get_linkedin_posts(self, content_id: str) -> List[Dict[str, Any]]:
        """Get LinkedIn posts for a content item."""
        try:
            with self.get_session() as session:
                posts = session.query(LinkedInPost).filter(
                    LinkedInPost.content_id == content_id
                ).all()
                
                return [
                    {
                        "id": post.id,
                        "content_id": post.content_id,
                        "post_text": post.post_text,
                        "hashtags": post.hashtags,
                        "engagement_score": post.engagement_score,
                        "quality_score": post.quality_score,
                        "status": post.status,
                        "created_at": post.created_at,
                        "published_at": post.published_at
                    }
                    for post in posts
                ]
        except Exception as e:
            raise StorageError(f"Failed to get LinkedIn posts for {content_id}: {e}")
    
    async def get_content_items_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Get content items by status."""
        try:
            with self.get_session() as session:
                items = session.query(ContentItem).filter(
                    ContentItem.status == status
                ).all()
                
                return [
                    {
                        "id": item.id,
                        "source_platform": item.source_platform,
                        "source_url": item.source_url,
                        "content_type": item.content_type,
                        "title": item.title,
                        "status": item.status,
                        "created_at": item.created_at
                    }
                    for item in items
                ]
        except Exception as e:
            raise StorageError(f"Failed to get content items by status {status}: {e}")
    
    async def create_workflow_run(self, data: Dict[str, Any]) -> str:
        """Create a workflow run record."""
        try:
            with self.get_session() as session:
                workflow_run = WorkflowRun(**data)
                session.add(workflow_run)
                session.commit()
                return workflow_run.id
        except Exception as e:
            raise StorageError(f"Failed to create workflow run: {e}")
    
    async def update_workflow_run(self, run_id: str, data: Dict[str, Any]) -> bool:
        """Update a workflow run."""
        try:
            with self.get_session() as session:
                workflow_run = session.query(WorkflowRun).filter(
                    WorkflowRun.id == run_id
                ).first()
                
                if not workflow_run:
                    return False
                
                for key, value in data.items():
                    if hasattr(workflow_run, key):
                        setattr(workflow_run, key, value)
                
                session.commit()
                return True
        except Exception as e:
            raise StorageError(f"Failed to update workflow run {run_id}: {e}")
