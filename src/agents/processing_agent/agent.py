"""Content processing agent with Whisper integration using Google ADK."""

import asyncio
import json
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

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

import openai
import whisper
from google.adk.agents.llm_agent import Agent
from loguru import logger

from linkedinpost.utils.text_processor import TextProcessor

# Download required NLTK data
import nltk
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    logger.info("Downloading NLTK punkt data...")
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    logger.info("Downloading NLTK punkt_tab data...")
    nltk.download('punkt_tab', quiet=True)

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    logger.info("Downloading NLTK stopwords data...")
    nltk.download('stopwords', quiet=True)

try:
    nltk.data.find('sentiment/vader_lexicon.zip')
except LookupError:
    logger.info("Downloading NLTK vader_lexicon data...")
    nltk.download('vader_lexicon', quiet=True)

# Global Whisper model instance
_whisper_model = None
_text_processor = TextProcessor()

# Create output directory
project_root_dir = Path(__file__).parent.parent.parent.parent
output_dir = project_root_dir / "outputs"
output_dir.mkdir(exist_ok=True)


def transcribe_audio_video(file_path: str, language: str = "auto") -> Dict[str, Any]:
    """
    Transcribes audio or video files using Whisper.
    
    Args:
        file_path: Path to the audio/video file or URL
        language: Language code (default: auto-detect)
        
    Returns:
        Dictionary containing transcript and metadata
    """
    global _whisper_model
    
    temp_file = None
    try:
        logger.info(f"Transcribing file: {file_path}")
        
        # Check if it's a URL (YouTube, etc.)
        is_url = file_path.startswith(('http://', 'https://', 'www.'))
        
        if is_url:
            logger.info("Detected URL, downloading audio...")
            import yt_dlp
            
            # Create temporary file for audio
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            temp_file.close()
            
            # Download audio using yt-dlp
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': temp_file.name.replace('.mp3', ''),
                'quiet': True,
                'no_warnings': True,
            }
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([file_path])
                    
                # The actual file will have .mp3 extension added by yt-dlp
                audio_file = temp_file.name
                logger.info(f"Audio downloaded to: {audio_file}")
            except Exception as e:
                error_msg = f"Failed to download audio from URL: {str(e)}"
                logger.error(error_msg)
                return {"status": "error", "message": error_msg}
        else:
            audio_file = file_path
        
        # Load Whisper model if not already loaded
        if _whisper_model is None:
            logger.info("Loading Whisper model...")
            _whisper_model = whisper.load_model("base")
        
        # Transcribe
        logger.info(f"Transcribing audio file: {audio_file}")
        result = _whisper_model.transcribe(audio_file, language=None if language == "auto" else language)
        
        transcript = result["text"].strip()
        detected_language = result.get("language", "unknown")
        
        logger.info(f"Transcription complete: {len(transcript)} characters, language: {detected_language}")
        
        result = {
            "status": "success",
            "transcript": transcript,
            "language": detected_language,
            "char_count": len(transcript),
            "word_count": len(transcript.split())
        }
        
        # Save transcript to file
        import json
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"transcript_{timestamp}.json"
        filepath = output_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        result['saved_to'] = str(filepath)
        logger.info(f"Transcript saved to: {filepath}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error transcribing file: {e}")
        return {"status": "error", "message": str(e)}
    finally:
        # Clean up temporary file
        if temp_file and is_url:
            try:
                import os
                if os.path.exists(temp_file.name):
                    os.unlink(temp_file.name)
                # Also try to remove the .mp3 version
                mp3_file = temp_file.name
                if os.path.exists(mp3_file):
                    os.unlink(mp3_file)
            except Exception as e:
                logger.warning(f"Failed to clean up temporary file: {e}")


def analyze_text_content(text: str) -> Dict[str, Any]:
    """
    Analyzes text content for sentiment, keywords, and insights.
    
    Args:
        text: Text content to analyze
        
    Returns:
        Dictionary containing analysis results
    """
    try:
        logger.info(f"Analyzing text content: {len(text)} characters")
        
        # Use text processor for analysis
        analysis = _text_processor.analyze_text(text)
        
        # Extract key information
        result = {
            "status": "success",
            "word_count": analysis.get("basic_stats", {}).get("total_words", 0),
            "sentence_count": analysis.get("basic_stats", {}).get("total_sentences", 0),
            "sentiment": analysis.get("sentiment", {}),
            "keywords": analysis.get("keywords", [])[:10],
            "topics": analysis.get("topics", [])[:5],
            "readability": analysis.get("readability", {}),
            "language_features": analysis.get("language_features", {})
        }
        
        logger.info(f"Analysis complete: {result['word_count']} words, sentiment: {result['sentiment'].get('label', 'unknown')}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error analyzing text: {e}")
        return {"status": "error", "message": str(e)}


def summarize_text(text: str, max_length: int = 200) -> Dict[str, Any]:
    """
    Generates a summary of the text content.
    
    Args:
        text: Text to summarize
        max_length: Maximum length of summary in characters
        
    Returns:
        Dictionary containing summary
    """
    try:
        logger.info(f"Summarizing text: {len(text)} characters")
        
        # Use text processor for summarization
        summary = _text_processor.summarize_text(text, max_length)
        
        result = {
            "status": "success",
            "summary": summary,
            "original_length": len(text),
            "summary_length": len(summary),
            "compression_ratio": len(summary) / len(text) if len(text) > 0 else 0
        }
        
        logger.info(f"Summarization complete: {len(summary)} characters (compression: {result['compression_ratio']:.2%})")
        
        return result
        
    except Exception as e:
        logger.error(f"Error summarizing text: {e}")
        return {"status": "error", "message": str(e)}


def extract_content_insights(text: str) -> Dict[str, Any]:
    """
    Extracts insights from content including themes, engagement potential, and recommendations.
    
    Args:
        text: Text content to extract insights from
        
    Returns:
        Dictionary containing insights
    """
    try:
        logger.info(f"Extracting insights from text: {len(text)} characters")
        
        # Use text processor for insight extraction
        insights = _text_processor.extract_insights(text)
        
        result = {
            "status": "success",
            "content_type": insights.get("content_type", "general"),
            "engagement_potential": insights.get("engagement_potential", "medium"),
            "key_themes": insights.get("key_themes", []),
            "sentiment_summary": insights.get("sentiment_summary", "neutral"),
            "complexity_level": insights.get("complexity_level", "standard"),
            "word_diversity": insights.get("word_diversity", 0.0),
            "call_to_action_present": insights.get("call_to_action_present", False)
        }
        
        logger.info(f"Insights extracted: type={result['content_type']}, engagement={result['engagement_potential']}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error extracting insights: {e}")
        return {"status": "error", "message": str(e)}


def process_content_complete(content: str, content_type: str = "text") -> Dict[str, Any]:
    """
    Complete content processing pipeline: transcription (if needed), analysis, summarization, and insights.
    
    Args:
        content: Content to process (text or file path for audio/video)
        content_type: Type of content ("text", "audio", "video")
        
    Returns:
        Dictionary containing all processing results
    """
    try:
        logger.info(f"Processing content (type: {content_type})")
        
        # Step 1: Transcription (if audio/video)
        transcript = None
        if content_type in ["audio", "video"]:
            transcribe_result = transcribe_audio_video(content)
            if transcribe_result["status"] == "success":
                transcript = transcribe_result["transcript"]
            else:
                return transcribe_result
        else:
            transcript = content
        
        if not transcript:
            return {"status": "error", "message": "No transcript available"}
        
        # Step 2: Analysis
        analysis = analyze_text_content(transcript)
        
        # Step 3: Summarization
        summary_result = summarize_text(transcript)
        
        # Step 4: Insights
        insights = extract_content_insights(transcript)
        
        result = {
            "status": "success",
            "transcript": transcript,
            "analysis": analysis,
            "summary": summary_result.get("summary", ""),
            "insights": insights,
            "processing_complete": True
        }
        
        logger.info("Content processing complete")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in complete content processing: {e}")
        return {"status": "error", "message": str(e)}


# Create the processing agent using Google ADK
# This must be named 'root_agent' for ADK to recognize it
root_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='processing_agent',
    description="Processes scraped content with transcription, analysis, and summarization",
    instruction="""You are a content processing assistant that analyzes and transforms raw content.

Your capabilities:
- Transcribe audio and video files using Whisper
- Analyze text for sentiment, keywords, and topics
- Generate concise summaries
- Extract key insights and themes
- Assess engagement potential
- Identify content type and complexity

When processing content:
1. Determine if transcription is needed
2. Perform comprehensive text analysis
3. Generate a clear, concise summary
4. Extract actionable insights
5. Provide recommendations for content optimization

Always provide detailed analysis and clear, actionable insights.""",
    tools=[
        transcribe_audio_video,
        analyze_text_content,
        summarize_text,
        extract_content_insights,
        process_content_complete
    ],
)
