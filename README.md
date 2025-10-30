# LinkedIn Post Generator 🚀

An intelligent multi-agent AI system that transforms YouTube videos and Instagram content into engaging LinkedIn posts using Google's Agent Development Kit (ADK) and Gemini AI.

## ✨ Features

- 🎥 **YouTube & Instagram Scraping** - Extract content from social media URLs (including YouTube Shorts)
- 🎤 **AI Transcription** - Convert video audio to text using OpenAI Whisper
- 🧠 **Smart Content Analysis** - Analyze sentiment, extract keywords, and identify key themes
- ✍️ **AI-Powered Post Generation** - Create multiple high-quality LinkedIn post variations using Gemini 2.0
- 💾 **Automatic Output Storage** - Save all intermediate outputs (scraped data, transcripts, posts) as JSON files
- 🎯 **Engagement Optimization** - Score posts for engagement potential and quality

## 🏗️ Architecture

The system uses a **multi-agent architecture** powered by Google ADK:

```
┌─────────────────────────────────────────────────────┐
│           Orchestration Agent                        │
│     (Coordinates the complete workflow)              │
└──────────────┬──────────────┬──────────────┬────────┘
               │              │              │
       ┌───────▼───────┐ ┌───▼──────┐ ┌────▼─────────┐
       │  Scraping     │ │Processing│ │ Generation   │
       │  Agent        │ │ Agent    │ │ Agent        │
       └───────────────┘ └──────────┘ └──────────────┘
```

### Agents

1. **Scraping Agent** - Extracts metadata from YouTube/Instagram
2. **Processing Agent** - Transcribes videos and analyzes content
3. **Generation Agent** - Creates engaging LinkedIn posts using AI
4. **Orchestration Agent** - Coordinates the entire workflow

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Google API Key for Gemini ([Get one here](https://aistudio.google.com/app/apikey))
- FFmpeg (for audio processing)

### Installation

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd linkedinpost
   ```

2. **Install UV package manager:**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Set up the environment:**
   ```bash
   # Create virtual environment
   uv venv
   
   # Activate it
   source .venv/bin/activate  # On macOS/Linux
   # or
   .venv\Scripts\activate     # On Windows
   
   # Install dependencies
   uv pip install -e .
   ```

4. **Create `.env` file:**
   ```bash
   echo 'GOOGLE_API_KEY="your_google_api_key_here"' > .env
   ```

5. **Install FFmpeg** (required for video transcription):
   ```bash
   # macOS
   brew install ffmpeg
   
   # Ubuntu/Debian
   sudo apt-get install ffmpeg
   
   # Windows (using Chocolatey)
   choco install ffmpeg
   ```

### Usage

1. **Start the ADK web interface:**
   ```bash
   cd src/agents
   adk web
   ```

2. **Open your browser** and navigate to `http://localhost:8000`

3. **Select the orchestration_agent**

4. **Provide a YouTube or Instagram URL** and let the AI do the work!

   Example:
   ```
   Create a LinkedIn post from this YouTube video: https://www.youtube.com/shorts/1TdQOSc7TGE
   ```

5. **Review the outputs:**
   - Web interface shows generated posts
   - Check `outputs/` directory for all intermediate files

## 📁 Project Structure

```
linkedinpost/
├── src/
│   ├── agents/                      # Google ADK agents
│   │   ├── scraping_agent/
│   │   │   ├── agent.py            # YouTube/Instagram scraper
│   │   │   └── __init__.py
│   │   ├── processing_agent/
│   │   │   ├── agent.py            # Transcription & analysis
│   │   │   └── __init__.py
│   │   ├── generation_agent/
│   │   │   ├── agent.py            # LinkedIn post generator
│   │   │   └── __init__.py
│   │   └── orchestration_agent/
│   │       ├── agent.py            # Workflow coordinator
│   │       └── __init__.py
│   └── linkedinpost/                # Shared utilities
│       ├── utils/
│       │   ├── text_processor.py   # Text analysis utilities
│       │   └── rate_limiter.py
│       ├── storage/                 # Storage utilities (Qdrant, DB)
│       └── core/                    # Core configurations
├── outputs/                         # Generated outputs (auto-created)
│   ├── scraped_youtube_*.json      # Video metadata
│   ├── transcript_*.json           # Transcriptions
│   └── linkedin_posts_*.json       # Generated posts
├── tests/                           # Test suite
├── pyproject.toml                   # Project dependencies
├── .env                            # API keys (create this)
└── README.md
```

## 📊 Output Files

The system automatically saves outputs at each stage:

### 1. Scraped Data
**File:** `outputs/scraped_youtube_{video_id}_{timestamp}.json`

```json
{
  "status": "success",
  "platform": "youtube",
  "title": "The Future of AI...",
  "description": "...",
  "view_count": 15234,
  "like_count": 423,
  "duration": 60,
  "metadata": { ... }
}
```

### 2. Transcript
**File:** `outputs/transcript_{timestamp}.json`

```json
{
  "status": "success",
  "transcript": "Full video transcript...",
  "language": "en",
  "char_count": 740,
  "word_count": 156
}
```

### 3. LinkedIn Posts
**File:** `outputs/linkedin_posts_{timestamp}.json`

```json
{
  "status": "success",
  "variations": [
    {
      "variation_number": 1,
      "tone": "professional",
      "post_text": "🚀 The AI landscape is shifting...",
      "engagement_score": 0.85,
      "quality_score": 0.90,
      "hashtags": ["#AI", "#Innovation"]
    }
  ]
}
```

## 🛠️ Development

### Running Individual Agents

You can test each agent independently:

```bash
cd src/agents

# Test scraping agent
adk web
# Then select "scraping_agent" from the web UI

# Test processing agent
# Select "processing_agent" from the web UI

# Test generation agent
# Select "generation_agent" from the web UI
```

### Running Tests

```bash
# Install dev dependencies
uv pip install -e ".[dev]"

# Run tests
pytest tests/
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Required
GOOGLE_API_KEY=your_google_api_key_here

# Optional (for future features)
QDRANT_HOST=localhost
QDRANT_PORT=6333
DATABASE_URL=sqlite:///./data/linkedin.db
```

### Agent Configuration

Each agent can be configured in its respective `agent.py` file:

- **Model:** `gemini-2.0-flash-exp` (can be changed to other Gemini models)
- **Temperature:** Adjustable for creativity vs. consistency
- **Prompt Engineering:** Customize instructions for each agent

## 🎯 Use Cases

1. **Content Repurposing** - Turn YouTube videos into LinkedIn posts
2. **Thought Leadership** - Generate insights from educational content
3. **Social Media Management** - Create multiple post variations for A/B testing
4. **Content Marketing** - Extract key points from long-form content
5. **Personal Branding** - Maintain consistent LinkedIn presence

## 🚧 Known Limitations

- Instagram scraping requires authentication (not yet implemented)
- Video download may be slow for long videos
- Whisper transcription runs on CPU (GPU support coming soon)
- Only supports YouTube and Instagram URLs currently

## 🗺️ Roadmap

- [ ] Instagram authentication and scraping
- [ ] GPU acceleration for Whisper
- [ ] Vector database integration (Qdrant)
- [ ] Batch processing for multiple URLs
- [ ] LinkedIn API integration for direct posting
- [ ] Web UI for easier management
- [ ] Support for more platforms (TikTok, Twitter)
- [ ] Custom style training for post generation

## 📝 Technology Stack

- **Agent Framework:** Google ADK (Agent Development Kit)
- **AI Models:** Google Gemini 2.0 Flash, OpenAI Whisper
- **Package Manager:** UV (fast Python package installer)
- **Video Processing:** yt-dlp, FFmpeg
- **Text Analysis:** NLTK, TextStat
- **Vector DB:** Qdrant (optional)
- **Web Framework:** FastAPI (via ADK)

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Google ADK team for the amazing agent framework
- OpenAI for Whisper
- The open-source community

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

**Made with ❤️ using Google ADK and Gemini AI**
