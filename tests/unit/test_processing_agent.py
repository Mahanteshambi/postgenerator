"""Unit tests for the ProcessingAgent."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from linkedinpost.agents.processing_agent import ProcessingAgent
from linkedinpost.core.config import Config
from linkedinpost.core.exceptions import ProcessingError


class TestProcessingAgent:
    """Test cases for ProcessingAgent."""
    
    @pytest.fixture
    def config(self):
        """Create a test configuration."""
        return Config(
            environment="test",
            debug=True,
            processing={
                "whisper": {"model": "base", "language": "en", "device": "cpu"},
                "llm": {"provider": "openai", "model": "gpt-3.5-turbo", "temperature": 0.7, "max_tokens": 1000}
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
            "description": "Test Description",
            "file_path": "/test/path/video.mp4"
        })
        manager.create_processing_result = AsyncMock(return_value="test_result_id")
        manager.get_file_content = AsyncMock(return_value=b"fake_video_content")
        manager.get_text_file_content = AsyncMock(return_value="Test transcript content")
        return manager
    
    @pytest.fixture
    def processing_agent(self, config, mock_content_manager):
        """Create a ProcessingAgent instance for testing."""
        return ProcessingAgent(
            name="test_processing_agent",
            config=config,
            content_manager=mock_content_manager
        )
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, processing_agent):
        """Test agent initialization."""
        assert processing_agent.name == "test_processing_agent"
        assert processing_agent.agent_type == "processing"
        assert processing_agent.content_manager is not None
        assert processing_agent.text_processor is not None
    
    @pytest.mark.asyncio
    async def test_initialize_whisper(self, processing_agent):
        """Test Whisper model initialization."""
        with patch('whisper.load_model') as mock_load_model:
            mock_model = Mock()
            mock_load_model.return_value = mock_model
            
            await processing_agent._initialize_whisper()
            
            assert processing_agent.whisper_model == mock_model
            assert processing_agent._whisper_initialized is True
            mock_load_model.assert_called_once_with("base", "cpu")
    
    @pytest.mark.asyncio
    async def test_process_content_video(self, processing_agent):
        """Test processing video content."""
        content = {"content_id": "test_content_id"}
        
        # Mock the video processing methods
        with patch.object(processing_agent, '_process_video_content') as mock_process_video:
            mock_process_video.return_value = {
                "transcript": "Test transcript",
                "summary": "Test summary",
                "insights": {"test": "insight"},
                "processing_type": "video_transcription"
            }
            
            result = await processing_agent.process_content(content)
            
            assert result is not None
            assert "content_id" in result
            assert "processing_result_id" in result
            assert "result" in result
            assert result["content_id"] == "test_content_id"
    
    @pytest.mark.asyncio
    async def test_process_content_image(self, processing_agent):
        """Test processing image content."""
        content = {"content_id": "test_content_id"}
        
        # Mock content manager to return image content
        processing_agent.content_manager.get_content_item.return_value = {
            "id": "test_content_id",
            "source_platform": "instagram",
            "content_type": "image",
            "title": "Test Image",
            "description": "Test Description"
        }
        
        # Mock the image processing methods
        with patch.object(processing_agent, '_process_image_content') as mock_process_image:
            mock_process_image.return_value = {
                "transcript": None,
                "summary": "Test summary",
                "insights": {"test": "insight"},
                "processing_type": "image_analysis"
            }
            
            result = await processing_agent.process_content(content)
            
            assert result is not None
            assert "content_id" in result
            assert "processing_result_id" in result
            assert "result" in result
    
    @pytest.mark.asyncio
    async def test_process_content_missing_content_id(self, processing_agent):
        """Test processing content with missing content_id."""
        content = {}  # Missing content_id
        
        with pytest.raises(ProcessingError):
            await processing_agent.process_content(content)
    
    @pytest.mark.asyncio
    async def test_process_content_not_found(self, processing_agent):
        """Test processing content that doesn't exist."""
        content = {"content_id": "nonexistent_id"}
        processing_agent.content_manager.get_content_item.return_value = None
        
        with pytest.raises(ProcessingError):
            await processing_agent.process_content(content)
    
    @pytest.mark.asyncio
    async def test_transcribe_video(self, processing_agent):
        """Test video transcription."""
        # Mock Whisper model
        mock_model = Mock()
        mock_model.transcribe.return_value = {"text": "Test transcript"}
        processing_agent.whisper_model = mock_model
        processing_agent._whisper_initialized = True
        
        video_content = b"fake_video_content"
        
        with patch('tempfile.NamedTemporaryFile') as mock_temp_file:
            mock_file = Mock()
            mock_file.name = "/tmp/test_video.mp4"
            mock_temp_file.return_value.__enter__.return_value = mock_file
            
            with patch('pathlib.Path.unlink') as mock_unlink:
                result = await processing_agent._transcribe_video(video_content)
                
                assert result == "Test transcript"
                mock_model.transcribe.assert_called_once_with("/tmp/test_video.mp4")
                mock_unlink.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_analyze_transcript(self, processing_agent):
        """Test transcript analysis."""
        transcript = "This is a test transcript with some content."
        
        result = await processing_agent._analyze_transcript(transcript)
        
        assert result is not None
        assert "basic_stats" in result
        assert "sentiment" in result
        assert "keywords" in result
        assert "topics" in result
        assert "readability" in result
        assert "language_features" in result
    
    @pytest.mark.asyncio
    async def test_analyze_text(self, processing_agent):
        """Test text analysis."""
        text = "This is a test text for analysis."
        
        result = await processing_agent._analyze_text(text)
        
        assert result is not None
        assert "basic_stats" in result
        assert "sentiment" in result
        assert "keywords" in result
        assert "topics" in result
        assert "readability" in result
        assert "language_features" in result
    
    @pytest.mark.asyncio
    async def test_generate_summary(self, processing_agent):
        """Test summary generation."""
        text = "This is a longer text that should be summarized into a shorter version for testing purposes."
        analysis = {"test": "analysis"}
        
        result = await processing_agent._generate_summary(text, analysis)
        
        assert result is not None
        assert isinstance(result, str)
        assert len(result) > 0
    
    @pytest.mark.asyncio
    async def test_extract_insights(self, processing_agent):
        """Test insight extraction."""
        text = "This is a test text for insight extraction."
        analysis = {"test": "analysis"}
        
        result = await processing_agent._extract_insights(text, analysis)
        
        assert result is not None
        assert "word_count" in result
        assert "character_count" in result
        assert "processing_timestamp" in result
        assert "analysis" in result
    
    @pytest.mark.asyncio
    async def test_process_content_by_id_public_api(self, processing_agent):
        """Test the public process_content_by_id API."""
        with patch.object(processing_agent, 'process_content') as mock_process:
            mock_process.return_value = {"test": "result"}
            
            result = await processing_agent.process_content_by_id("test_content_id")
            
            assert result == {"test": "result"}
            mock_process.assert_called_once_with({"content_id": "test_content_id"})
    
    @pytest.mark.asyncio
    async def test_transcribe_audio_file_public_api(self, processing_agent):
        """Test the public transcribe_audio_file API."""
        # Mock Whisper model
        mock_model = Mock()
        mock_model.transcribe.return_value = {"text": "Test audio transcript"}
        processing_agent.whisper_model = mock_model
        processing_agent._whisper_initialized = True
        
        audio_content = b"fake_audio_content"
        
        with patch('tempfile.NamedTemporaryFile') as mock_temp_file:
            mock_file = Mock()
            mock_file.name = "/tmp/test_audio.mp3"
            mock_temp_file.return_value.__enter__.return_value = mock_file
            
            with patch('pathlib.Path.unlink') as mock_unlink:
                result = await processing_agent.transcribe_audio_file(audio_content)
                
                assert result == "Test audio transcript"
                mock_model.transcribe.assert_called_once_with("/tmp/test_audio.mp3")
    
    @pytest.mark.asyncio
    async def test_get_processing_stats(self, processing_agent):
        """Test getting processing statistics."""
        stats = await processing_agent.get_processing_stats()
        
        assert "agent_name" in stats
        assert "whisper_initialized" in stats
        assert "openai_available" in stats
        assert "messages_processed" in stats
        assert "messages_failed" in stats
        assert stats["agent_name"] == "test_processing_agent"
    
    @pytest.mark.asyncio
    async def test_handle_content_ready(self, processing_agent):
        """Test handling content ready messages."""
        message = Mock()
        message.payload = {"content_id": "test_content_id"}
        
        with patch.object(processing_agent, 'process_content') as mock_process:
            await processing_agent._handle_content_ready(message)
            
            mock_process.assert_called_once_with({"content_id": "test_content_id"})
    
    @pytest.mark.asyncio
    async def test_handle_content_ready_missing_content_id(self, processing_agent):
        """Test handling content ready messages with missing content_id."""
        message = Mock()
        message.payload = {}  # Missing content_id
        
        # Should not raise an exception, just log an error
        await processing_agent._handle_content_ready(message)


if __name__ == "__main__":
    pytest.main([__file__])
