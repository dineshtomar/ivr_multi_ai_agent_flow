#!/bin/bash

# IVR Builder Backend Startup Script

echo "🤖 Starting Multi-Agent AI IVR Builder Backend..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Check for .env file
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "Creating from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
    exit 1
fi

# Check for OpenAI API key
if ! grep -q "OPENAI_API_KEY=sk-" .env; then
    echo "⚠️  Warning: OPENAI_API_KEY not set in .env"
    echo "Please edit .env and add your OpenAI API key"
    exit 1
fi

# Start the server
echo "🚀 Starting FastAPI server..."
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""

python main.py
