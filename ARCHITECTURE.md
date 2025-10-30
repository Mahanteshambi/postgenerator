# System Architecture

## Overview

The LinkedIn Post Generator is a **multi-agent AI system** built using Google's Agent Development Kit (ADK). It follows a modular, event-driven architecture where specialized agents collaborate to transform social media content into engaging LinkedIn posts.

## High-Level Architecture

```
┌────────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERFACE                                     │
│                         (Google ADK Web Interface)                              │
│                                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                    │
│  │  Input URL   │───▶│   Process    │───▶│ View Results │                    │
│  │  (YouTube/   │    │              │    │  (3 Post     │                    │
│  │  Instagram)  │    │              │    │  Variations) │                    │
│  └──────────────┘    └──────────────┘    └──────────────┘                    │
└─────────────────────────────────┬──────────────────────────────────────────────┘
                                  │
                                  │ HTTP/WebSocket
                                  │
┌─────────────────────────────────▼──────────────────────────────────────────────┐
│                         ORCHESTRATION AGENT                                     │
│                        (Gemini 2.0 Flash Model)                                 │
│                                                                                 │
│  Responsibilities:                                                              │
│  • Coordinate complete workflow                    Tools:                       │
│  • Route requests to specialized agents            • All agent tools            │
│  • Manage inter-agent communication                • File I/O                   │
│  • Handle errors and implement retry logic         • State management           │
│  • Save intermediate outputs to JSON files                                      │
│  • Return final results to user                                                 │
└──────────────────┬──────────────────┬──────────────────┬───────────────────────┘
                   │                  │                  │
                   │                  │                  │
    ┌──────────────▼────────┐  ┌──────▼──────────┐  ┌───▼────────────────────┐
    │                        │  │                 │  │                        │
    │   SCRAPING AGENT       │  │ PROCESSING      │  │  GENERATION AGENT      │
    │  (Content Extraction)  │  │     AGENT       │  │  (Post Creation)       │
    │                        │  │ (Transcription  │  │                        │
    │  Tools:                │  │  & Analysis)    │  │  Tools:                │
    │  • scrape_youtube      │  │                 │  │  • generate_post       │
    │  • scrape_instagram    │  │  Tools:         │  │  • generate_variations │
    │  • scrape_social_url   │  │  • transcribe   │  │  • optimize_engagement │
    │                        │  │  • analyze_text │  │                        │
    │  Tech:                 │  │  • summarize    │  │  Tech:                 │
    │  • yt-dlp              │  │  • extract_insights│ │ • Gemini 2.0 Flash   │
    │  • instaloader         │  │                 │  │  • Prompt Engineering  │
    │  • URL parsing         │  │  Tech:          │  │  • Text Analysis       │
    │                        │  │  • OpenAI Whisper│ │                        │
    │  Output:               │  │  • NLTK         │  │  Output:               │
    │  scraped_*.json        │  │  • TextStat     │  │  linkedin_posts_*.json │
    │                        │  │  • FFmpeg       │  │                        │
    │                        │  │                 │  │                        │
    │                        │  │  Output:        │  │                        │
    │                        │  │  transcript_*.json│ │                       │
    └────────────┬───────────┘  └────────┬────────┘  └───────────┬────────────┘
                 │                       │                        │
                 │                       │                        │
                 └───────────────┬───────┴────────────────────────┘
                                 │
                                 │ All agents save outputs
                                 │
                      ┌──────────▼──────────┐
                      │                     │
                      │  STORAGE LAYER      │
                      │                     │
                      │  ┌───────────────┐  │
                      │  │ File System   │  │
                      │  │ (JSON Files)  │  │
                      │  │               │  │
                      │  │ outputs/      │  │
                      │  │ ├─ scraped_*  │  │
                      │  │ ├─ transcript*│  │
                      │  │ └─ posts_*    │  │
                      │  └───────────────┘  │
                      │                     │
                      │  Future:            │
                      │  ┌───────────────┐  │
                      │  │ Qdrant Vector │  │
                      │  │   Database    │  │
                      │  └───────────────┘  │
                      │  ┌───────────────┐  │
                      │  │  PostgreSQL   │  │
                      │  │   Database    │  │
                      │  └───────────────┘  │
                      └─────────────────────┘

═══════════════════════════════════════════════════════════════════════════════

                            EXTERNAL DEPENDENCIES

┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  YouTube API     │  │  Instagram API   │  │  Google Gemini   │
│  (via yt-dlp)    │  │  (via instaloader)│ │  API (Generative │
│                  │  │                  │  │  AI)             │
└──────────────────┘  └──────────────────┘  └──────────────────┘

┌──────────────────┐  ┌──────────────────┐
│  OpenAI Whisper  │  │     FFmpeg       │
│  (Local Model)   │  │  (Audio Extract) │
└──────────────────┘  └──────────────────┘
```

## Agent Details

### 1. Orchestration Agent

**Purpose:** Central coordinator that manages the complete workflow

**Responsibilities:**
- Accepts user input (social media URLs)
- Routes requests to appropriate specialized agents
- Manages data flow between agents
- Handles errors and retries
- Saves intermediate outputs
- Returns final results to user

**Tools Available:**
- All tools from scraping, processing, and generation agents
- File I/O for saving outputs
- State management

**Technology:**
- Google ADK Agent
- Gemini 2.0 Flash model
- Python 3.10+

---

### 2. Scraping Agent

**Purpose:** Extract content metadata from social media platforms

**Capabilities:**
- YouTube video/shorts scraping
- Instagram post/reel scraping (planned)
- URL validation and parsing
- Metadata extraction

**Data Extracted:**
- Video/Post title
- Description
- Duration
- View count, like count
- Channel/Author information
- Upload date
- Tags and categories
- Thumbnail URLs

**Tools:**
```python
- scrape_youtube_content(url: str) -> Dict
- scrape_instagram_content(url: str) -> Dict
- scrape_social_media_url(url: str, platform: Optional[str]) -> Dict
```

**Technology Stack:**
- yt-dlp for YouTube
- Instaloader for Instagram (planned)
- Regular expressions for URL parsing

**Output:** `outputs/scraped_youtube_{video_id}_{timestamp}.json`

---

### 3. Processing Agent

**Purpose:** Transform raw content into structured, analyzable data

**Capabilities:**
- Audio/Video transcription
- Text analysis and sentiment detection
- Keyword extraction
- Content summarization
- Insight generation

**Processing Pipeline:**
```
Video URL → Download Audio → Transcribe → Analyze → Summarize → Extract Insights
```

**Tools:**
```python
- transcribe_audio_video(file_path: str, language: str) -> Dict
- analyze_text_content(text: str) -> Dict
- summarize_text(text: str, max_length: int) -> Dict
- extract_content_insights(text: str) -> Dict
- process_content_complete(content: str, content_type: str) -> Dict
```

**Technology Stack:**
- OpenAI Whisper (base model) for transcription
- NLTK for text processing
- TextStat for readability analysis
- FFmpeg for audio extraction
- yt-dlp for audio download

**Output:** `outputs/transcript_{timestamp}.json`

---

### 4. Generation Agent

**Purpose:** Create high-quality LinkedIn posts from processed content

**Capabilities:**
- AI-powered post generation using Gemini 2.0
- Multiple tone variations (professional, casual, enthusiastic)
- Hashtag generation
- Engagement optimization
- Quality scoring

**Generation Process:**
```
Transcript + Metadata → AI Prompt Engineering → Gemini 2.0 → Post Generation
                                                           ↓
                                           Scoring & Optimization
                                                           ↓
                                              Multiple Variations
```

**Tools:**
```python
- generate_linkedin_post(content: str, content_type: str, tone: str) -> Dict
- generate_multiple_variations(content: str, num_variations: int) -> Dict
- optimize_post_for_engagement(post_text: str) -> Dict
```

**Post Structure:**
1. **Hook** - Attention-grabbing opening
2. **Main Content** - Key insights and value
3. **Insight/Takeaway** - Core message
4. **Call-to-Action** - Engagement driver
5. **Hashtags** - Discoverability

**Technology Stack:**
- Google Gemini 2.0 Flash model
- Custom prompt engineering
- Text analysis utilities

**Output:** `outputs/linkedin_posts_{timestamp}.json`

---

## Detailed Data Flow & Sequence Diagram

```
USER                ORCHESTRATION          SCRAPING            PROCESSING          GENERATION
 │                      AGENT                AGENT               AGENT               AGENT
 │                        │                    │                   │                   │
 │   1. Submit URL        │                    │                   │                   │
 ├───────────────────────▶│                    │                   │                   │
 │                        │                    │                   │                   │
 │                        │ 2. Request scrape  │                   │                   │
 │                        ├───────────────────▶│                   │                   │
 │                        │                    │                   │                   │
 │                        │                    │ 3. Validate URL   │                   │
 │                        │                    │ & Extract ID      │                   │
 │                        │                    │                   │                   │
 │                        │                    │ 4. Fetch metadata │                   │
 │                        │                    │    via yt-dlp     │                   │
 │                        │                    │                   │                   │
 │                        │                    │ 5. Save to        │                   │
 │                        │                    │    outputs/       │                   │
 │                        │                    │    scraped_*.json │                   │
 │                        │                    │                   │                   │
 │                        │ 6. Return metadata │                   │                   │
 │                        │◀───────────────────┤                   │                   │
 │                        │   (title, desc,    │                   │                   │
 │                        │    duration, etc)  │                   │                   │
 │                        │                    │                   │                   │
 │                        │ 7. Request transcribe (with URL)        │                   │
 │                        ├────────────────────────────────────────▶│                   │
 │                        │                    │                   │                   │
 │                        │                    │                   │ 8. Download audio │
 │                        │                    │                   │    via yt-dlp     │
 │                        │                    │                   │                   │
 │                        │                    │                   │ 9. Transcribe     │
 │                        │                    │                   │    with Whisper   │
 │                        │                    │                   │    (10-15s)       │
 │                        │                    │                   │                   │
 │                        │                    │                   │ 10. Analyze text  │
 │                        │                    │                   │     (NLTK)        │
 │                        │                    │                   │                   │
 │                        │                    │                   │ 11. Save to       │
 │                        │                    │                   │     outputs/      │
 │                        │                    │                   │     transcript*   │
 │                        │                    │                   │                   │
 │                        │ 12. Return transcript & analysis        │                   │
 │                        │◀────────────────────────────────────────┤                   │
 │                        │    (full text, keywords, sentiment)     │                   │
 │                        │                    │                   │                   │
 │                        │ 13. Request post generation              │                   │
 │                        │    (transcript + metadata)               │                   │
 │                        ├──────────────────────────────────────────────────────────────▶│
 │                        │                    │                   │                   │
 │                        │                    │                   │                   │ 14. Build prompt
 │                        │                    │                   │                   │     with content
 │                        │                    │                   │                   │
 │                        │                    │                   │                   │ 15. Call Gemini
 │                        │                    │                   │                   │     API (3x for
 │                        │                    │                   │                   │     variations)
 │                        │                    │                   │                   │     (3-5s each)
 │                        │                    │                   │                   │
 │                        │                    │                   │                   │ 16. Extract
 │                        │                    │                   │                   │     hashtags
 │                        │                    │                   │                   │
 │                        │                    │                   │                   │ 17. Calculate
 │                        │                    │                   │                   │     scores
 │                        │                    │                   │                   │
 │                        │                    │                   │                   │ 18. Save to
 │                        │                    │                   │                   │     outputs/
 │                        │                    │                   │                   │     posts_*.json
 │                        │                    │                   │                   │
 │                        │ 19. Return 3 post variations with scores│                   │
 │                        │◀──────────────────────────────────────────────────────────────┤
 │                        │    (posts, hashtags, engagement_score,  │                   │
 │                        │     quality_score)                      │                   │
 │                        │                    │                   │                   │
 │  20. Display results   │                    │                   │                   │
 │◀───────────────────────┤                    │                   │                   │
 │   (3 variations +      │                    │                   │                   │
 │    file paths)         │                    │                   │                   │
 │                        │                    │                   │                   │

═══════════════════════════════════════════════════════════════════════════════════════

                              STORAGE TIMELINE

Time    Action                              File Created
────────────────────────────────────────────────────────────────────────────────
0s      User submits URL
2-5s    Scraping complete                   outputs/scraped_youtube_*.json
        ├─ Video metadata                   ├─ title, description
        ├─ Statistics                       ├─ views, likes, duration
        └─ Channel info                     └─ channel name, upload date

5-20s   Transcription complete              outputs/transcript_*.json
        ├─ Full transcript                  ├─ text (740 chars)
        ├─ Language detection               ├─ language: "en"
        └─ Word count                       └─ word_count: 156

25-30s  Post generation complete            outputs/linkedin_posts_*.json
        ├─ 3 variations                     ├─ professional tone
        ├─ Hashtags                         ├─ enthusiastic tone
        ├─ Engagement scores                └─ informative tone
        └─ Quality scores
```

## Storage Architecture

### File System Storage

```
outputs/
├── scraped_youtube_{video_id}_{timestamp}.json
│   └── Video metadata, stats, description
│
├── transcript_{timestamp}.json
│   └── Full transcription, language, word count
│
└── linkedin_posts_{timestamp}.json
    └── All variations with scores
```

**Benefits:**
- Easy to review and debug
- Version control friendly
- Human-readable JSON format
- Timestamped for tracking

### Future: Vector Database (Qdrant)

**Planned for:**
- Semantic search across past content
- Content deduplication
- Similar post recommendations
- Template learning from high-performing posts

### Future: Relational Database

**Planned for:**
- User management
- Workflow history
- Analytics and metrics
- Scheduled posts

---

## Technology Stack

### Core Framework
- **Google ADK** - Agent orchestration
- **Python 3.10+** - Primary language
- **UV** - Fast package management

### AI/ML Models
- **Google Gemini 2.0 Flash** - Post generation, reasoning
- **OpenAI Whisper (base)** - Audio transcription
- **NLTK** - Text processing and analysis

### Media Processing
- **yt-dlp** - Video downloading
- **FFmpeg** - Audio extraction
- **Pillow** - Image processing (future)

### Storage & Data
- **JSON** - Structured data storage
- **Qdrant** - Vector database (planned)
- **SQLite/PostgreSQL** - Relational data (planned)

### Web & API
- **FastAPI** - Web framework (via ADK)
- **Pydantic** - Data validation
- **python-dotenv** - Environment management

---

## Scalability Considerations

### Current Architecture
- **Single-threaded** execution per workflow
- **Sequential** agent processing
- **Local** file storage
- **In-memory** state management

### Future Scaling

**Horizontal Scaling:**
```
                    ┌──────────────┐
                    │ Load Balancer│
                    └──────┬───────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
    ┌────▼────┐       ┌────▼────┐      ┌────▼────┐
    │Instance1│       │Instance2│      │Instance3│
    └─────────┘       └─────────┘      └─────────┘
         │                 │                 │
         └─────────────────┼─────────────────┘
                           │
                    ┌──────▼───────┐
                    │ Shared       │
                    │ Storage      │
                    │ (S3/GCS)     │
                    └──────────────┘
```

**Async Processing:**
- Celery for task queue
- Redis for caching
- RabbitMQ for message broker

**GPU Acceleration:**
- Whisper on GPU for faster transcription
- Batch processing for multiple videos

---

## Security & Privacy

### Current Implementation
- ✅ API keys in `.env` (gitignored)
- ✅ No personal data storage
- ✅ Local processing only
- ✅ Open-source dependencies

### Best Practices
1. **Never commit** API keys or secrets
2. **Sanitize** user inputs to prevent injection
3. **Rate limit** API calls to external services
4. **Validate** all URLs before processing
5. **Handle errors** gracefully without exposing system details

---

## Monitoring & Observability

### Current Logging
- **Loguru** for structured logging
- **Console output** for debugging
- **File logs** in `logs/` directory (planned)

### Future Enhancements
- **Prometheus** metrics
- **Grafana** dashboards
- **Error tracking** (Sentry)
- **Performance monitoring** (APM)

---

## Error Handling

### Strategy
1. **Fail gracefully** - Return structured error messages
2. **Retry logic** - For transient failures (network, rate limits)
3. **Fallback mechanisms** - Use cached/default values when possible
4. **User feedback** - Clear error messages in the UI

### Error Types
- **Scraping errors** - Invalid URL, private content, rate limits
- **Processing errors** - Transcription failures, unsupported formats
- **Generation errors** - API limits, model errors
- **Storage errors** - Disk space, permissions

---

## Performance Metrics

### Typical Processing Times
- **Scraping:** 2-5 seconds
- **Transcription (1min video):** 10-15 seconds (CPU)
- **Content analysis:** 1-2 seconds
- **Post generation:** 3-5 seconds per variation
- **Total (end-to-end):** 20-30 seconds for a 1-minute video

### Bottlenecks
1. **Whisper transcription** (CPU-bound)
2. **Audio download** (network-bound)
3. **LLM API calls** (API rate limits)

### Optimization Strategies
- GPU acceleration for Whisper
- Parallel agent execution
- Response caching
- Batch processing

---

## Extension Points

The architecture is designed for extensibility:

### New Platforms
Add new scrapers by implementing the scraping interface:
```python
def scrape_tiktok_content(url: str) -> Dict[str, Any]:
    # Implementation
    pass
```

### New Analysis Types
Extend the processing agent:
```python
def analyze_visual_content(image_path: str) -> Dict[str, Any]:
    # OCR, object detection, etc.
    pass
```

### Custom Post Styles
Add new generation templates:
```python
def generate_thread_style_post(content: str) -> Dict[str, Any]:
    # Twitter thread style
    pass
```

---

## Design Principles

1. **Modularity** - Each agent is independent and reusable
2. **Separation of Concerns** - Clear boundaries between agents
3. **Testability** - Each component can be tested in isolation
4. **Extensibility** - Easy to add new platforms or features
5. **Observability** - Comprehensive logging and output saving
6. **Resilience** - Graceful error handling and recovery

---

## Conclusion

This architecture provides a solid foundation for an AI-powered content transformation system. The multi-agent approach ensures:

- **Clear responsibilities** for each component
- **Easy debugging** with intermediate outputs
- **Flexible extension** for new features
- **Scalable design** for future growth
- **Maintainable code** with good separation of concerns

The system is production-ready for individual use and can be scaled horizontally for enterprise deployments.

