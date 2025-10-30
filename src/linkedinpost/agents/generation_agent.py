"""LinkedIn post generation agent."""

import asyncio
import json
import random
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import openai
from loguru import logger

from ..core.base_agent import BaseAgent
from ..core.config import Config, get_config
from ..core.exceptions import GenerationError
from ..core.message import Message, MessageType, MessagePriority
from ..storage.content_manager import ContentManager
from ..utils.text_processor import TextProcessor


class GenerationAgent(BaseAgent):
    """Agent responsible for generating LinkedIn posts from processed content."""
    
    def __init__(
        self,
        name: str = "generation_agent",
        config: Optional[Config] = None,
        content_manager: Optional[ContentManager] = None
    ):
        super().__init__(name, "generation", config)
        self.content_manager = content_manager or ContentManager(self.config)
        
        # Initialize OpenAI client
        self.openai_client = None
        if self.config.openai_api_key:
            openai.api_key = self.config.openai_api_key
            self.openai_client = openai
        
        # Initialize text processor
        self.text_processor = TextProcessor()
        
        # LinkedIn post templates and patterns
        self.post_templates = self._load_post_templates()
        self.hashtag_suggestions = self._load_hashtag_suggestions()
        
        # Register message handlers
        self.register_message_handler(
            MessageType.CONTENT_PROCESSED,
            self._handle_content_processed
        )
        
        logger.info(f"Initialized GenerationAgent: {self.name}")
    
    async def on_start(self) -> None:
        """Initialize generation agent."""
        logger.info(f"Started GenerationAgent: {self.name}")
    
    async def on_stop(self) -> None:
        """Cleanup generation agent."""
        logger.info(f"Stopped GenerationAgent: {self.name}")
    
    def _load_post_templates(self) -> Dict[str, List[str]]:
        """Load LinkedIn post templates."""
        return {
            "story": [
                "🎯 {hook}\n\n{content}\n\n{insight}\n\n{cta}",
                "💡 Here's what I learned from {context}:\n\n{content}\n\n{insight}\n\n{cta}",
                "📈 {hook}\n\n{content}\n\nThe key takeaway? {insight}\n\n{cta}"
            ],
            "tutorial": [
                "🔧 {hook}\n\n{content}\n\n{steps}\n\n{cta}",
                "📚 {hook}\n\nHere's how to {topic}:\n\n{content}\n\n{cta}",
                "⚡ {hook}\n\n{content}\n\n{insight}\n\n{cta}"
            ],
            "advice": [
                "💭 {hook}\n\n{content}\n\n{insight}\n\n{cta}",
                "🎯 {hook}\n\n{content}\n\nMy advice? {insight}\n\n{cta}",
                "💡 {hook}\n\n{content}\n\n{insight}\n\n{cta}"
            ],
            "news": [
                "📢 {hook}\n\n{content}\n\n{insight}\n\n{cta}",
                "🚀 {hook}\n\n{content}\n\n{insight}\n\n{cta}",
                "⚡ {hook}\n\n{content}\n\n{insight}\n\n{cta}"
            ],
            "question": [
                "🤔 {hook}\n\n{content}\n\n{question}\n\n{cta}",
                "💭 {hook}\n\n{content}\n\n{question}\n\n{cta}",
                "🎯 {hook}\n\n{content}\n\n{question}\n\n{cta}"
            ],
            "general": [
                "💡 {hook}\n\n{content}\n\n{insight}\n\n{cta}",
                "🎯 {hook}\n\n{content}\n\n{insight}\n\n{cta}",
                "📈 {hook}\n\n{content}\n\n{insight}\n\n{cta}"
            ]
        }
    
    def _load_hashtag_suggestions(self) -> Dict[str, List[str]]:
        """Load hashtag suggestions by category."""
        return {
            "business": ["#business", "#entrepreneur", "#leadership", "#strategy", "#growth"],
            "technology": ["#technology", "#innovation", "#digital", "#AI", "#tech"],
            "marketing": ["#marketing", "#branding", "#socialmedia", "#content", "#strategy"],
            "career": ["#career", "#professional", "#networking", "#skills", "#development"],
            "productivity": ["#productivity", "#efficiency", "#tips", "#work", "#success"],
            "general": ["#linkedin", "#thoughts", "#insights", "#learning", "#experience"]
        }
    
    async def process_content(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Process content and generate LinkedIn posts."""
        try:
            content_id = content.get("content_id")
            if not content_id:
                raise GenerationError("Missing content_id in generation request")
            
            # Get content item
            content_item = await self.content_manager.get_content_item(content_id)
            if not content_item:
                raise GenerationError(f"Content item {content_id} not found")
            
            # Get processing results
            processing_results = await self._get_processing_results(content_id)
            if not processing_results:
                raise GenerationError(f"No processing results found for {content_id}")
            
            # Generate LinkedIn posts
            posts = await self._generate_linkedin_posts(content_item, processing_results)
            
            # Store generated posts
            post_ids = []
            for post in posts:
                post_id = await self.content_manager.create_linkedin_post(
                    content_id=content_id,
                    post_text=post["text"],
                    hashtags=post["hashtags"],
                    engagement_score=post["engagement_score"],
                    quality_score=post["quality_score"]
                )
                post_ids.append(post_id)
            
            # Send generation complete message
            await self._send_generation_complete_message(content_id, posts)
            
            return {
                "content_id": content_id,
                "post_ids": post_ids,
                "posts": posts
            }
            
        except Exception as e:
            logger.error(f"Error generating LinkedIn posts: {e}")
            raise GenerationError(f"Failed to generate LinkedIn posts: {e}")
    
    async def _get_processing_results(self, content_id: str) -> Optional[Dict[str, Any]]:
        """Get processing results for content."""
        try:
            # This would typically query the database for processing results
            # For now, we'll simulate getting the results
            content_item = await self.content_manager.get_content_item(content_id)
            if not content_item:
                return None
            
            # Get transcript/summary from file storage
            transcript = None
            summary = None
            insights = None
            
            # Try to get transcript file
            transcript_path = f"processed/transcripts/{content_id}_transcript.txt"
            transcript = await self.content_manager.get_text_file_content(transcript_path)
            
            # Try to get summary file
            summary_path = f"processed/summaries/{content_id}_summary.txt"
            summary = await self.content_manager.get_text_file_content(summary_path)
            
            # Try to get insights file
            insights_path = f"processed/insights/{content_id}_insights.json"
            insights_content = await self.content_manager.get_text_file_content(insights_path)
            if insights_content:
                try:
                    insights = json.loads(insights_content)
                except json.JSONDecodeError:
                    insights = {"raw": insights_content}
            
            return {
                "transcript": transcript,
                "summary": summary,
                "insights": insights or {}
            }
            
        except Exception as e:
            logger.error(f"Error getting processing results: {e}")
            return None
    
    async def _generate_linkedin_posts(
        self, 
        content_item: Dict[str, Any], 
        processing_results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate LinkedIn posts from content and processing results."""
        try:
            posts = []
            variations_count = self.config.generation.variations_count
            
            # Determine content type for template selection
            content_type = self._determine_content_type(content_item, processing_results)
            
            # Generate multiple variations
            for i in range(variations_count):
                post = await self._generate_single_post(
                    content_item, processing_results, content_type, i
                )
                if post:
                    posts.append(post)
            
            return posts
            
        except Exception as e:
            logger.error(f"Error generating LinkedIn posts: {e}")
            raise GenerationError(f"Failed to generate LinkedIn posts: {e}")
    
    async def _generate_single_post(
        self,
        content_item: Dict[str, Any],
        processing_results: Dict[str, Any],
        content_type: str,
        variation_index: int
    ) -> Optional[Dict[str, Any]]:
        """Generate a single LinkedIn post variation."""
        try:
            # Prepare content for generation
            content_data = self._prepare_content_data(content_item, processing_results)
            
            # Select template
            template = self._select_template(content_type, variation_index)
            
            # Generate post using OpenAI if available, otherwise use template
            if self.openai_client:
                post_text = await self._generate_with_openai(content_data, template, content_type)
            else:
                post_text = self._generate_with_template(content_data, template)
            
            # Add hashtags
            hashtags = self._generate_hashtags(content_data, content_type)
            
            # Calculate scores
            engagement_score = self._calculate_engagement_score(post_text, content_data)
            quality_score = self._calculate_quality_score(post_text, content_data)
            
            return {
                "text": post_text,
                "hashtags": hashtags,
                "engagement_score": engagement_score,
                "quality_score": quality_score,
                "variation": variation_index + 1
            }
            
        except Exception as e:
            logger.error(f"Error generating single post: {e}")
            return None
    
    def _determine_content_type(
        self, 
        content_item: Dict[str, Any], 
        processing_results: Dict[str, Any]
    ) -> str:
        """Determine the content type for template selection."""
        # Check insights for content type
        insights = processing_results.get("insights", {})
        if isinstance(insights, dict):
            content_type = insights.get("content_type", "general")
            if content_type in self.post_templates:
                return content_type
        
        # Fallback to analyzing the text content
        text_content = ""
        if processing_results.get("transcript"):
            text_content += processing_results["transcript"]
        if processing_results.get("summary"):
            text_content += " " + processing_results["summary"]
        if content_item.get("description"):
            text_content += " " + content_item["description"]
        
        if text_content:
            return self.text_processor._determine_content_type(text_content)
        
        return "general"
    
    def _prepare_content_data(
        self, 
        content_item: Dict[str, Any], 
        processing_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare content data for post generation."""
        # Combine all available text content
        text_parts = []
        
        if content_item.get("title"):
            text_parts.append(content_item["title"])
        if content_item.get("description"):
            text_parts.append(content_item["description"])
        if processing_results.get("summary"):
            text_parts.append(processing_results["summary"])
        if processing_results.get("transcript"):
            text_parts.append(processing_results["transcript"])
        
        full_content = " ".join(text_parts)
        
        # Extract insights
        insights = processing_results.get("insights", {})
        if isinstance(insights, dict):
            key_themes = insights.get("key_themes", [])
            sentiment = insights.get("sentiment_summary", "neutral")
            engagement_potential = insights.get("engagement_potential", "medium")
        else:
            key_themes = []
            sentiment = "neutral"
            engagement_potential = "medium"
        
        return {
            "title": content_item.get("title", ""),
            "description": content_item.get("description", ""),
            "full_content": full_content,
            "summary": processing_results.get("summary", ""),
            "transcript": processing_results.get("transcript", ""),
            "key_themes": key_themes,
            "sentiment": sentiment,
            "engagement_potential": engagement_potential,
            "platform": content_item.get("source_platform", ""),
            "content_type": content_item.get("content_type", "")
        }
    
    def _select_template(self, content_type: str, variation_index: int) -> str:
        """Select a template for the post."""
        templates = self.post_templates.get(content_type, self.post_templates["general"])
        return templates[variation_index % len(templates)]
    
    async def _generate_with_openai(
        self, 
        content_data: Dict[str, Any], 
        template: str, 
        content_type: str
    ) -> str:
        """Generate post using OpenAI."""
        try:
            prompt = self._create_generation_prompt(content_data, template, content_type)
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.openai_client.ChatCompletion.create(
                    model=self.config.processing.llm["model"],
                    messages=[{"role": "user", "content": prompt}],
                    temperature=self.config.processing.llm["temperature"],
                    max_tokens=self.config.generation.max_post_length // 2
                )
            )
            
            post_text = response.choices[0].message.content.strip()
            
            # Ensure post is within length limits
            if len(post_text) > self.config.generation.max_post_length:
                post_text = post_text[:self.config.generation.max_post_length].rsplit(' ', 1)[0] + '...'
            
            return post_text
            
        except Exception as e:
            logger.error(f"Error generating with OpenAI: {e}")
            # Fallback to template generation
            return self._generate_with_template(content_data, template)
    
    def _create_generation_prompt(
        self, 
        content_data: Dict[str, Any], 
        template: str, 
        content_type: str
    ) -> str:
        """Create a prompt for OpenAI post generation."""
        return f"""
        Create an engaging LinkedIn post based on the following content:
        
        Title: {content_data.get('title', '')}
        Description: {content_data.get('description', '')}
        Summary: {content_data.get('summary', '')}
        Key Themes: {', '.join(content_data.get('key_themes', []))}
        Content Type: {content_type}
        
        Requirements:
        - Make it engaging and professional
        - Include a compelling hook
        - Add valuable insights
        - Include a call-to-action
        - Keep it under {self.config.generation.max_post_length} characters
        - Use emojis appropriately
        - Make it LinkedIn-appropriate
        
        Template structure: {template}
        
        Generate the complete post:
        """
    
    def _generate_with_template(
        self, 
        content_data: Dict[str, Any], 
        template: str
    ) -> str:
        """Generate post using template."""
        try:
            # Extract key components
            hook = self._generate_hook(content_data)
            content = self._generate_content_section(content_data)
            insight = self._generate_insight(content_data)
            cta = self._generate_cta(content_data)
            
            # Fill template
            post_text = template.format(
                hook=hook,
                content=content,
                insight=insight,
                cta=cta,
                context=content_data.get("platform", "this experience"),
                topic=content_data.get("content_type", "this topic"),
                steps=self._generate_steps(content_data),
                question=self._generate_question(content_data)
            )
            
            # Ensure length limit
            if len(post_text) > self.config.generation.max_post_length:
                post_text = post_text[:self.config.generation.max_post_length].rsplit(' ', 1)[0] + '...'
            
            return post_text
            
        except Exception as e:
            logger.error(f"Error generating with template: {e}")
            return self._generate_fallback_post(content_data)
    
    def _generate_hook(self, content_data: Dict[str, Any]) -> str:
        """Generate an engaging hook."""
        hooks = [
            f"Just discovered something game-changing about {content_data.get('content_type', 'this topic')}",
            f"Here's what {content_data.get('platform', 'this experience')} taught me",
            f"After analyzing {content_data.get('content_type', 'this content')}, here's my take",
            f"This {content_data.get('content_type', 'insight')} completely changed my perspective",
            f"3 key lessons from {content_data.get('platform', 'this experience')}"
        ]
        return random.choice(hooks)
    
    def _generate_content_section(self, content_data: Dict[str, Any]) -> str:
        """Generate the main content section."""
        summary = content_data.get("summary", "")
        if summary and len(summary) > 50:
            return summary[:200] + "..." if len(summary) > 200 else summary
        
        description = content_data.get("description", "")
        if description and len(description) > 50:
            return description[:200] + "..." if len(description) > 200 else description
        
        return "This content provides valuable insights worth sharing."
    
    def _generate_insight(self, content_data: Dict[str, Any]) -> str:
        """Generate a key insight."""
        key_themes = content_data.get("key_themes", [])
        if key_themes:
            return f"The key takeaway is understanding {key_themes[0]} and its impact."
        
        return "The most important lesson is to stay curious and keep learning."
    
    def _generate_cta(self, content_data: Dict[str, Any]) -> str:
        """Generate a call-to-action."""
        ctas = [
            "What's your experience with this? Share your thoughts below! 👇",
            "Have you encountered something similar? Let me know in the comments! 💭",
            "What do you think? I'd love to hear your perspective! 🤔",
            "Share your thoughts - what resonates with you? 💡",
            "What's your take on this? Comment below! 🎯"
        ]
        return random.choice(ctas)
    
    def _generate_steps(self, content_data: Dict[str, Any]) -> str:
        """Generate steps for tutorial content."""
        return "1. Start with the basics\n2. Build your understanding\n3. Apply what you learn"
    
    def _generate_question(self, content_data: Dict[str, Any]) -> str:
        """Generate a question for engagement."""
        questions = [
            "What's your biggest challenge with this?",
            "How do you approach this in your work?",
            "What would you add to this?",
            "What's your experience been like?",
            "What questions do you have about this?"
        ]
        return random.choice(questions)
    
    def _generate_fallback_post(self, content_data: Dict[str, Any]) -> str:
        """Generate a fallback post if other methods fail."""
        title = content_data.get("title", "Interesting Content")
        summary = content_data.get("summary", "This content provides valuable insights.")
        
        return f"💡 {title}\n\n{summary}\n\nWhat are your thoughts on this? Share below! 👇"
    
    def _generate_hashtags(
        self, 
        content_data: Dict[str, Any], 
        content_type: str
    ) -> List[str]:
        """Generate relevant hashtags."""
        hashtags = []
        
        # Add content type specific hashtags
        if content_type in self.hashtag_suggestions:
            hashtags.extend(self.hashtag_suggestions[content_type][:2])
        
        # Add general hashtags
        hashtags.extend(self.hashtag_suggestions["general"][:2])
        
        # Add platform specific hashtags
        platform = content_data.get("platform", "").lower()
        if platform == "youtube":
            hashtags.extend(["#video", "#content"])
        elif platform == "instagram":
            hashtags.extend(["#socialmedia", "#content"])
        
        # Add theme-based hashtags
        key_themes = content_data.get("key_themes", [])
        for theme in key_themes[:2]:
            if theme and len(theme) < 20:  # Reasonable hashtag length
                hashtags.append(f"#{theme.replace(' ', '')}")
        
        # Limit hashtags
        max_hashtags = self.config.generation.max_hashtags
        return hashtags[:max_hashtags]
    
    def _calculate_engagement_score(self, post_text: str, content_data: Dict[str, Any]) -> float:
        """Calculate engagement score for the post."""
        try:
            score = 0.5  # Base score
            
            # Length scoring (optimal length for engagement)
            length = len(post_text)
            if 100 <= length <= 500:
                score += 0.2
            elif 50 <= length <= 800:
                score += 0.1
            
            # Question scoring
            if '?' in post_text:
                score += 0.1
            
            # Emoji scoring
            emoji_count = sum(1 for char in post_text if ord(char) > 127)
            if 1 <= emoji_count <= 5:
                score += 0.1
            
            # Call-to-action scoring
            cta_words = ['comment', 'share', 'thoughts', 'experience', 'think']
            if any(word in post_text.lower() for word in cta_words):
                score += 0.1
            
            # Content quality scoring
            if content_data.get("engagement_potential") == "high":
                score += 0.1
            
            return min(1.0, score)
            
        except Exception:
            return 0.5
    
    def _calculate_quality_score(self, post_text: str, content_data: Dict[str, Any]) -> float:
        """Calculate quality score for the post."""
        try:
            score = 0.5  # Base score
            
            # Text analysis
            analysis = self.text_processor.analyze_text(post_text)
            
            # Readability scoring
            readability = analysis.get("readability", {})
            if readability.get("flesch_reading_ease", 0) > 60:
                score += 0.1
            
            # Sentiment scoring
            sentiment = analysis.get("sentiment", {})
            if sentiment.get("compound", 0) > 0.1:
                score += 0.1
            
            # Word diversity scoring
            basic_stats = analysis.get("basic_stats", {})
            if basic_stats.get("unique_words", 0) / max(basic_stats.get("total_words", 1), 1) > 0.6:
                score += 0.1
            
            # Content completeness scoring
            if len(post_text) > 100 and '?' in post_text:
                score += 0.1
            
            return min(1.0, score)
            
        except Exception:
            return 0.5
    
    async def _send_generation_complete_message(
        self, 
        content_id: str, 
        posts: List[Dict[str, Any]]
    ) -> None:
        """Send generation complete message."""
        try:
            message = Message(
                sender=self.name,
                recipient="orchestration_agent",
                message_type=MessageType.POST_GENERATED,
                priority=MessagePriority.NORMAL,
                payload={
                    "content_id": content_id,
                    "posts": posts,
                    "generation_complete": True
                }
            )
            
            await self.send_message(message)
            logger.info(f"Sent generation complete message for {content_id}")
            
        except Exception as e:
            logger.error(f"Error sending generation complete message: {e}")
    
    async def _handle_content_processed(self, message: Message) -> None:
        """Handle content processed messages from processing agent."""
        try:
            content_id = message.payload.get("content_id")
            if not content_id:
                logger.error("No content_id in content processed message")
                return
            
            # Generate LinkedIn posts
            await self.process_content({"content_id": content_id})
            
        except Exception as e:
            logger.error(f"Error handling content processed message: {e}")
    
    # Public API methods for testing
    
    async def generate_post_for_content(self, content_id: str) -> Dict[str, Any]:
        """Public method to generate posts for content (for testing)."""
        return await self.process_content({"content_id": content_id})
    
    async def get_generation_stats(self) -> Dict[str, Any]:
        """Get generation statistics."""
        return {
            "agent_name": self.name,
            "openai_available": self.openai_client is not None,
            "templates_loaded": len(self.post_templates),
            "hashtag_categories": len(self.hashtag_suggestions),
            "messages_processed": self._messages_processed,
            "messages_failed": self._messages_failed
        }
