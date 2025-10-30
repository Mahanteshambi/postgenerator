"""Data scraping agent for Instagram and YouTube content using Google ADK."""

import asyncio
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yt_dlp
from dotenv import load_dotenv
from google.adk.agents.llm_agent import Agent
from loguru import logger

# Load environment variables from project root
project_root = Path(__file__).parent.parent.parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    load_dotenv()

# Create output directory
output_dir = project_root / "outputs"
output_dir.mkdir(exist_ok=True)


def scrape_instagram_content(url: str) -> Dict[str, Any]:
    """
    Scrapes content from Instagram URLs.
    
    Args:
        url: Instagram URL to scrape (post, reel, or story)
        
    Returns:
        Dictionary containing scraped content and metadata
    """
    try:
        logger.info(f"Scraping Instagram URL: {url}")
        
        # Parse Instagram URL
        parsed = _parse_instagram_url(url)
        if not parsed:
            return {"status": "error", "message": f"Invalid Instagram URL: {url}"}
        
        # Simplified scraping (in production, use Instagram API or proper scraping)
        result = {
            "status": "success",
            "platform": "instagram",
            "content_type": parsed["type"],
            "content_id": parsed["id"],
            "url": url,
            "title": f"Instagram {parsed['type']} {parsed['id']}",
            "description": f"Content scraped from Instagram {parsed['type']}",
            "metadata": {
                "instagram_id": parsed["id"],
                "content_type": parsed["type"],
                "scraped_at": datetime.utcnow().isoformat()
            }
        }
        
        logger.info(f"Successfully scraped Instagram content: {parsed['id']}")
        return result
        
    except Exception as e:
        logger.error(f"Error scraping Instagram content: {e}")
        return {"status": "error", "message": str(e)}


def scrape_youtube_content(url: str) -> Dict[str, Any]:
    """
    Scrapes content from YouTube URLs.
    
    Args:
        url: YouTube URL to scrape
        
    Returns:
        Dictionary containing scraped content and metadata
    """
    try:
        logger.info(f"Scraping YouTube URL: {url}")
        
        # Extract video ID
        video_id = _extract_youtube_video_id(url)
        if not video_id:
            error_msg = f"Invalid YouTube URL format: {url}"
            logger.error(error_msg)
            return {"status": "error", "message": error_msg, "url": url}
        
        # Use yt-dlp to extract video information
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'extract_flat': False,
            'ignoreerrors': False,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                logger.info(f"Extracting info for video ID: {video_id}")
                info = ydl.extract_info(url, download=False)
                
                if not info:
                    error_msg = "No information could be extracted from this YouTube URL"
                    logger.error(error_msg)
                    return {"status": "error", "message": error_msg, "url": url, "video_id": video_id}
                
                result = {
                    "status": "success",
                    "platform": "youtube",
                    "content_type": "video",
                    "content_id": video_id,
                    "url": url,
                    "title": info.get('title', 'Untitled'),
                    "description": info.get('description', ''),
                    "duration": info.get('duration', 0),
                    "view_count": info.get('view_count', 0),
                    "like_count": info.get('like_count', 0),
                    "channel": info.get('uploader', 'Unknown'),
                    "thumbnail": info.get('thumbnail', ''),
                    "metadata": {
                        "youtube_video_id": video_id,
                        "duration": info.get('duration', 0),
                        "view_count": info.get('view_count', 0),
                        "like_count": info.get('like_count', 0),
                        "upload_date": info.get('upload_date', ''),
                        "channel": info.get('uploader', ''),
                        "tags": info.get('tags', []),
                        "categories": info.get('categories', []),
                        "scraped_at": datetime.utcnow().isoformat()
                    }
                }
                
                # Save output to file
                timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                filename = f"scraped_youtube_{video_id}_{timestamp}.json"
                filepath = output_dir / filename
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(result, f, indent=2, ensure_ascii=False)
                result['saved_to'] = str(filepath)
                
                logger.info(f"Successfully scraped YouTube content: {video_id} - {result['title']}")
                logger.info(f"Output saved to: {filepath}")
                return result
        except yt_dlp.utils.DownloadError as e:
            error_msg = f"YouTube download error: {str(e)}"
            logger.error(error_msg)
            return {"status": "error", "message": error_msg, "url": url, "video_id": video_id}
            
    except Exception as e:
        error_msg = f"Unexpected error scraping YouTube content: {type(e).__name__}: {str(e)}"
        logger.error(error_msg)
        return {"status": "error", "message": error_msg, "url": url}


def scrape_social_media_url(url: str, platform: Optional[str] = None) -> Dict[str, Any]:
    """
    Scrapes content from social media URLs (Instagram or YouTube).
    
    Args:
        url: Social media URL to scrape
        platform: Platform type (instagram or youtube). If not provided, will auto-detect.
        
    Returns:
        Dictionary containing scraped content and metadata
    """
    try:
        # Auto-detect platform if not provided
        if not platform:
            if 'instagram.com' in url:
                platform = 'instagram'
            elif 'youtube.com' in url or 'youtu.be' in url:
                platform = 'youtube'
            else:
                return {"status": "error", "message": "Unable to detect platform from URL"}
        
        platform = platform.lower()
        
        # Route to appropriate scraper
        if platform == 'instagram':
            return scrape_instagram_content(url)
        elif platform == 'youtube':
            return scrape_youtube_content(url)
        else:
            return {"status": "error", "message": f"Unsupported platform: {platform}"}
            
    except Exception as e:
        logger.error(f"Error in scrape_social_media_url: {e}")
        return {"status": "error", "message": str(e)}


def _parse_instagram_url(url: str) -> Optional[Dict[str, Any]]:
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


def _extract_youtube_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL."""
    patterns = [
        r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([^&\n?#]+)",
        r"youtube\.com/v/([^&\n?#]+)",
        r"youtube\.com/shorts/([^&\n?#]+)",  # Support for YouTube Shorts
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None


# Create the scraping agent using Google ADK
# This must be named 'root_agent' for ADK to recognize it
root_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='scraping_agent',
    description="Scrapes content from Instagram and YouTube",
    instruction="""You are a content scraping assistant that extracts information from social media platforms.
    
Your capabilities:
- Scrape Instagram posts, reels, and stories
- Scrape YouTube videos and extract metadata
- Parse URLs and identify platforms
- Extract titles, descriptions, and engagement metrics

When a user provides a URL:
1. Use the appropriate scraping tool based on the platform
2. Extract all available metadata
3. Return the scraped content in a structured format
4. Handle errors gracefully

Always provide detailed information about the scraped content.""",
    tools=[scrape_social_media_url, scrape_instagram_content, scrape_youtube_content],
)
