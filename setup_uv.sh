#!/bin/bash
# UV Package Manager Setup Script
# Usage: source setup_uv.sh (must use 'source' or '.' to persist in current shell)

# Add UV to PATH
export PATH="$HOME/.local/bin:$PATH"

# Verify UV is available
if ! command -v uv &> /dev/null; then
    echo "❌ UV not found. Installing UV..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Show UV version
echo "✅ UV version: $(uv --version)"

# Activate virtual environment if it exists
if [ -f ".venv/bin/activate" ]; then
    echo "✅ Activating virtual environment..."
    source .venv/bin/activate
    echo "✅ Virtual environment activated: $VIRTUAL_ENV"
else
    echo "⚠️  Virtual environment not found. Creating one..."
    uv venv
    source .venv/bin/activate
    echo "✅ Virtual environment created and activated"
    
    echo "📦 Installing dependencies..."
    uv pip install -e .
fi

echo ""
echo "🚀 Setup complete! You can now use:"
echo "   - uv pip install <package>"
echo "   - uv pip list"
echo "   - adk run src/agents/orchestration_agent"
echo ""

