"""Unit tests for the GenerationAgent."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from linkedinpost.agents.generation_agent import GenerationAgent
from linkedinpost.core.config import Config
from linkedinpost.core.exceptions import GenerationError


class TestGenerationAgent:
    """Test cases for GenerationAgent."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        return Config(
            environment="test",
            debug=True,
            generation={
                "max_post_length": 1000,
                "min_engagement_score": 0.5,
                "variations_count": 2,
                "include_hashtags": True,
                "max_hashtags": 3
            },
            processing={
                "llm": {"provider": "openai", "model": "gpt-3.5-turbo", "temperature": 0.7, "max_tokens": 500}
            }
        )
    
    @pytest.fixture
    def mock_content_manager(self):
        """Create a mock content manager."""
        manager = Mock()
        manager.get_content_item = AsyncMock(return_value={
            "id": "test_content_id",
            "source_platform": "youtube",
            "content_type": "video",
            "title": "Test Video",
            "description": "Test Description"
        })
        manager.create_linkedin_post = AsyncMock(return_value="test_post_id")
        manager.get_text_file_content = AsyncMock(return_value="Test content")
        return manager
    
    @pytest.fixture
    def generation_agent(self, config, mock_content_manager):
        """Create a GenerationAgent instance for testing."""
        return GenerationAgent(
            name="test_generation_agent",
            config=config,
            content_manager=mock_content_manager
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, generation_agent):
        """Test agent initialization."""
        assert generation_agent.name == "test_generation_agent"
        assert generation_agent.agent_type == "generation"
        assert generation_agent.content_manager is not None
        assert generation_agent.text_processor is not None
        assert len(generation_agent.post_templates) > 0
        assert len(generation_agent.hashtag_suggestions) > 0
    
    def test_load_post_templates(self, generation_agent):
        """Test post template loading."""
        templates = generation_agent.post_templates
        
        assert "story" in templates
        assert "tutorial" in templates
        assert "advice" in templates
        assert "news" in templates
        assert "question" in templates
        assert "general" in templates
        
        # Check that each template type has templates
        for template_type, template_list in templates.items():
            assert len(template_list) > 0
            assert all(isinstance(template, str) for template in template_list)
    
    def test_load_hashtag_suggestions(self, generation_agent):
        """Test hashtag suggestions loading."""
        hashtags = generation_agent.hashtag_suggestions
        
        assert "business" in hashtags
        assert "technology" in hashtags
        assert "marketing" in hashtags
        assert "career" in hashtags
        assert "productivity" in hashtags
        assert "general" in hashtags
        
        # Check that each category has hashtags
        for category, hashtag_list in hashtags.items():
            assert len(hashtag_list) > 0
            assert all(hashtag.startswith('#') for hashtag in hashtag_list)
    
    def test_determine_content_type(self, generation_agent):
        """Test content type determination."""
        # Test with insights
        content_item = {"title": "Test", "description": "Test description"}
        processing_results = {
            "insights": {"content_type": "tutorial"}
        }
        
        result = generation_agent._determine_content_type(content_item, processing_results)
        assert result == "tutorial"
        
        # Test fallback to text analysis
        processing_results = {
            "transcript": "This is a tutorial on how to do something step by step"
        }
        
        result = generation_agent._determine_content_type(content_item, processing_results)
        assert result == "tutorial"
    
    def test_prepare_content_data(self, generation_agent):
        """Test content data preparation."""
        content_item = {
            "title": "Test Title",
            "description": "Test Description"
        }
        processing_results = {
            "summary": "Test Summary",
            "transcript": "Test Transcript",
            "insights": {
                "key_themes": ["theme1", "theme2"],
                "sentiment_summary": "positive",
                "engagement_potential": "high"
            }
        }
        
        result = generation_agent._prepare_content_data(content_item, processing_results)
        
        assert "title" in result
        assert "description" in result
        assert "full_content" in result
        assert "summary" in result
        assert "transcript" in result
        assert "key_themes" in result
        assert "sentiment" in result
        assert "engagement_potential" in result
        assert result["title"] == "Test Title"
        assert result["key_themes"] == ["theme1", "theme2"]
    
    def test_select_template(self, generation_agent):
        """Test template selection."""
        # Test with valid content type
        template = generation_agent._select_template("story", 0)
        assert template is not None
        assert isinstance(template, str)
        
        # Test with invalid content type (should fallback to general)
        template = generation_agent._select_template("invalid", 0)
        assert template is not None
        assert isinstance(template, str)
    
    def test_generate_hook(self, generation_agent):
        """Test hook generation."""
        content_data = {
            "content_type": "video",
            "platform": "youtube"
        }
        
        hook = generation_agent._generate_hook(content_data)
        
        assert hook is not None
        assert isinstance(hook, str)
        assert len(hook) > 0
    
    def test_generate_content_section(self, generation_agent):
        """Test content section generation."""
        content_data = {
            "summary": "This is a test summary that should be used for the content section.",
            "description": "This is a test description."
        }
        
        content = generation_agent._generate_content_section(content_data)
        
        assert content is not None
        assert isinstance(content, str)
        assert len(content) > 0
    
    def test_generate_insight(self, generation_agent):
        """Test insight generation."""
        content_data = {
            "key_themes": ["technology", "innovation"]
        }
        
        insight = generation_agent._generate_insight(content_data)
        
        assert insight is not None
        assert isinstance(insight, str)
        assert len(insight) > 0
    
    def test_generate_cta(self, generation_agent):
        """Test call-to-action generation."""
        content_data = {}
        
        cta = generation_agent._generate_cta(content_data)
        
        assert cta is not None
        assert isinstance(cta, str)
        assert len(cta) > 0
        assert '?' in cta or '!' in cta  # Should be engaging
    
    def test_generate_hashtags(self, generation_agent):
        """Test hashtag generation."""
        content_data = {
            "platform": "youtube",
            "key_themes": ["technology", "innovation"]
        }
        
        hashtags = generation_agent._generate_hashtags(content_data, "tutorial")
        
        assert hashtags is not None
        assert isinstance(hashtags, list)
        assert len(hashtags) <= generation_agent.config.generation.max_hashtags
        assert all(hashtag.startswith('#') for hashtag in hashtags)
    
    def test_calculate_engagement_score(self, generation_agent):
        """Test engagement score calculation."""
        post_text = "This is a test post with a question? What do you think? 💡"
        content_data = {"engagement_potential": "high"}
        
        score = generation_agent._calculate_engagement_score(post_text, content_data)
        
        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0
    
    def test_calculate_quality_score(self, generation_agent):
        """Test quality score calculation."""
        post_text = "This is a well-written test post with good content and structure."
        content_data = {}
        
        score = generation_agent._calculate_quality_score(post_text, content_data)
        
        assert isinstance(score, float)
        assert 0.0 <= score <= 1.0
    
    def test_generate_fallback_post(self, generation_agent):
        """Test fallback post generation."""
        content_data = {
            "title": "Test Title",
            "summary": "Test summary content"
        }
        
        post = generation_agent._generate_fallback_post(content_data)
        
        assert post is not None
        assert isinstance(post, str)
        assert len(post) > 0
        assert "Test Title" in post
    
    @pytest.mark.asyncio
    async def test_process_content(self, generation_agent):
        """Test processing content for post generation."""
        content = {"content_id": "test_content_id"}
        
        # Mock the processing results
        with patch.object(generation_agent, '_get_processing_results') as mock_get_results:
            mock_get_results.return_value = {
                "transcript": "Test transcript",
                "summary": "Test summary",
                "insights": {"content_type": "story"}
            }
            
            # Mock the post generation
            with patch.object(generation_agent, '_generate_linkedin_posts') as mock_generate:
                mock_generate.return_value = [
                    {
                        "text": "Test post 1",
                        "hashtags": ["#test", "#example"],
                        "engagement_score": 0.8,
                        "quality_score": 0.7
                    },
                    {
                        "text": "Test post 2",
                        "hashtags": ["#test", "#example"],
                        "engagement_score": 0.9,
                        "quality_score": 0.8
                    }
                ]
                
                result = await generation_agent.process_content(content)
                
                assert result is not None
                assert "content_id" in result
                assert "post_ids" in result
                assert "posts" in result
                assert result["content_id"] == "test_content_id"
                assert len(result["posts"]) == 2
    
    @pytest.mark.asyncio
    async def test_process_content_missing_content_id(self, generation_agent):
        """Test processing content with missing content_id."""
        content = {}  # Missing content_id
        
        with pytest.raises(GenerationError):
            await generation_agent.process_content(content)
    
    @pytest.mark.asyncio
    async def test_process_content_not_found(self, generation_agent):
        """Test processing content that doesn't exist."""
        content = {"content_id": "nonexistent_id"}
        generation_agent.content_manager.get_content_item.return_value = None
        
        with pytest.raises(GenerationError):
            await generation_agent.process_content(content)
    
    @pytest.mark.asyncio
    async def test_generate_post_for_content_public_api(self, generation_agent):
        """Test the public generate_post_for_content API."""
        with patch.object(generation_agent, 'process_content') as mock_process:
            mock_process.return_value = {"test": "result"}
            
            result = await generation_agent.generate_post_for_content("test_content_id")
            
            assert result == {"test": "result"}
            mock_process.assert_called_once_with({"content_id": "test_content_id"})
    
    @pytest.mark.asyncio
    async def test_get_generation_stats(self, generation_agent):
        """Test getting generation statistics."""
        stats = await generation_agent.get_generation_stats()
        
        assert "agent_name" in stats
        assert "openai_available" in stats
        assert "templates_loaded" in stats
        assert "hashtag_categories" in stats
        assert "messages_processed" in stats
        assert "messages_failed" in stats
        assert stats["agent_name"] == "test_generation_agent"
    
    @pytest.mark.asyncio
    async def test_handle_content_processed(self, generation_agent):
        """Test handling content processed messages."""
        message = Mock()
        message.payload = {"content_id": "test_content_id"}
        
        with patch.object(generation_agent, 'process_content') as mock_process:
            await generation_agent._handle_content_processed(message)
            
            mock_process.assert_called_once_with({"content_id": "test_content_id"})
    
    @pytest.mark.asyncio
    async def test_handle_content_processed_missing_content_id(self, generation_agent):
        """Test handling content processed messages with missing content_id."""
        message = Mock()
        message.payload = {}  # Missing content_id
        
        # Should not raise an exception, just log an error
        await generation_agent._handle_content_processed(message)


if __name__ == "__main__":
    pytest.main([__file__])
