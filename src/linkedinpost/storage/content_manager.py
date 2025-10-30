"""Content manager for orchestrating all storage operations."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

from .database import Database, SQLiteDatabase
from .file_storage import FileStorage, LocalFileStorage
from .vector_store import VectorStore, QdrantVectorStore
from ..core.config import Config, get_config
from ..core.exceptions import StorageError


class ContentManager:
    """Manages all content storage operations across different storage backends."""
    
    def __init__(
        self,
        config: Optional[Config] = None,
        database: Optional[Database] = None,
        file_storage: Optional[FileStorage] = None,
        vector_store: Optional[VectorStore] = None
    ):
        self.config = config or get_config()
        
        # Initialize storage backends
        self.database = database or SQLiteDatabase(self.config)
        self.file_storage = file_storage or LocalFileStorage(self.config)
        self.vector_store = vector_store or QdrantVectorStore(self.config)
        
        logger.info("Initialized ContentManager with all storage backends")
    
    # Content Item Operations
    
    async def create_content_item(
        self,
        source_platform: str,
        source_url: str,
        content_type: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        file_path: Optional[str] = None
    ) -> str:
        """Create a new content item."""
        try:
            content_data = {
                "source_platform": source_platform,
                "source_url": source_url,
                "content_type": content_type,
                "title": title,
                "description": description,
                "metadata": metadata or {},
                "file_path": file_path,
                "status": "pending"
            }
            
            content_id = await self.database.create_content_item(content_data)
            logger.info(f"Created content item: {content_id}")
            return content_id
            
        except Exception as e:
            raise StorageError(f"Failed to create content item: {e}")
    
    async def get_content_item(self, content_id: str) -> Optional[Dict[str, Any]]:
        """Get a content item by ID."""
        return await self.database.get_content_item(content_id)
    
    async def update_content_item(
        self, 
        content_id: str, 
        updates: Dict[str, Any]
    ) -> bool:
        """Update a content item."""
        return await self.database.update_content_item(content_id, updates)
    
    async def store_content_file(
        self,
        content_id: str,
        platform: str,
        content_type: str,
        filename: str,
        content: bytes,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Store a content file and update the content item."""
        try:
            # Generate storage path
            storage_path = self.file_storage.get_storage_path(
                platform, content_type, filename
            )
            
            # Store the file
            file_path = await self.file_storage.store_file(
                storage_path, content, metadata
            )
            
            # Update content item with file path
            await self.database.update_content_item(content_id, {
                "file_path": file_path,
                "status": "stored"
            })
            
            logger.info(f"Stored content file for {content_id}: {file_path}")
            return file_path
            
        except Exception as e:
            raise StorageError(f"Failed to store content file for {content_id}: {e}")
    
    # Processing Results Operations
    
    async def create_processing_result(
        self,
        content_id: str,
        transcript: Optional[str] = None,
        summary: Optional[str] = None,
        insights: Optional[Dict[str, Any]] = None,
        processing_type: str = "general"
    ) -> str:
        """Create a processing result."""
        try:
            # Store transcript if provided
            transcript_path = None
            if transcript:
                transcript_path = self.file_storage.get_processed_path(
                    content_id, "transcripts", "transcript.txt"
                )
                await self.file_storage.store_text_file(
                    transcript_path, transcript, 
                    {"content_id": content_id, "type": "transcript"}
                )
            
            # Store summary if provided
            summary_path = None
            if summary:
                summary_path = self.file_storage.get_processed_path(
                    content_id, "summaries", "summary.txt"
                )
                await self.file_storage.store_text_file(
                    summary_path, summary,
                    {"content_id": content_id, "type": "summary"}
                )
            
            # Store insights if provided
            insights_path = None
            if insights:
                insights_path = self.file_storage.get_processed_path(
                    content_id, "insights", "insights.json"
                )
                import json
                await self.file_storage.store_text_file(
                    insights_path, json.dumps(insights, indent=2),
                    {"content_id": content_id, "type": "insights"}
                )
            
            # Create vector embedding for search
            vector_id = None
            if transcript or summary:
                text_for_embedding = transcript or summary
                vector_id = await self.vector_store.store_text_embedding(
                    text_for_embedding,
                    {
                        "content_id": content_id,
                        "type": "content",
                        "processing_type": processing_type
                    }
                )
            
            # Create database record
            processing_data = {
                "content_id": content_id,
                "transcript": transcript_path,
                "summary": summary_path,
                "insights": insights_path,
                "vector_id": vector_id,
                "processing_type": processing_type
            }
            
            result_id = await self.database.create_processing_result(processing_data)
            
            # Update content item status
            await self.database.update_content_item(content_id, {
                "status": "processed",
                "processed_at": datetime.utcnow()
            })
            
            logger.info(f"Created processing result: {result_id}")
            return result_id
            
        except Exception as e:
            raise StorageError(f"Failed to create processing result: {e}")
    
    # LinkedIn Post Operations
    
    async def create_linkedin_post(
        self,
        content_id: str,
        post_text: str,
        hashtags: Optional[List[str]] = None,
        engagement_score: Optional[float] = None,
        quality_score: Optional[float] = None
    ) -> str:
        """Create a LinkedIn post."""
        try:
            # Store post text file
            post_path = self.file_storage.get_output_path(
                content_id, "linkedin_posts", "post.txt"
            )
            await self.file_storage.store_text_file(
                post_path, post_text,
                {
                    "content_id": content_id,
                    "type": "linkedin_post",
                    "hashtags": hashtags,
                    "engagement_score": engagement_score,
                    "quality_score": quality_score
                }
            )
            
            # Create database record
            post_data = {
                "content_id": content_id,
                "post_text": post_text,
                "hashtags": hashtags or [],
                "engagement_score": engagement_score,
                "quality_score": quality_score,
                "status": "draft"
            }
            
            post_id = await self.database.create_linkedin_post(post_data)
            logger.info(f"Created LinkedIn post: {post_id}")
            return post_id
            
        except Exception as e:
            raise StorageError(f"Failed to create LinkedIn post: {e}")
    
    async def get_linkedin_posts(self, content_id: str) -> List[Dict[str, Any]]:
        """Get LinkedIn posts for a content item."""
        return await self.database.get_linkedin_posts(content_id)
    
    # Search Operations
    
    async def search_similar_content(
        self,
        query_text: str,
        limit: int = 10,
        score_threshold: float = 0.7
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar content using vector similarity."""
        try:
            results = await self.vector_store.search_similar_text(
                query_text, limit, score_threshold
            )
            
            # Enrich results with content information
            enriched_results = []
            for vector_id, score, metadata in results:
                content_id = metadata.get("content_id")
                if content_id:
                    content_item = await self.get_content_item(content_id)
                    if content_item:
                        enriched_results.append((
                            content_id,
                            score,
                            {
                                **metadata,
                                "content": content_item
                            }
                        ))
            
            return enriched_results
            
        except Exception as e:
            raise StorageError(f"Failed to search similar content: {e}")
    
    # Workflow Operations
    
    async def create_workflow_run(
        self,
        workflow_type: str,
        input_data: Dict[str, Any]
    ) -> str:
        """Create a workflow run record."""
        try:
            workflow_data = {
                "workflow_type": workflow_type,
                "input_data": input_data,
                "status": "running"
            }
            
            run_id = await self.database.create_workflow_run(workflow_data)
            logger.info(f"Created workflow run: {run_id}")
            return run_id
            
        except Exception as e:
            raise StorageError(f"Failed to create workflow run: {e}")
    
    async def update_workflow_run(
        self,
        run_id: str,
        status: str,
        output_data: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ) -> bool:
        """Update a workflow run."""
        try:
            updates = {"status": status}
            
            if output_data:
                updates["output_data"] = output_data
            
            if error_message:
                updates["error_message"] = error_message
            
            if status in ["completed", "failed"]:
                updates["completed_at"] = datetime.utcnow()
            
            return await self.database.update_workflow_run(run_id, updates)
            
        except Exception as e:
            raise StorageError(f"Failed to update workflow run {run_id}: {e}")
    
    # Utility Operations
    
    async def get_content_items_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Get content items by status."""
        return await self.database.get_content_items_by_status(status)
    
    async def get_file_content(self, file_path: str) -> Optional[bytes]:
        """Get file content by path."""
        return await self.file_storage.get_file(file_path)
    
    async def get_text_file_content(self, file_path: str) -> Optional[str]:
        """Get text file content by path."""
        return await self.file_storage.get_text_file(file_path)
    
    async def cleanup_temp_files(self) -> int:
        """Clean up temporary files."""
        try:
            temp_files = await self.file_storage.list_files("temp")
            cleaned_count = 0
            
            for file_path in temp_files:
                if await self.file_storage.delete_file(f"temp/{file_path}"):
                    cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} temporary files")
            return cleaned_count
            
        except Exception as e:
            raise StorageError(f"Failed to cleanup temp files: {e}")
    
    async def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        try:
            # Get database stats
            pending_items = await self.get_content_items_by_status("pending")
            processed_items = await self.get_content_items_by_status("processed")
            
            # Get vector store info
            vector_info = self.vector_store.get_collection_info()
            
            return {
                "content_items": {
                    "pending": len(pending_items),
                    "processed": len(processed_items)
                },
                "vector_store": vector_info,
                "storage_paths": {
                    "data_dir": str(self.config.data_dir),
                    "logs_dir": str(self.config.logs_dir),
                    "temp_dir": str(self.config.temp_dir)
                }
            }
            
        except Exception as e:
            raise StorageError(f"Failed to get storage stats: {e}")
