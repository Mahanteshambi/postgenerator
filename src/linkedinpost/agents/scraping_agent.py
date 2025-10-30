"""Data scraping agent for Instagram and YouTube content."""

import asyncio
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse, parse_qs

import aiohttp
import yt_dlp
from bs4 import BeautifulSoup
from loguru import logger

from ..core.base_agent import BaseAgent
from ..core.config import Config, get_config
from ..core.exceptions import ScrapingError
from ..core.message import Message, MessageType, MessagePriority
from ..storage.content_manager import ContentManager
from ..utils.rate_limiter import RateLimiter


class ScrapingAgent(BaseAgent):
    """Agent responsible for scraping content from social media platforms."""
    
    def __init__(
        self,
        name: str = "scraping_agent",
        config: Optional[Config] = None,
        content_manager: Optional[ContentManager] = None
    ):
        super().__init__(name, "scraping", config)
        self.content_manager = content_manager or ContentManager(self.config)
        
        # Rate limiters for different platforms
        self.instagram_limiter = RateLimiter(
            requests_per_hour=self.config.scraping.instagram["rate_limit"]
        )
        self.youtube_limiter = RateLimiter(
            requests_per_hour=100  # Conservative limit for YouTube
        )
        
        # Register message handlers
        self.register_message_handler(
            MessageType.CONTENT_READY, 
            self._handle_content_ready
        )
        
        logger.info(f"Initialized ScrapingAgent: {self.name}")
    
    async def on_start(self) -> None:
        """Initialize scraping agent."""
        logger.info(f"Starting ScrapingAgent: {self.name}")
    
    async def on_stop(self) -> None:
        """Cleanup scraping agent."""
        logger.info(f"Stopping ScrapingAgent: {self.name}")
    
    async def process_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Process scraping request."""
        try:
            source_url = content.get("source_url")
            platform = content.get("platform")
            
            if not source_url or not platform:
                raise ScrapingError("Missing required fields: source_url and platform")
            
            # Determine scraping method based on platform
            if platform.lower() == "instagram":
                result = await self._scrape_instagram(source_url, content)
            elif platform.lower() == "youtube":
                result = await self._scrape_youtube(source_url, content)
            else:
                raise ScrapingError(f"Unsupported platform: {platform}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing content in ScrapingAgent: {e}")
            raise ScrapingError(f"Failed to process content: {e}")
    
    async def _scrape_instagram(self, url: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape Instagram content."""
        try:
            await self.instagram_limiter.acquire()
            
            # Parse Instagram URL
            parsed_url = self._parse_instagram_url(url)
            if not parsed_url:
                raise ScrapingError(f"Invalid Instagram URL: {url}")
            
            # Create content item
            content_id = await self.content_manager.create_content_item(
                source_platform="instagram",
                source_url=url,
                content_type=parsed_url["type"],
                title=parsed_url.get("title"),
                metadata={
                    "instagram_id": parsed_url["id"],
                    "content_type": parsed_url["type"],
                    "scraped_at": datetime.utcnow().isoformat()
                }
            )
            
            # Scrape content based on type
            if parsed_url["type"] == "post":
                scraped_data = await self._scrape_instagram_post(parsed_url)
            elif parsed_url["type"] == "reel":
                scraped_data = await self._scrape_instagram_reel(parsed_url)
            elif parsed_url["type"] == "story":
                scraped_data = await self._scrape_instagram_story(parsed_url)
            else:
                raise ScrapingError(f"Unsupported Instagram content type: {parsed_url['type']}")
            
            # Store scraped content
            if scraped_data.get("media_content"):
                file_path = await self.content_manager.store_content_file(
                    content_id=content_id,
                    platform="instagram",
                    content_type=parsed_url["type"],
                    filename=f"{parsed_url['id']}.{scraped_data['file_extension']}",
                    content=scraped_data["media_content"],
                    metadata=scraped_data.get("metadata", {})
                )
                
                # Update content item with file path
                await self.content_manager.update_content_item(content_id, {
                    "file_path": file_path,
                    "title": scraped_data.get("title"),
                    "description": scraped_data.get("description"),
                    "metadata": {
                        **scraped_data.get("metadata", {}),
                        "file_path": file_path
                    }
                })
            
            # Send content ready message
            await self._send_content_ready_message(content_id, scraped_data)
            
            return {
                "content_id": content_id,
                "platform": "instagram",
                "type": parsed_url["type"],
                "scraped_data": scraped_data
            }
            
        except Exception as e:
            logger.error(f"Error scraping Instagram content: {e}")
            raise ScrapingError(f"Failed to scrape Instagram content: {e}")
    
    async def _scrape_youtube(self, url: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape YouTube content."""
        try:
            await self.youtube_limiter.acquire()
            
            # Parse YouTube URL
            video_id = self._extract_youtube_video_id(url)
            if not video_id:
                raise ScrapingError(f"Invalid YouTube URL: {url}")
            
            # Create content item
            content_id = await self.content_manager.create_content_item(
                source_platform="youtube",
                source_url=url,
                content_type="video",
                metadata={
                    "youtube_video_id": video_id,
                    "scraped_at": datetime.utcnow().isoformat()
                }
            )
            
            # Scrape video data
            scraped_data = await self._scrape_youtube_video(video_id, url)
            
            # Store video file if available
            if scraped_data.get("video_content"):
                file_path = await self.content_manager.store_content_file(
                    content_id=content_id,
                    platform="youtube",
                    content_type="video",
                    filename=f"{video_id}.mp4",
                    content=scraped_data["video_content"],
                    metadata=scraped_data.get("metadata", {})
                )
                
                # Update content item
                await self.content_manager.update_content_item(content_id, {
                    "file_path": file_path,
                    "title": scraped_data.get("title"),
                    "description": scraped_data.get("description"),
                    "metadata": {
                        **scraped_data.get("metadata", {}),
                        "file_path": file_path
                    }
                })
            
            # Send content ready message
            await self._send_content_ready_message(content_id, scraped_data)
            
            return {
                "content_id": content_id,
                "platform": "youtube",
                "type": "video",
                "scraped_data": scraped_data
            }
            
        except Exception as e:
            logger.error(f"Error scraping YouTube content: {e}")
            raise ScrapingError(f"Failed to scrape YouTube content: {e}")
    
    def _parse_instagram_url(self, url: str) -> Optional[Dict[str, Any]]:
        """Parse Instagram URL to extract content information."""
        patterns = {
            "post": r"instagram\.com/p/([^/]+)/?",
            "reel": r"instagram\.com/reel/([^/]+)/?",
            "story": r"instagram\.com/stories/([^/]+)/([^/]+)/?",
            "tv": r"instagram\.com/tv/([^/]+)/?"
        }
        
        for content_type, pattern in patterns.items():
            match = re.search(pattern, url)
            if match:
                if content_type == "story":
                    return {
                        "type": content_type,
                        "username": match.group(1),
                        "id": match.group(2),
                        "url": url
                    }
                else:
                    return {
                        "type": content_type,
                        "id": match.group(1),
                        "url": url
                    }
        
        return None
    
    def _extract_youtube_video_id(self, url: str) -> Optional[str]:
        """Extract YouTube video ID from URL."""
        patterns = [
            r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([^&\n?#]+)",
            r"youtube\.com/v/([^&\n?#]+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    async def _scrape_instagram_post(self, parsed_url: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape Instagram post content."""
        # This is a simplified implementation
        # In a real implementation, you would use Instagram's API or web scraping
        return {
            "title": f"Instagram Post {parsed_url['id']}",
            "description": "Instagram post content",
            "metadata": {
                "likes": 0,
                "comments": 0,
                "hashtags": [],
                "mentions": []
            },
            "media_content": None,  # Would contain actual media data
            "file_extension": "jpg"
        }
    
    async def _scrape_instagram_reel(self, parsed_url: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape Instagram reel content."""
        # This is a simplified implementation
        return {
            "title": f"Instagram Reel {parsed_url['id']}",
            "description": "Instagram reel content",
            "metadata": {
                "likes": 0,
                "comments": 0,
                "views": 0,
                "hashtags": [],
                "mentions": []
            },
            "media_content": None,  # Would contain actual video data
            "file_extension": "mp4"
        }
    
    async def _scrape_instagram_story(self, parsed_url: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape Instagram story content."""
        # This is a simplified implementation
        return {
            "title": f"Instagram Story from {parsed_url['username']}",
            "description": "Instagram story content",
            "metadata": {
                "username": parsed_url["username"],
                "views": 0,
                "hashtags": [],
                "mentions": []
            },
            "media_content": None,  # Would contain actual media data
            "file_extension": "jpg"
        }
    
    async def _scrape_youtube_video(self, video_id: str, url: str) -> Dict[str, Any]:
        """Scrape YouTube video content using yt-dlp."""
        try:
            ydl_opts = {
                'format': 'best[height<=720]',  # Limit quality to reduce file size
                'outtmpl': f'{self.config.temp_dir}/%(id)s.%(ext)s',
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract video info
                info = ydl.extract_info(url, download=False)
                
                # Download video if requested
                video_content = None
                if info.get('url'):
                    async with aiohttp.ClientSession() as session:
                        async with session.get(info['url']) as response:
                            if response.status == 200:
                                video_content = await response.read()
                
                return {
                    "title": info.get('title', ''),
                    "description": info.get('description', ''),
                    "duration": info.get('duration', 0),
                    "view_count": info.get('view_count', 0),
                    "like_count": info.get('like_count', 0),
                    "comment_count": info.get('comment_count', 0),
                    "upload_date": info.get('upload_date', ''),
                    "channel": info.get('uploader', ''),
                    "video_content": video_content,
                    "metadata": {
                        "video_id": video_id,
                        "duration": info.get('duration', 0),
                        "view_count": info.get('view_count', 0),
                        "like_count": info.get('like_count', 0),
                        "comment_count": info.get('comment_count', 0),
                        "upload_date": info.get('upload_date', ''),
                        "channel": info.get('uploader', ''),
                        "tags": info.get('tags', []),
                        "categories": info.get('categories', [])
                    }
                }
                
        except Exception as e:
            logger.error(f"Error scraping YouTube video {video_id}: {e}")
            raise ScrapingError(f"Failed to scrape YouTube video: {e}")
    
    async def _send_content_ready_message(
        self, 
        content_id: str, 
        scraped_data: Dict[str, Any]
    ) -> None:
        """Send content ready message to processing agent."""
        try:
            message = Message(
                sender=self.name,
                recipient="processing_agent",
                message_type=MessageType.CONTENT_READY,
                priority=MessagePriority.NORMAL,
                payload={
                    "content_id": content_id,
                    "scraped_data": scraped_data,
                    "ready_for_processing": True
                }
            )
            
            await self.send_message(message)
            logger.info(f"Sent content ready message for {content_id}")
            
        except Exception as e:
            logger.error(f"Error sending content ready message: {e}")
    
    async def _handle_content_ready(self, message: Message) -> None:
        """Handle content ready messages (for coordination)."""
        logger.info(f"Received content ready message: {message.payload}")
    
    # Public API methods for testing
    
    async def scrape_url(self, url: str, platform: str) -> Dict[str, Any]:
        """Public method to scrape a URL (for testing)."""
        content = {
            "source_url": url,
            "platform": platform
        }
        return await self.process_content(content)
    
    async def get_scraping_stats(self) -> Dict[str, Any]:
        """Get scraping statistics."""
        return {
            "agent_name": self.name,
            "instagram_requests_remaining": self.instagram_limiter.requests_remaining,
            "youtube_requests_remaining": self.youtube_limiter.requests_remaining,
            "messages_processed": self._messages_processed,
            "messages_failed": self._messages_failed
        }
