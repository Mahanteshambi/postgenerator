"""Vector storage implementation using Qdrant."""

import uuid
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer

from ..core.config import Config, get_config
from ..core.exceptions import StorageError


class VectorStore(ABC):
    """Abstract base class for vector storage."""
    
    @abstractmethod
    async def store_embedding(
        self, 
        vector: List[float], 
        metadata: Dict[str, Any],
        point_id: Optional[str] = None
    ) -> str:
        """Store a vector embedding with metadata."""
        pass
    
    @abstractmethod
    async def search_similar(
        self, 
        query_vector: List[float], 
        limit: int = 10,
        score_threshold: float = 0.0
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar vectors."""
        pass
    
    @abstractmethod
    async def get_embedding(self, point_id: str) -> Optional[Tuple[List[float], Dict[str, Any]]]:
        """Get an embedding by ID."""
        pass
    
    @abstractmethod
    async def delete_embedding(self, point_id: str) -> bool:
        """Delete an embedding by ID."""
        pass
    
    @abstractmethod
    async def create_collection(self, collection_name: str, vector_size: int) -> bool:
        """Create a new collection."""
        pass
    
    @abstractmethod
    async def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection."""
        pass


class QdrantVectorStore(VectorStore):
    """Qdrant implementation of vector storage."""
    
    def __init__(self, config: Optional[Config] = None):
        self.config = config or get_config()
        self.qdrant_config = self.config.qdrant
        
        # Initialize Qdrant client
        self.client = QdrantClient(
            host=self.qdrant_config.host,
            port=self.qdrant_config.port
        )
        
        # Initialize sentence transformer for text embeddings
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Ensure collection exists
        self._ensure_collection_exists()
    
    def _ensure_collection_exists(self) -> None:
        """Ensure the collection exists, create if it doesn't."""
        try:
            collections = self.client.get_collections()
            collection_names = [col.name for col in collections.collections]
            
            if self.qdrant_config.collection_name not in collection_names:
                self.create_collection(
                    self.qdrant_config.collection_name,
                    self.qdrant_config.vector_size
                )
        except Exception as e:
            raise StorageError(f"Failed to ensure collection exists: {e}")
    
    async def create_collection(self, collection_name: str, vector_size: int) -> bool:
        """Create a new collection."""
        try:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE
                )
            )
            return True
        except Exception as e:
            raise StorageError(f"Failed to create collection {collection_name}: {e}")
    
    async def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection."""
        try:
            self.client.delete_collection(collection_name)
            return True
        except Exception as e:
            raise StorageError(f"Failed to delete collection {collection_name}: {e}")
    
    async def store_embedding(
        self, 
        vector: List[float], 
        metadata: Dict[str, Any],
        point_id: Optional[str] = None
    ) -> str:
        """Store a vector embedding with metadata."""
        try:
            if point_id is None:
                point_id = str(uuid.uuid4())
            
            point = PointStruct(
                id=point_id,
                vector=vector,
                payload=metadata
            )
            
            self.client.upsert(
                collection_name=self.qdrant_config.collection_name,
                points=[point]
            )
            
            return point_id
        except Exception as e:
            raise StorageError(f"Failed to store embedding: {e}")
    
    async def search_similar(
        self, 
        query_vector: List[float], 
        limit: int = 10,
        score_threshold: float = 0.0
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar vectors."""
        try:
            search_result = self.client.search(
                collection_name=self.qdrant_config.collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold
            )
            
            results = []
            for point in search_result:
                results.append((
                    point.id,
                    point.score,
                    point.payload
                ))
            
            return results
        except Exception as e:
            raise StorageError(f"Failed to search similar vectors: {e}")
    
    async def get_embedding(self, point_id: str) -> Optional[Tuple[List[float], Dict[str, Any]]]:
        """Get an embedding by ID."""
        try:
            points = self.client.retrieve(
                collection_name=self.qdrant_config.collection_name,
                ids=[point_id]
            )
            
            if not points:
                return None
            
            point = points[0]
            return point.vector, point.payload
        except Exception as e:
            raise StorageError(f"Failed to get embedding {point_id}: {e}")
    
    async def delete_embedding(self, point_id: str) -> bool:
        """Delete an embedding by ID."""
        try:
            self.client.delete(
                collection_name=self.qdrant_config.collection_name,
                points_selector=models.PointIdsList(points=[point_id])
            )
            return True
        except Exception as e:
            raise StorageError(f"Failed to delete embedding {point_id}: {e}")
    
    def encode_text(self, text: str) -> List[float]:
        """Encode text to vector using sentence transformer."""
        try:
            embedding = self.embedder.encode(text)
            return embedding.tolist()
        except Exception as e:
            raise StorageError(f"Failed to encode text: {e}")
    
    async def store_text_embedding(
        self, 
        text: str, 
        metadata: Dict[str, Any],
        point_id: Optional[str] = None
    ) -> str:
        """Store text as embedding."""
        vector = self.encode_text(text)
        return await self.store_embedding(vector, metadata, point_id)
    
    async def search_similar_text(
        self, 
        query_text: str, 
        limit: int = 10,
        score_threshold: float = 0.0
    ) -> List[Tuple[str, float, Dict[str, Any]]]:
        """Search for similar text."""
        query_vector = self.encode_text(query_text)
        return await self.search_similar(query_vector, limit, score_threshold)
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection."""
        try:
            collection_info = self.client.get_collection(
                self.qdrant_config.collection_name
            )
            return {
                "name": collection_info.config.params.vectors.size,
                "vector_size": collection_info.config.params.vectors.size,
                "distance": collection_info.config.params.vectors.distance,
                "points_count": collection_info.points_count,
                "status": collection_info.status
            }
        except Exception as e:
            raise StorageError(f"Failed to get collection info: {e}")
