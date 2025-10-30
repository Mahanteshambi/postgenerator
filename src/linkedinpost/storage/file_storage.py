"""File storage implementation."""

import os
import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, BinaryIO

import aiofiles
from loguru import logger

from ..core.config import Config, get_config
from ..core.exceptions import StorageError


class FileStorage(ABC):
    """Abstract base class for file storage operations."""
    
    @abstractmethod
    async def store_file(
        self, 
        file_path: str, 
        content: bytes, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Store a file and return the storage path."""
        pass
    
    @abstractmethod
    async def get_file(self, file_path: str) -> Optional[bytes]:
        """Get file content by path."""
        pass
    
    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """Delete a file."""
        pass
    
    @abstractmethod
    async def file_exists(self, file_path: str) -> bool:
        """Check if a file exists."""
        pass
    
    @abstractmethod
    async def list_files(self, directory: str) -> List[str]:
        """List files in a directory."""
        pass


class LocalFileStorage(FileStorage):
    """Local filesystem implementation of file storage."""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self.base_path = self.config.data_dir
        
        # Create directory structure
        self._create_directories()
    
    def _create_directories(self) -> None:
        """Create necessary directories."""
        directories = [
            self.base_path / "raw" / "instagram",
            self.base_path / "raw" / "youtube",
            self.base_path / "processed" / "transcripts",
            self.base_path / "processed" / "summaries",
            self.base_path / "processed" / "insights",
            self.base_path / "outputs" / "linkedin_posts",
            self.base_path / "outputs" / "analytics",
            self.base_path / "temp"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Created directory: {directory}")
    
    def _get_full_path(self, file_path: str) -> Path:
        """Get the full path for a file."""
        return self.base_path / file_path
    
    async def store_file(
        self, 
        file_path: str, 
        content: bytes, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Store a file and return the storage path."""
        try:
            full_path = self._get_full_path(file_path)
            
            # Create parent directories if they don't exist
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file content
            async with aiofiles.open(full_path, 'wb') as f:
                await f.write(content)
            
            # Store metadata if provided
            if metadata:
                metadata_path = full_path.with_suffix(full_path.suffix + '.meta.json')
                import json
                async with aiofiles.open(metadata_path, 'w') as f:
                    await f.write(json.dumps(metadata, indent=2))
            
            logger.debug(f"Stored file: {full_path}")
            return str(full_path)
            
        except Exception as e:
            raise StorageError(f"Failed to store file {file_path}: {e}")
    
    async def get_file(self, file_path: str) -> Optional[bytes]:
        """Get file content by path."""
        try:
            full_path = self._get_full_path(file_path)
            
            if not full_path.exists():
                return None
            
            async with aiofiles.open(full_path, 'rb') as f:
                content = await f.read()
            
            return content
            
        except Exception as e:
            raise StorageError(f"Failed to get file {file_path}: {e}")
    
    async def delete_file(self, file_path: str) -> bool:
        """Delete a file."""
        try:
            full_path = self._get_full_path(file_path)
            
            if not full_path.exists():
                return False
            
            full_path.unlink()
            
            # Also delete metadata file if it exists
            metadata_path = full_path.with_suffix(full_path.suffix + '.meta.json')
            if metadata_path.exists():
                metadata_path.unlink()
            
            logger.debug(f"Deleted file: {full_path}")
            return True
            
        except Exception as e:
            raise StorageError(f"Failed to delete file {file_path}: {e}")
    
    async def file_exists(self, file_path: str) -> bool:
        """Check if a file exists."""
        try:
            full_path = self._get_full_path(file_path)
            return full_path.exists()
        except Exception as e:
            raise StorageError(f"Failed to check file existence {file_path}: {e}")
    
    async def list_files(self, directory: str) -> List[str]:
        """List files in a directory."""
        try:
            full_path = self._get_full_path(directory)
            
            if not full_path.exists():
                return []
            
            files = []
            for item in full_path.iterdir():
                if item.is_file():
                    # Return relative path from base_path
                    relative_path = item.relative_to(self.base_path)
                    files.append(str(relative_path))
            
            return files
            
        except Exception as e:
            raise StorageError(f"Failed to list files in {directory}: {e}")
    
    async def store_text_file(
        self, 
        file_path: str, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Store a text file."""
        content = text.encode('utf-8')
        return await self.store_file(file_path, content, metadata)
    
    async def get_text_file(self, file_path: str) -> Optional[str]:
        """Get text file content."""
        content = await self.get_file(file_path)
        if content is None:
            return None
        return content.decode('utf-8')
    
    async def get_file_metadata(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get file metadata."""
        try:
            full_path = self._get_full_path(file_path)
            metadata_path = full_path.with_suffix(full_path.suffix + '.meta.json')
            
            if not metadata_path.exists():
                return None
            
            async with aiofiles.open(metadata_path, 'r') as f:
                content = await f.read()
            
            import json
            return json.loads(content)
            
        except Exception as e:
            raise StorageError(f"Failed to get file metadata {file_path}: {e}")
    
    async def get_file_size(self, file_path: str) -> Optional[int]:
        """Get file size in bytes."""
        try:
            full_path = self._get_full_path(file_path)
            
            if not full_path.exists():
                return None
            
            return full_path.stat().st_size
            
        except Exception as e:
            raise StorageError(f"Failed to get file size {file_path}: {e}")
    
    async def copy_file(self, source_path: str, dest_path: str) -> str:
        """Copy a file to a new location."""
        try:
            source_full = self._get_full_path(source_path)
            dest_full = self._get_full_path(dest_path)
            
            if not source_full.exists():
                raise StorageError(f"Source file does not exist: {source_path}")
            
            # Create parent directories for destination
            dest_full.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file
            shutil.copy2(source_full, dest_full)
            
            # Copy metadata if it exists
            source_metadata = source_full.with_suffix(source_full.suffix + '.meta.json')
            if source_metadata.exists():
                dest_metadata = dest_full.with_suffix(dest_full.suffix + '.meta.json')
                shutil.copy2(source_metadata, dest_metadata)
            
            logger.debug(f"Copied file from {source_path} to {dest_path}")
            return str(dest_full)
            
        except Exception as e:
            raise StorageError(f"Failed to copy file from {source_path} to {dest_path}: {e}")
    
    async def move_file(self, source_path: str, dest_path: str) -> str:
        """Move a file to a new location."""
        try:
            source_full = self._get_full_path(source_path)
            dest_full = self._get_full_path(dest_path)
            
            if not source_full.exists():
                raise StorageError(f"Source file does not exist: {source_path}")
            
            # Create parent directories for destination
            dest_full.parent.mkdir(parents=True, exist_ok=True)
            
            # Move file
            shutil.move(str(source_full), str(dest_full))
            
            # Move metadata if it exists
            source_metadata = source_full.with_suffix(source_full.suffix + '.meta.json')
            if source_metadata.exists():
                dest_metadata = dest_full.with_suffix(dest_full.suffix + '.meta.json')
                shutil.move(str(source_metadata), str(dest_metadata))
            
            logger.debug(f"Moved file from {source_path} to {dest_path}")
            return str(dest_full)
            
        except Exception as e:
            raise StorageError(f"Failed to move file from {source_path} to {dest_path}: {e}")
    
    def get_storage_path(self, platform: str, content_type: str, filename: str) -> str:
        """Get a standardized storage path for content."""
        return f"raw/{platform}/{content_type}/{filename}"
    
    def get_processed_path(self, content_id: str, file_type: str, filename: str) -> str:
        """Get a standardized path for processed content."""
        return f"processed/{file_type}/{content_id}_{filename}"
    
    def get_output_path(self, content_id: str, output_type: str, filename: str) -> str:
        """Get a standardized path for output files."""
        return f"outputs/{output_type}/{content_id}_{filename}"
