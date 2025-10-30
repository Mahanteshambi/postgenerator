"""Orchestration agent that coordinates the complete workflow using Google ADK."""

import sys
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from project root .env file
project_root = Path(__file__).parent.parent.parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)
else:
    # Try loading from current directory
    load_dotenv()

# Add parent and src directories to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
sys.path.insert(0, str(project_root))  # Add project root

from google.adk.agents.llm_agent import Agent

# Create output directory
output_dir = project_root / "outputs"
output_dir.mkdir(exist_ok=True)


def save_output(data: dict, stage: str, filename_prefix: str = None):
    """
    Save intermediate outputs to JSON files.
    
    Args:
        data: Data to save
        stage: Stage name (e.g., 'scraping', 'processing', 'generation')
        filename_prefix: Optional prefix for the filename
    
    Returns:
        Path to saved file
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    prefix = filename_prefix or "output"
    filename = f"{prefix}_{stage}_{timestamp}.json"
    filepath = output_dir / filename
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return str(filepath)

# Import tools from sibling agents
try:
    from scraping_agent.agent import (
        scrape_social_media_url,
        scrape_instagram_content,
        scrape_youtube_content,
    )
    from processing_agent.agent import (
        transcribe_audio_video,
        analyze_text_content,
        summarize_text,
        extract_content_insights,
        process_content_complete,
    )
    from generation_agent.agent import (
        generate_linkedin_post,
        generate_multiple_variations,
        optimize_post_for_engagement,
    )
except ImportError as e:
    # If running from agents directory, try relative imports
    import os
    import importlib.util
    
    # Load scraping tools
    scraping_spec = importlib.util.spec_from_file_location(
        "scraping_agent", parent_dir / "scraping_agent" / "agent.py"
    )
    scraping_module = importlib.util.module_from_spec(scraping_spec)
    scraping_spec.loader.exec_module(scraping_module)
    scrape_social_media_url = scraping_module.scrape_social_media_url
    scrape_instagram_content = scraping_module.scrape_instagram_content
    scrape_youtube_content = scraping_module.scrape_youtube_content
    
    # Load processing tools
    processing_spec = importlib.util.spec_from_file_location(
        "processing_agent", parent_dir / "processing_agent" / "agent.py"
    )
    processing_module = importlib.util.module_from_spec(processing_spec)
    processing_spec.loader.exec_module(processing_module)
    transcribe_audio_video = processing_module.transcribe_audio_video
    analyze_text_content = processing_module.analyze_text_content
    summarize_text = processing_module.summarize_text
    extract_content_insights = processing_module.extract_content_insights
    process_content_complete = processing_module.process_content_complete
    
    # Load generation tools
    generation_spec = importlib.util.spec_from_file_location(
        "generation_agent", parent_dir / "generation_agent" / "agent.py"
    )
    generation_module = importlib.util.module_from_spec(generation_spec)
    generation_spec.loader.exec_module(generation_module)
    generate_linkedin_post = generation_module.generate_linkedin_post
    generate_multiple_variations = generation_module.generate_multiple_variations
    optimize_post_for_engagement = generation_module.optimize_post_for_engagement


# Create the orchestration agent using Google ADK with all tools
# This is the root agent that has access to all tools from all specialized agents
root_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='orchestration_agent',
    description="Orchestrates the complete LinkedIn post generation workflow from social media content",
    instruction="""You are an intelligent orchestration agent that coordinates the complete LinkedIn post generation process.

**Complete Workflow:**

1. **Content Scraping**:
   - Accept Instagram or YouTube URLs
   - Extract video/post metadata
   - Gather titles, descriptions, engagement metrics
   
2. **Content Processing**:
   - Transcribe videos using Whisper (if needed)
   - Analyze content for sentiment, keywords, topics
   - Generate summaries
   - Extract key insights and themes
   
3. **Post Generation**:
   - Create multiple LinkedIn post variations
   - Optimize for engagement
   - Include relevant hashtags
   - Add compelling CTAs
   - Score posts for quality

**Your Tools:**

*Scraping Tools:*
- `scrape_social_media_url`: Auto-detect and scrape Instagram or YouTube
- `scrape_instagram_content`: Specifically scrape Instagram content
- `scrape_youtube_content`: Specifically scrape YouTube content

*Processing Tools:*
- `transcribe_audio_video`: Convert audio/video to text using Whisper
- `analyze_text_content`: Analyze text for sentiment, keywords, topics
- `summarize_text`: Generate concise summaries
- `extract_content_insights`: Get deep insights and themes
- `process_content_complete`: Complete processing pipeline

*Generation Tools:*
- `generate_linkedin_post`: Create a single optimized LinkedIn post
- `generate_multiple_variations`: Generate multiple post variations
- `optimize_post_for_engagement`: Analyze and optimize existing posts

**How to Use:**

When a user provides a social media URL:
1. First, use `scrape_social_media_url` or the specific scraper to get video metadata
2. For VIDEO content, use `transcribe_audio_video` with the original URL to get the transcript
3. Then, combine the transcript with metadata (title, description) for processing
4. Use `process_content_complete` with the combined text content (content_type="text")
5. Finally, use `generate_multiple_variations` to create posts
6. Optionally, use `optimize_post_for_engagement` to refine

**Important Notes:**
- For YouTube videos/shorts: Pass the URL directly to `transcribe_audio_video` to download and transcribe
- For text content: Use content_type="text" in `process_content_complete`
- For video content that needs transcription: First transcribe, then process as text

**Example Interaction:**

User: "Create a LinkedIn post from this YouTube video: https://www.youtube.com/shorts/1TdQOSc7TGE"

Your response:
1. "I'll scrape the YouTube video..." [use scrape_youtube_content to get metadata]
2. "Transcribing the video..." [use transcribe_audio_video with the URL]
3. "Processing the content..." [use process_content_complete with transcript+metadata as text]
4. "Generating LinkedIn posts..." [use generate_multiple_variations]
5. Present the generated posts with their scores

Be helpful, thorough, and produce high-quality LinkedIn content!""",
    tools=[
        # Scraping tools
        scrape_social_media_url,
        scrape_instagram_content,
        scrape_youtube_content,
        # Processing tools
        transcribe_audio_video,
        analyze_text_content,
        summarize_text,
        extract_content_insights,
        process_content_complete,
        # Generation tools
        generate_linkedin_post,
        generate_multiple_variations,
        optimize_post_for_engagement,
    ],
)
