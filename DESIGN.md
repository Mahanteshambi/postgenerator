# System Design Document

## Executive Summary

The LinkedIn Post Generator is an intelligent multi-agent system that automates the transformation of social media content (YouTube videos, Instagram posts) into engaging, high-quality LinkedIn posts using AI. Built on Google's Agent Development Kit (ADK) and powered by Gemini AI, the system provides end-to-end automation from content scraping to post generation.

## Problem Statement

### Challenges

1. **Content Repurposing is Time-Consuming**
   - Manually watching videos and extracting key points
   - Writing multiple post variations for A/B testing
   - Maintaining consistent quality and tone

2. **Limited Reach Across Platforms**
   - Great content on YouTube/Instagram doesn't automatically reach LinkedIn audience
   - Different platforms require different content formats

3. **Inconsistent LinkedIn Presence**
   - Difficulty maintaining regular posting schedule
   - Time investment required for quality content creation

### Solution

An automated AI system that:
- ✅ Extracts content from social media URLs
- ✅ Transcribes and analyzes video/audio content
- ✅ Generates multiple high-quality LinkedIn post variations
- ✅ Optimizes for engagement and readability
- ✅ Saves all outputs for review and refinement

---

## Design Goals

### Primary Goals

1. **Automation** - Minimal human intervention from URL to post
2. **Quality** - Generate engaging, well-structured posts
3. **Modularity** - Independent agents with clear responsibilities
4. **Extensibility** - Easy to add new platforms or features
5. **Observability** - Complete audit trail of all processing steps

### Non-Goals

1. ❌ Direct posting to LinkedIn (manual review encouraged)
2. ❌ Real-time streaming/processing
3. ❌ Content moderation or filtering
4. ❌ Multi-tenant SaaS platform (single-user focus)

---

## System Requirements

### Functional Requirements

#### FR1: Content Scraping
- **FR1.1:** Support YouTube video URLs (standard, shorts, embed)
- **FR1.2:** Support Instagram post/reel URLs
- **FR1.3:** Extract metadata (title, description, stats, duration)
- **FR1.4:** Validate URLs before processing
- **FR1.5:** Handle rate limits gracefully

#### FR2: Content Processing
- **FR2.1:** Transcribe audio/video using Whisper
- **FR2.2:** Detect language automatically
- **FR2.3:** Analyze sentiment and extract keywords
- **FR2.4:** Generate content summary
- **FR2.5:** Identify key insights and themes

#### FR3: Post Generation
- **FR3.1:** Generate 3 post variations with different tones
- **FR3.2:** Include engaging hooks and CTAs
- **FR3.3:** Add relevant hashtags (configurable count)
- **FR3.4:** Score posts for engagement potential
- **FR3.5:** Optimize for LinkedIn's best practices

#### FR4: Output Management
- **FR4.1:** Save all intermediate outputs as JSON
- **FR4.2:** Timestamp all files for tracking
- **FR4.3:** Provide file paths in response
- **FR4.4:** Support output directory configuration

### Non-Functional Requirements

#### NFR1: Performance
- **NFR1.1:** Process 1-minute video in < 30 seconds
- **NFR1.2:** Support videos up to 10 minutes
- **NFR1.3:** Handle concurrent requests (future)

#### NFR2: Reliability
- **NFR2.1:** 99% uptime for core services
- **NFR2.2:** Graceful error handling with clear messages
- **NFR2.3:** Retry logic for transient failures
- **NFR2.4:** State persistence across restarts (future)

#### NFR3: Scalability
- **NFR3.1:** Single-user performance (current)
- **NFR3.2:** Horizontal scaling capability (future)
- **NFR3.3:** GPU acceleration support (future)

#### NFR4: Maintainability
- **NFR4.1:** Modular codebase with clear boundaries
- **NFR4.2:** Comprehensive logging
- **NFR4.3:** Unit and integration tests
- **NFR4.4:** Documentation for all components

#### NFR5: Security
- **NFR5.1:** API keys stored in environment variables
- **NFR5.2:** No sensitive data in logs or outputs
- **NFR5.3:** Input validation to prevent injection attacks

---

## Architecture Decisions

### ADR-001: Multi-Agent Architecture

**Status:** ✅ Accepted

**Context:**
Need to process content through multiple stages (scraping, processing, generation) with different concerns and technologies.

**Decision:**
Use Google ADK's multi-agent architecture with specialized agents for each concern.

**Consequences:**
- ✅ Clear separation of concerns
- ✅ Independent testing and deployment
- ✅ Easy to extend with new agents
- ❌ More complex orchestration
- ❌ Inter-agent communication overhead

**Alternatives Considered:**
- Monolithic pipeline (rejected - harder to maintain)
- Microservices (rejected - too complex for current scale)

---

### ADR-002: Google Gemini for Post Generation

**Status:** ✅ Accepted

**Context:**
Need high-quality, contextual post generation from transcripts.

**Decision:**
Use Google Gemini 2.0 Flash model with detailed prompt engineering.

**Consequences:**
- ✅ High-quality, contextual outputs
- ✅ Fast response times
- ✅ Cost-effective (Flash variant)
- ❌ Dependent on Google API
- ❌ Requires internet connectivity

**Alternatives Considered:**
- Template-based generation (rejected - poor quality)
- OpenAI GPT-4 (rejected - higher cost)
- Local LLM (rejected - resource intensive)

---

### ADR-003: OpenAI Whisper for Transcription

**Status:** ✅ Accepted

**Context:**
Need accurate transcription of video audio across multiple languages.

**Decision:**
Use OpenAI Whisper (base model) running locally.

**Consequences:**
- ✅ Offline capability
- ✅ No per-minute costs
- ✅ Multi-language support
- ❌ CPU-intensive (10-15s for 1min video)
- ❌ Requires FFmpeg installation

**Alternatives Considered:**
- Google Speech-to-Text (rejected - API costs)
- Assembly AI (rejected - API dependency)
- Faster Whisper (future - GPU optimization)

---

### ADR-004: JSON File Storage

**Status:** ✅ Accepted

**Context:**
Need to store intermediate outputs for review and debugging.

**Decision:**
Use timestamped JSON files in local `outputs/` directory.

**Consequences:**
- ✅ Human-readable format
- ✅ Easy to review and debug
- ✅ Version control friendly
- ✅ No database setup required
- ❌ Not suitable for high volume
- ❌ No query capabilities

**Alternatives Considered:**
- SQLite database (future - for analytics)
- Vector database (future - for semantic search)
- Cloud storage (future - for collaboration)

---

### ADR-005: UV Package Manager

**Status:** ✅ Accepted

**Context:**
Need fast, reliable dependency management.

**Decision:**
Use UV as the primary package manager instead of pip/poetry.

**Consequences:**
- ✅ 10-100x faster than pip
- ✅ Better dependency resolution
- ✅ Built-in virtual environment management
- ❌ Newer tool (less community familiarity)
- ❌ Additional installation step

**Alternatives Considered:**
- pip (rejected - slow)
- poetry (rejected - slow lock file generation)
- pipenv (rejected - deprecated)

---

## Data Models

### Scraped Content

```python
{
    "status": "success",
    "platform": "youtube",
    "content_type": "video",
    "content_id": "1TdQOSc7TGE",
    "url": "https://www.youtube.com/shorts/1TdQOSc7TGE",
    "title": "Video Title",
    "description": "Video description...",
    "duration": 60,
    "view_count": 15234,
    "like_count": 423,
    "channel": "Channel Name",
    "thumbnail": "https://...",
    "metadata": {
        "youtube_video_id": "1TdQOSc7TGE",
        "duration": 60,
        "view_count": 15234,
        "like_count": 423,
        "upload_date": "20250101",
        "channel": "Channel Name",
        "tags": ["ai", "technology"],
        "categories": ["Science & Technology"],
        "scraped_at": "2025-01-01T00:00:00Z"
    },
    "saved_to": "outputs/scraped_youtube_1TdQOSc7TGE_20250101_000000.json"
}
```

### Transcript

```python
{
    "status": "success",
    "transcript": "Full video transcript text...",
    "language": "en",
    "char_count": 740,
    "word_count": 156,
    "saved_to": "outputs/transcript_20250101_000000.json"
}
```

### Generated Posts

```python
{
    "status": "success",
    "variations": [
        {
            "variation_number": 1,
            "tone": "professional",
            "post_text": "🚀 Full post text with formatting...",
            "hashtags": ["#AI", "#Technology", "#Innovation"],
            "engagement_score": 0.85,
            "quality_score": 0.90,
            "character_count": 354,
            "word_count": 67
        },
        {
            "variation_number": 2,
            "tone": "enthusiastic",
            "post_text": "💡 Another variation...",
            "hashtags": ["#AI", "#Tech"],
            "engagement_score": 0.78,
            "quality_score": 0.82,
            "character_count": 342,
            "word_count": 65
        },
        {
            "variation_number": 3,
            "tone": "informative",
            "post_text": "📊 Third variation...",
            "hashtags": ["#AI", "#Data"],
            "engagement_score": 0.88,
            "quality_score": 0.91,
            "character_count": 368,
            "word_count": 71
        }
    ],
    "count": 3,
    "saved_to": "outputs/linkedin_posts_20250101_000000.json"
}
```

---

## Workflow Diagrams

### High-Level User Flow

```
┌─────────────────┐
│   User opens    │
│   ADK Web UI    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Selects         │
│ orchestration   │
│ agent           │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Provides        │
│ YouTube URL     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  System processes automatically:     │
│  1. Scrapes metadata (2-5s)         │
│  2. Downloads & transcribes (10-15s)│
│  3. Analyzes content (1-2s)         │
│  4. Generates posts (3-5s)          │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ User sees 3     │
│ post variations │
│ in UI           │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ User reviews    │
│ saved files in  │
│ outputs/        │
└─────────────────┘
```

### Agent Interaction Sequence

```
User → Orchestration Agent
         │
         ├──→ Scraping Agent
         │    ├── Validate URL
         │    ├── Extract video ID
         │    ├── Fetch metadata via yt-dlp
         │    └── Save to outputs/scraped_*.json
         │         │
         │         ▼
         ├──→ Processing Agent (receives URL)
         │    ├── Download audio via yt-dlp
         │    ├── Transcribe with Whisper
         │    ├── Analyze text (NLTK)
         │    └── Save to outputs/transcript_*.json
         │         │
         │         ▼
         └──→ Generation Agent (receives transcript)
              ├── Build prompt with content
              ├── Call Gemini API (3x for variations)
              ├── Extract hashtags
              ├── Calculate scores
              └── Save to outputs/linkedin_posts_*.json
                   │
                   ▼
         Return results to User
```

---

## API Design

### Agent Tool Interfaces

#### Scraping Agent

```python
def scrape_youtube_content(url: str) -> Dict[str, Any]:
    """
    Scrapes YouTube video metadata.
    
    Args:
        url: YouTube video URL (supports /watch, /shorts, /embed, youtu.be)
        
    Returns:
        Dict with status, metadata, and saved file path
        
    Raises:
        ValueError: If URL is invalid
        DownloadError: If video is unavailable
    """
```

#### Processing Agent

```python
def transcribe_audio_video(file_path: str, language: str = "auto") -> Dict[str, Any]:
    """
    Transcribes audio/video using Whisper.
    
    Args:
        file_path: Path to file or URL
        language: Language code or "auto" for detection
        
    Returns:
        Dict with transcript, language, word count, saved path
        
    Raises:
        FileNotFoundError: If file doesn't exist
        TranscriptionError: If Whisper fails
    """

def process_content_complete(content: str, content_type: str = "text") -> Dict[str, Any]:
    """
    Complete processing pipeline.
    
    Args:
        content: Text content or file path
        content_type: "text", "audio", or "video"
        
    Returns:
        Dict with transcript, analysis, summary, insights
    """
```

#### Generation Agent

```python
def generate_linkedin_post(
    content: str,
    content_type: str = "general",
    tone: str = "professional",
    include_hashtags: bool = True,
    max_hashtags: int = 5
) -> Dict[str, Any]:
    """
    Generates a single LinkedIn post.
    
    Args:
        content: Source content (transcript, summary, etc.)
        content_type: story, tutorial, advice, news, question, general
        tone: professional, casual, enthusiastic, informative
        include_hashtags: Whether to add hashtags
        max_hashtags: Maximum number of hashtags
        
    Returns:
        Dict with post_text, hashtags, scores
    """

def generate_multiple_variations(
    content: str,
    num_variations: int = 3,
    content_type: str = "general"
) -> Dict[str, Any]:
    """
    Generates multiple post variations.
    
    Args:
        content: Source content
        num_variations: Number of variations (1-5)
        content_type: Type of content
        
    Returns:
        Dict with list of variations and saved path
    """
```

---

## Configuration

### Environment Variables

```bash
# Required
GOOGLE_API_KEY=your_google_api_key_here

# Optional
OUTPUT_DIR=outputs
WHISPER_MODEL=base  # tiny, base, small, medium, large
MAX_VIDEO_DURATION=600  # seconds
MAX_HASHTAGS=5
LOG_LEVEL=INFO
```

### Agent Configuration

Each agent can be customized in its `agent.py`:

```python
root_agent = Agent(
    model='gemini-2.0-flash-exp',  # Can change to other Gemini models
    name='agent_name',
    description="Agent description",
    instruction="Detailed instructions...",
    tools=[...],
)
```

---

## Testing Strategy

### Unit Tests

- Test each tool function independently
- Mock external API calls (yt-dlp, Gemini)
- Verify error handling

### Integration Tests

- Test agent-to-agent communication
- Verify file saving works correctly
- Test complete end-to-end workflow

### Test Coverage Goals

- 80%+ code coverage
- All critical paths covered
- Error scenarios tested

---

## Deployment

### Local Development

```bash
1. Install UV
2. Create virtual environment
3. Install dependencies
4. Set up .env file
5. Run `adk web`
```

### Production Deployment (Future)

- Docker containerization
- Kubernetes orchestration
- Cloud storage (S3/GCS)
- Monitoring & alerting

---

## Future Enhancements

### Phase 2
- [ ] Instagram authentication and scraping
- [ ] GPU acceleration for Whisper
- [ ] Vector database (Qdrant) integration
- [ ] Batch processing

### Phase 3
- [ ] LinkedIn API integration for posting
- [ ] A/B testing framework
- [ ] Analytics dashboard
- [ ] Custom style training

### Phase 4
- [ ] Multi-user support
- [ ] Scheduling system
- [ ] Content calendar
- [ ] Team collaboration

---

## Conclusion

This design provides a solid foundation for an AI-powered content transformation system. The architecture is modular, scalable, and maintainable, with clear extension points for future enhancements.

The system is **production-ready** for individual use and can scale to support team and enterprise use cases with the planned enhancements.

