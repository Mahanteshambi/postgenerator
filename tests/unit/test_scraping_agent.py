"""Unit tests for the ScrapingAgent."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from linkedinpost.agents.scraping_agent import ScrapingAgent
from linkedinpost.core.config import Config
from linkedinpost.core.exceptions import ScrapingError


class TestScrapingAgent:
    """Test cases for ScrapingAgent."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        return Config(
            environment="test",
            debug=True,
            scraping={
                "instagram": {"rate_limit": 10, "max_retries": 1, "timeout": 5},
                "youtube": {"api_key": "test_key", "quota_limit": 100, "max_retries": 1, "timeout": 5}
            }
        )
    
    @pytest.fixture
    def mock_content_manager(self):
        """Create a mock content manager."""
        manager = Mock()
        manager.create_content_item = AsyncMock(return_value="test_content_id")
        manager.update_content_item = AsyncMock(return_value=True)
        manager.store_content_file = AsyncMock(return_value="/test/path")
        return manager
    
    @pytest.fixture
    def scraping_agent(self, config, mock_content_manager):
        """Create a ScrapingAgent instance for testing."""
        return ScrapingAgent(
            name="test_scraping_agent",
            config=config,
            content_manager=mock_content_manager
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, scraping_agent):
        """Test agent initialization."""
        assert scraping_agent.name == "test_scraping_agent"
        assert scraping_agent.agent_type == "scraping"
        assert scraping_agent.content_manager is not None
    
    @pytest.mark.asyncio
    async def test_parse_instagram_url_post(self, scraping_agent):
        """Test Instagram post URL parsing."""
        url = "https://www.instagram.com/p/ABC123/"
        result = scraping_agent._parse_instagram_url(url)
        
        assert result is not None
        assert result["type"] == "post"
        assert result["id"] == "ABC123"
    
    @pytest.mark.asyncio
    async def test_parse_instagram_url_reel(self, scraping_agent):
        """Test Instagram reel URL parsing."""
        url = "https://www.instagram.com/reel/DEF456/"
        result = scraping_agent._parse_instagram_url(url)
        
        assert result is not None
        assert result["type"] == "reel"
        assert result["id"] == "DEF456"
    
    @pytest.mark.asyncio
    async def test_parse_instagram_url_story(self, scraping_agent):
        """Test Instagram story URL parsing."""
        url = "https://www.instagram.com/stories/username/789/"
        result = scraping_agent._parse_instagram_url(url)
        
        assert result is not None
        assert result["type"] == "story"
        assert result["username"] == "username"
        assert result["id"] == "789"
    
    @pytest.mark.asyncio
    async def test_parse_invalid_instagram_url(self, scraping_agent):
        """Test invalid Instagram URL parsing."""
        url = "https://www.invalid.com/p/ABC123/"
        result = scraping_agent._parse_instagram_url(url)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_extract_youtube_video_id(self, scraping_agent):
        """Test YouTube video ID extraction."""
        url = "https://www.youtube.com/watch?v=ABC123DEF456"
        result = scraping_agent._extract_youtube_video_id(url)
        
        assert result == "ABC123DEF456"
    
    @pytest.mark.asyncio
    async def test_extract_youtube_video_id_short_url(self, scraping_agent):
        """Test YouTube short URL video ID extraction."""
        url = "https://youtu.be/ABC123DEF456"
        result = scraping_agent._extract_youtube_video_id(url)
        
        assert result == "ABC123DEF456"
    
    @pytest.mark.asyncio
    async def test_extract_invalid_youtube_url(self, scraping_agent):
        """Test invalid YouTube URL."""
        url = "https://www.invalid.com/watch?v=ABC123"
        result = scraping_agent._extract_youtube_video_id(url)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_scrape_instagram_post(self, scraping_agent):
        """Test Instagram post scraping."""
        parsed_url = {
            "type": "post",
            "id": "ABC123",
            "url": "https://www.instagram.com/p/ABC123/"
        }
        
        result = await scraping_agent._scrape_instagram_post(parsed_url)
        
        assert result is not None
        assert "title" in result
        assert "description" in result
        assert "metadata" in result
        assert result["file_extension"] == "jpg"
    
    @pytest.mark.asyncio
    async def test_scrape_instagram_reel(self, scraping_agent):
        """Test Instagram reel scraping."""
        parsed_url = {
            "type": "reel",
            "id": "DEF456",
            "url": "https://www.instagram.com/reel/DEF456/"
        }
        
        result = await scraping_agent._scrape_instagram_reel(parsed_url)
        
        assert result is not None
        assert "title" in result
        assert "description" in result
        assert "metadata" in result
        assert result["file_extension"] == "mp4"
    
    @pytest.mark.asyncio
    async def test_scrape_instagram_story(self, scraping_agent):
        """Test Instagram story scraping."""
        parsed_url = {
            "type": "story",
            "username": "testuser",
            "id": "789",
            "url": "https://www.instagram.com/stories/testuser/789/"
        }
        
        result = await scraping_agent._scrape_instagram_story(parsed_url)
        
        assert result is not None
        assert "title" in result
        assert "description" in result
        assert "metadata" in result
        assert result["metadata"]["username"] == "testuser"
    
    @pytest.mark.asyncio
    async def test_process_content_instagram(self, scraping_agent):
        """Test processing Instagram content."""
        content = {
            "source_url": "https://www.instagram.com/p/ABC123/",
            "platform": "instagram"
        }
        
        result = await scraping_agent.process_content(content)
        
        assert result is not None
        assert "content_id" in result
        assert result["platform"] == "instagram"
        assert result["type"] == "post"
        assert "scraped_data" in result
    
    @pytest.mark.asyncio
    async def test_process_content_youtube(self, scraping_agent):
        """Test processing YouTube content."""
        content = {
            "source_url": "https://www.youtube.com/watch?v=ABC123DEF456",
            "platform": "youtube"
        }
        
        # Mock the YouTube scraping method
        with patch.object(scraping_agent, '_scrape_youtube_video') as mock_scrape:
            mock_scrape.return_value = {
                "title": "Test Video",
                "description": "Test Description",
                "video_content": b"fake_video_content",
                "metadata": {"test": "data"}
            }
            
            result = await scraping_agent.process_content(content)
            
            assert result is not None
            assert "content_id" in result
            assert result["platform"] == "youtube"
            assert result["type"] == "video"
            assert "scraped_data" in result
    
    @pytest.mark.asyncio
    async def test_process_content_missing_fields(self, scraping_agent):
        """Test processing content with missing fields."""
        content = {
            "source_url": "https://www.instagram.com/p/ABC123/"
            # Missing platform
        }
        
        with pytest.raises(ScrapingError):
            await scraping_agent.process_content(content)
    
    @pytest.mark.asyncio
    async def test_process_content_unsupported_platform(self, scraping_agent):
        """Test processing content with unsupported platform."""
        content = {
            "source_url": "https://www.unsupported.com/content",
            "platform": "unsupported"
        }
        
        with pytest.raises(ScrapingError):
            await scraping_agent.process_content(content)
    
    @pytest.mark.asyncio
    async def test_get_scraping_stats(self, scraping_agent):
        """Test getting scraping statistics."""
        stats = await scraping_agent.get_scraping_stats()
        
        assert "agent_name" in stats
        assert "instagram_requests_remaining" in stats
        assert "youtube_requests_remaining" in stats
        assert "messages_processed" in stats
        assert "messages_failed" in stats
        assert stats["agent_name"] == "test_scraping_agent"
    
    @pytest.mark.asyncio
    async def test_scrape_url_public_api(self, scraping_agent):
        """Test the public scrape_url API."""
        # Mock the process_content method
        with patch.object(scraping_agent, 'process_content') as mock_process:
            mock_process.return_value = {"test": "result"}
            
            result = await scraping_agent.scrape_url(
                "https://www.instagram.com/p/ABC123/",
                "instagram"
            )
            
            assert result == {"test": "result"}
            mock_process.assert_called_once_with({
                "source_url": "https://www.instagram.com/p/ABC123/",
                "platform": "instagram"
            })


if __name__ == "__main__":
    pytest.main([__file__])
