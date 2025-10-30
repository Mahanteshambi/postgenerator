"""Content processing agent with Whisper integration."""

import asyncio
import json
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import openai
import whisper
from loguru import logger

from ..core.base_agent import BaseAgent
from ..core.config import Config, get_config
from ..core.exceptions import ProcessingError
from ..core.message import Message, MessageType, MessagePriority
from ..storage.content_manager import ContentManager
from ..utils.text_processor import TextProcessor


class ProcessingAgent(BaseAgent):
    """Agent responsible for processing scraped content."""
    
    def __init__(
        self,
        name: str = "processing_agent",
        config: Optional[Config] = None,
        content_manager: Optional[ContentManager] = None
    ):
        super().__init__(name, "processing", config)
        self.content_manager = content_manager or ContentManager(self.config)
        
        # Initialize Whisper model
        self.whisper_model = None
        self._whisper_initialized = False
        
        # Initialize OpenAI client
        self.openai_client = None
        if self.config.openai_api_key:
            openai.api_key = self.config.openai_api_key
            self.openai_client = openai
        
        # Initialize text processor
        self.text_processor = TextProcessor()
        
        # Register message handlers
        self.register_message_handler(
            MessageType.CONTENT_READY,
            self._handle_content_ready
        )
        
        logger.info(f"Initialized ProcessingAgent: {self.name}")
    
    async def on_start(self) -> None:
        """Initialize processing agent."""
        try:
            # Initialize Whisper model
            await self._initialize_whisper()
            logger.info(f"Started ProcessingAgent: {self.name}")
        except Exception as e:
            logger.error(f"Failed to start ProcessingAgent: {e}")
            raise
    
    async def on_stop(self) -> None:
        """Cleanup processing agent."""
        # Clean up Whisper model
        self.whisper_model = None
        self._whisper_initialized = False
        logger.info(f"Stopped ProcessingAgent: {self.name}")
    
    async def _initialize_whisper(self) -> None:
        """Initialize Whisper model."""
        try:
            model_name = self.config.processing.whisper["model"]
            device = self.config.processing.whisper.get("device", "auto")
            
            logger.info(f"Loading Whisper model: {model_name}")
            
            # Load model in a separate thread to avoid blocking
            loop = asyncio.get_event_loop()
            self.whisper_model = await loop.run_in_executor(
                None, whisper.load_model, model_name, device
            )
            
            self._whisper_initialized = True
            logger.info(f"Whisper model {model_name} loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Whisper model: {e}")
            raise ProcessingError(f"Failed to initialize Whisper: {e}")
    
    async def process_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Process content (transcription, analysis, etc.)."""
        try:
            content_id = content.get("content_id")
            if not content_id:
                raise ProcessingError("Missing content_id in processing request")
            
            # Get content item
            content_item = await self.content_manager.get_content_item(content_id)
            if not content_item:
                raise ProcessingError(f"Content item {content_id} not found")
            
            # Process based on content type
            if content_item["content_type"] in ["video", "reel"]:
                result = await self._process_video_content(content_item)
            elif content_item["content_type"] in ["image", "post"]:
                result = await self._process_image_content(content_item)
            else:
                result = await self._process_text_content(content_item)
            
            # Create processing result
            processing_result_id = await self.content_manager.create_processing_result(
                content_id=content_id,
                transcript=result.get("transcript"),
                summary=result.get("summary"),
                insights=result.get("insights"),
                processing_type=result.get("processing_type", "general")
            )
            
            # Send processing complete message
            await self._send_processing_complete_message(content_id, result)
            
            return {
                "content_id": content_id,
                "processing_result_id": processing_result_id,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Error processing content: {e}")
            raise ProcessingError(f"Failed to process content: {e}")
    
    async def _process_video_content(self, content_item: Dict[str, Any]) -> Dict[str, Any]:
        """Process video content (transcription, analysis)."""
        try:
            file_path = content_item.get("file_path")
            if not file_path:
                raise ProcessingError("No file path found for video content")
            
            # Check if file exists
            video_content = await self.content_manager.get_file_content(file_path)
            if not video_content:
                raise ProcessingError(f"Video file not found: {file_path}")
            
            # Transcribe video using Whisper
            transcript = await self._transcribe_video(video_content)
            
            # Analyze transcript
            analysis = await self._analyze_transcript(transcript)
            
            # Generate summary
            summary = await self._generate_summary(transcript, analysis)
            
            # Extract insights
            insights = await self._extract_insights(transcript, analysis)
            
            return {
                "transcript": transcript,
                "summary": summary,
                "insights": insights,
                "processing_type": "video_transcription"
            }
            
        except Exception as e:
            logger.error(f"Error processing video content: {e}")
            raise ProcessingError(f"Failed to process video content: {e}")
    
    async def _process_image_content(self, content_item: Dict[str, Any]) -> Dict[str, Any]:
        """Process image content (description, analysis)."""
        try:
            # For images, we'll analyze the metadata and description
            title = content_item.get("title", "")
            description = content_item.get("description", "")
            metadata = content_item.get("metadata", {})
            
            # Combine available text information
            text_content = f"{title}\n{description}"
            if metadata.get("hashtags"):
                text_content += f"\nHashtags: {', '.join(metadata['hashtags'])}"
            
            # Analyze the text content
            analysis = await self._analyze_text(text_content)
            
            # Generate summary
            summary = await self._generate_summary(text_content, analysis)
            
            # Extract insights
            insights = await self._extract_insights(text_content, analysis)
            
            return {
                "transcript": None,
                "summary": summary,
                "insights": insights,
                "processing_type": "image_analysis"
            }
            
        except Exception as e:
            logger.error(f"Error processing image content: {e}")
            raise ProcessingError(f"Failed to process image content: {e}")
    
    async def _process_text_content(self, content_item: Dict[str, Any]) -> Dict[str, Any]:
        """Process text content (analysis, summarization)."""
        try:
            title = content_item.get("title", "")
            description = content_item.get("description", "")
            text_content = f"{title}\n{description}"
            
            # Analyze the text
            analysis = await self._analyze_text(text_content)
            
            # Generate summary
            summary = await self._generate_summary(text_content, analysis)
            
            # Extract insights
            insights = await self._extract_insights(text_content, analysis)
            
            return {
                "transcript": None,
                "summary": summary,
                "insights": insights,
                "processing_type": "text_analysis"
            }
            
        except Exception as e:
            logger.error(f"Error processing text content: {e}")
            raise ProcessingError(f"Failed to process text content: {e}")
    
    async def _transcribe_video(self, video_content: bytes) -> str:
        """Transcribe video content using Whisper."""
        try:
            if not self._whisper_initialized:
                await self._initialize_whisper()
            
            # Save video content to temporary file
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temp_file:
                temp_file.write(video_content)
                temp_path = temp_file.name
            
            try:
                # Transcribe using Whisper
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None, self.whisper_model.transcribe, temp_path
                )
                
                transcript = result["text"].strip()
                logger.info(f"Transcribed video: {len(transcript)} characters")
                
                return transcript
                
            finally:
                # Clean up temporary file
                Path(temp_path).unlink(missing_ok=True)
                
        except Exception as e:
            logger.error(f"Error transcribing video: {e}")
            raise ProcessingError(f"Failed to transcribe video: {e}")
    
    async def _analyze_transcript(self, transcript: str) -> Dict[str, Any]:
        """Analyze transcript for key information."""
        try:
            # Use text processor for basic analysis
            analysis = self.text_processor.analyze_text(transcript)
            
            # Add additional analysis using OpenAI if available
            if self.openai_client:
                openai_analysis = await self._analyze_with_openai(transcript)
                analysis.update(openai_analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing transcript: {e}")
            return {"error": str(e)}
    
    async def _analyze_text(self, text: str) -> Dict[str, Any]:
        """Analyze text content."""
        try:
            # Use text processor for basic analysis
            analysis = self.text_processor.analyze_text(text)
            
            # Add additional analysis using OpenAI if available
            if self.openai_client and text.strip():
                openai_analysis = await self._analyze_with_openai(text)
                analysis.update(openai_analysis)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing text: {e}")
            return {"error": str(e)}
    
    async def _analyze_with_openai(self, text: str) -> Dict[str, Any]:
        """Analyze text using OpenAI."""
        try:
            if not self.openai_client:
                return {}
            
            prompt = f"""
            Analyze the following text and provide insights:
            
            Text: {text}
            
            Please provide:
            1. Key topics and themes
            2. Sentiment analysis
            3. Key insights or takeaways
            4. Target audience
            5. Engagement potential
            
            Format as JSON.
            """
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.openai_client.ChatCompletion.create(
                    model=self.config.processing.llm["model"],
                    messages=[{"role": "user", "content": prompt}],
                    temperature=self.config.processing.llm["temperature"],
                    max_tokens=self.config.processing.llm["max_tokens"]
                )
            )
            
            content = response.choices[0].message.content
            
            # Try to parse as JSON
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return {"openai_analysis": content}
                
        except Exception as e:
            logger.error(f"Error with OpenAI analysis: {e}")
            return {"openai_error": str(e)}
    
    async def _generate_summary(self, text: str, analysis: Dict[str, Any]) -> str:
        """Generate a summary of the content."""
        try:
            if not text.strip():
                return "No content to summarize."
            
            # Use text processor for basic summarization
            summary = self.text_processor.summarize_text(text, max_length=200)
            
            # Enhance with OpenAI if available
            if self.openai_client and len(text) > 100:
                enhanced_summary = await self._summarize_with_openai(text)
                if enhanced_summary:
                    summary = enhanced_summary
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return f"Summary generation failed: {str(e)}"
    
    async def _summarize_with_openai(self, text: str) -> Optional[str]:
        """Generate summary using OpenAI."""
        try:
            if not self.openai_client:
                return None
            
            prompt = f"""
            Summarize the following text in 2-3 sentences, focusing on the main points:
            
            {text}
            """
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.openai_client.ChatCompletion.create(
                    model=self.config.processing.llm["model"],
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=150
                )
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error with OpenAI summarization: {e}")
            return None
    
    async def _extract_insights(self, text: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Extract insights from content and analysis."""
        try:
            insights = {
                "word_count": len(text.split()),
                "character_count": len(text),
                "processing_timestamp": datetime.utcnow().isoformat(),
                "analysis": analysis
            }
            
            # Add text processor insights
            text_insights = self.text_processor.extract_insights(text)
            insights.update(text_insights)
            
            return insights
            
        except Exception as e:
            logger.error(f"Error extracting insights: {e}")
            return {"error": str(e)}
    
    async def _send_processing_complete_message(
        self, 
        content_id: str, 
        result: Dict[str, Any]
    ) -> None:
        """Send processing complete message to generation agent."""
        try:
            message = Message(
                sender=self.name,
                recipient="generation_agent",
                message_type=MessageType.CONTENT_PROCESSED,
                priority=MessagePriority.NORMAL,
                payload={
                    "content_id": content_id,
                    "processing_result": result,
                    "ready_for_generation": True
                }
            )
            
            await self.send_message(message)
            logger.info(f"Sent processing complete message for {content_id}")
            
        except Exception as e:
            logger.error(f"Error sending processing complete message: {e}")
    
    async def _handle_content_ready(self, message: Message) -> None:
        """Handle content ready messages from scraping agent."""
        try:
            content_id = message.payload.get("content_id")
            if not content_id:
                logger.error("No content_id in content ready message")
                return
            
            # Process the content
            await self.process_content({"content_id": content_id})
            
        except Exception as e:
            logger.error(f"Error handling content ready message: {e}")
    
    # Public API methods for testing
    
    async def process_content_by_id(self, content_id: str) -> Dict[str, Any]:
        """Public method to process content by ID (for testing)."""
        return await self.process_content({"content_id": content_id})
    
    async def transcribe_audio_file(self, audio_content: bytes) -> str:
        """Public method to transcribe audio (for testing)."""
        return await self._transcribe_video(audio_content)
    
    async def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return {
            "agent_name": self.name,
            "whisper_initialized": self._whisper_initialized,
            "openai_available": self.openai_client is not None,
            "messages_processed": self._messages_processed,
            "messages_failed": self._messages_failed
        }
