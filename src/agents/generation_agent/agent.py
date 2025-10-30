"""LinkedIn post generation agent using Google ADK."""

import json
import random
from datetime import datetime
from typing import Any, Dict, List

import sys
from pathlib import Path

# Load environment variables from project root
from dotenv import load_dotenv
project_root = Path(__file__).parent.parent.parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    load_dotenv()

# Add src directory to path for importing utilities
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from google.adk.agents.llm_agent import Agent
from loguru import logger

from linkedinpost.utils.text_processor import TextProcessor


_text_processor = TextProcessor()

# Create output directory
project_root_dir = Path(__file__).parent.parent.parent.parent
output_dir = project_root_dir / "outputs"
output_dir.mkdir(exist_ok=True)


def generate_linkedin_post(
    content: str,
    content_type: str = "general",
    tone: str = "professional",
    include_hashtags: bool = True,
    max_hashtags: int = 5
) -> Dict[str, Any]:
    """
    Generates a LinkedIn post from content using AI.
    
    Args:
        content: Content to transform into a LinkedIn post
        content_type: Type of content (story, tutorial, advice, news, question, general)
        tone: Tone of the post (professional, casual, enthusiastic, informative)
        include_hashtags: Whether to include hashtags
        max_hashtags: Maximum number of hashtags to include
        
    Returns:
        Dictionary containing generated post and metadata
    """
    try:
        logger.info(f"Generating LinkedIn post (type: {content_type}, tone: {tone})")
        
        # Use Google's Gemini model to generate the post
        from google.genai import Client
        import os
        
        client = Client(api_key=os.getenv('GOOGLE_API_KEY'))
        
        # Create a detailed prompt for high-quality LinkedIn posts
        prompt = f"""Create a high-quality LinkedIn post based on the following content. 

CONTENT TO TRANSFORM:
{content}

POST REQUIREMENTS:
- Content Type: {content_type}
- Tone: {tone}
- Include hashtags: {include_hashtags}
- Maximum hashtags: {max_hashtags}

GUIDELINES:
1. Start with an engaging hook that grabs attention
2. Break down the key insights from the content
3. Make it conversational and valuable
4. Use line breaks for readability
5. Include emojis sparingly but effectively
6. Add a call-to-action at the end
7. If hashtags are requested, add {max_hashtags} relevant hashtags at the end
8. Keep it concise but informative (aim for 150-300 words)
9. Make sure to extract and present the FULL key insights, not just summaries
10. The tone should be {tone} throughout

Generate ONLY the LinkedIn post text, nothing else."""

        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=prompt
        )
        
        post_text = response.text.strip()
        
        # Extract hashtags if they were included
        hashtags = []
        if include_hashtags:
            import re
            hashtags = re.findall(r'#\w+', post_text)
        
        # Analyze the generated post
        analysis = _text_processor.analyze_text(post_text)
        engagement_score = _calculate_engagement_score(post_text, analysis)
        quality_score = _calculate_quality_score(post_text, analysis)
        
        result = {
            "status": "success",
            "post_text": post_text,
            "hashtags": hashtags,
            "engagement_score": engagement_score,
            "quality_score": quality_score,
            "character_count": len(post_text),
            "word_count": len(post_text.split())
        }
        
        logger.info(f"Post generated: {len(post_text)} chars, engagement={engagement_score:.2f}, quality={quality_score:.2f}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error generating LinkedIn post: {e}")
        return {"status": "error", "message": str(e)}


def generate_multiple_variations(
    content: str,
    num_variations: int = 3,
    content_type: str = "general"
) -> Dict[str, Any]:
    """
    Generates multiple variations of LinkedIn posts.
    
    Args:
        content: Content to transform
        num_variations: Number of variations to generate
        content_type: Type of content
        
    Returns:
        Dictionary containing multiple post variations
    """
    try:
        logger.info(f"Generating {num_variations} post variations")
        
        variations = []
        tones = ["professional", "enthusiastic", "informative"]
        
        for i in range(num_variations):
            tone = tones[i % len(tones)]
            post = generate_linkedin_post(content, content_type, tone)
            
            if post["status"] == "success":
                post["variation_number"] = i + 1
                post["tone"] = tone
                variations.append(post)
        
        result = {
            "status": "success",
            "variations": variations,
            "count": len(variations)
        }
        
        # Save all variations to a file
        import json
        from datetime import datetime
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"linkedin_posts_{timestamp}.json"
        filepath = output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        result['saved_to'] = str(filepath)
        
        logger.info(f"Generated {len(variations)} variations")
        logger.info(f"Posts saved to: {filepath}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error generating variations: {e}")
        return {"status": "error", "message": str(e)}


def optimize_post_for_engagement(post_text: str) -> Dict[str, Any]:
    """
    Analyzes and provides optimization suggestions for a LinkedIn post.
    
    Args:
        post_text: LinkedIn post text to optimize
        
    Returns:
        Dictionary containing optimization suggestions
    """
    try:
        logger.info("Optimizing post for engagement")
        
        analysis = _text_processor.analyze_text(post_text)
        
        suggestions = []
        
        # Length check
        char_count = len(post_text)
        if char_count < 100:
            suggestions.append("Post is too short. Consider adding more detail (100-300 characters is optimal).")
        elif char_count > 1300:
            suggestions.append("Post is quite long. Consider breaking it into multiple posts or shortening.")
        
        # Question check
        if '?' not in post_text:
            suggestions.append("Consider adding a question to increase engagement.")
        
        # Emoji check
        emoji_count = sum(1 for char in post_text if ord(char) > 127)
        if emoji_count == 0:
            suggestions.append("Consider adding 1-2 relevant emojis to make the post more visually appealing.")
        elif emoji_count > 5:
            suggestions.append("Too many emojis. Consider reducing to 2-3 for better professional appearance.")
        
        # CTA check
        cta_words = ['comment', 'share', 'thoughts', 'think', 'experience']
        has_cta = any(word in post_text.lower() for word in cta_words)
        if not has_cta:
            suggestions.append("Add a clear call-to-action to encourage engagement (e.g., 'What are your thoughts?').")
        
        # Hashtag check
        hashtag_count = post_text.count('#')
        if hashtag_count == 0:
            suggestions.append("Add 3-5 relevant hashtags to increase discoverability.")
        elif hashtag_count > 10:
            suggestions.append("Too many hashtags. Reduce to 3-5 for better effectiveness.")
        
        # Sentiment check
        sentiment = analysis.get("sentiment", {})
        if sentiment.get("label") == "negative":
            suggestions.append("Post has negative sentiment. Consider reframing in a more positive or constructive way.")
        
        engagement_score = _calculate_engagement_score(post_text, analysis)
        quality_score = _calculate_quality_score(post_text, analysis)
        
        result = {
            "status": "success",
            "engagement_score": engagement_score,
            "quality_score": quality_score,
            "optimization_suggestions": suggestions,
            "metrics": {
                "character_count": char_count,
                "word_count": len(post_text.split()),
                "sentence_count": analysis.get("basic_stats", {}).get("total_sentences", 0),
                "hashtag_count": hashtag_count,
                "emoji_count": emoji_count,
                "has_question": '?' in post_text,
                "has_cta": has_cta,
                "sentiment": sentiment.get("label", "unknown")
            }
        }
        
        logger.info(f"Optimization complete: {len(suggestions)} suggestions")
        
        return result
        
    except Exception as e:
        logger.error(f"Error optimizing post: {e}")
        return {"status": "error", "message": str(e)}


def _generate_hook(content: str, content_type: str) -> str:
    """Generate an engaging hook."""
    hooks = {
        "story": ["🎯 Here's what I learned from", "💡 This experience taught me", "📈 After this journey"],
        "tutorial": ["🔧 Here's how to", "📚 Step-by-step guide to", "⚡ Quick tutorial on"],
        "advice": ["💭 My advice on", "🎯 Key insight about", "💡 What I've learned about"],
        "news": ["📢 Important update:", "🚀 Breaking news:", "⚡ Just announced:"],
        "question": ["🤔 I'm curious:", "💭 What's your take on", "🎯 Let's discuss:"],
        "general": ["💡 Sharing my thoughts on", "🎯 Here's something interesting", "📈 Let's talk about"]
    }
    
    hook_templates = hooks.get(content_type, hooks["general"])
    return random.choice(hook_templates)


def _generate_main_content(content: str, analysis: Dict[str, Any]) -> str:
    """Generate main content section."""
    summary = _text_processor.summarize_text(content, max_length=200)
    return summary if summary else content[:200] + "..."


def _generate_insight(content: str, analysis: Dict[str, Any]) -> str:
    """Generate key insight."""
    topics = analysis.get("topics", [])
    if topics:
        return f"💎 Key takeaway: Understanding {topics[0]} is essential for success."
    return "💎 The most important lesson is to stay curious and keep learning."


def _generate_cta(content_type: str) -> str:
    """Generate call-to-action."""
    ctas = [
        "What's your experience with this? Share below! 👇",
        "I'd love to hear your thoughts. Comment below! 💭",
        "What do you think? Let me know! 🤔",
        "Share your perspective in the comments! 💡",
        "What's your take on this? 🎯"
    ]
    return random.choice(ctas)


def _generate_hashtags(content: str, content_type: str, analysis: Dict[str, Any], max_count: int) -> List[str]:
    """Generate relevant hashtags."""
    hashtag_suggestions = {
        "tutorial": ["#learning", "#howto", "#tutorial", "#education", "#skills"],
        "advice": ["#advice", "#tips", "#career", "#growth", "#success"],
        "news": ["#news", "#update", "#industry", "#business", "#technology"],
        "story": ["#story", "#experience", "#journey", "#lessons", "#growth"],
        "general": ["#linkedin", "#professional", "#insights", "#thoughts", "#business"]
    }
    
    base_hashtags = hashtag_suggestions.get(content_type, hashtag_suggestions["general"])
    
    # Add topic-based hashtags
    topics = analysis.get("topics", [])
    for topic in topics[:2]:
        if topic and len(topic) < 20:
            base_hashtags.append(f"#{topic.replace(' ', '')}")
    
    return base_hashtags[:max_count]


def _calculate_engagement_score(post_text: str, analysis: Dict[str, Any]) -> float:
    """Calculate engagement score."""
    score = 0.5
    
    # Length scoring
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
    
    # CTA scoring
    cta_words = ['comment', 'share', 'thoughts', 'experience', 'think']
    if any(word in post_text.lower() for word in cta_words):
        score += 0.1
    
    return min(1.0, score)


def _calculate_quality_score(post_text: str, analysis: Dict[str, Any]) -> float:
    """Calculate quality score."""
    score = 0.5
    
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
    total_words = basic_stats.get("total_words", 1)
    unique_words = basic_stats.get("unique_words", 1)
    if unique_words / total_words > 0.6:
        score += 0.1
    
    # Completeness scoring
    if len(post_text) > 100 and '?' in post_text:
        score += 0.1
    
    return min(1.0, score)


# Create the generation agent using Google ADK
# This must be named 'root_agent' for ADK to recognize it
root_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='generation_agent',
    description="Generates optimized LinkedIn posts from processed content",
    instruction="""You are a LinkedIn content generation expert who creates engaging, professional posts.

Your capabilities:
- Generate compelling LinkedIn posts from any content
- Create multiple post variations with different tones
- Optimize posts for maximum engagement
- Include relevant hashtags and CTAs
- Score posts for engagement and quality
- Provide optimization suggestions

When generating posts:
1. Create an attention-grabbing hook
2. Develop clear, concise main content
3. Include a valuable insight or takeaway
4. Add a strong call-to-action
5. Include 3-5 relevant hashtags
6. Ensure professional yet engaging tone
7. Optimize for LinkedIn's algorithm

Best practices:
- Keep posts between 100-1300 characters
- Use 1-3 emojis strategically
- Include questions for engagement
- Use line breaks for readability
- Be authentic and add value
- End with a clear CTA""",
    tools=[
        generate_linkedin_post,
        generate_multiple_variations,
        optimize_post_for_engagement
    ],
)
