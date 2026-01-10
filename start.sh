#!/bin/bash

# Bluetooth RAG Quick Start

echo "🔵 Starting Bluetooth RAG System"
echo "=================================="

# Check for .env file
if [ ! -f .env ]; then
    echo "⚠️  No .env file found!"
    echo "Please create .env file with your OPENAI_API_KEY"
    echo ""
    echo "Example:"
    echo "  cp .env.example .env"
    echo "  # Then edit .env and add your OpenAI API key"
    exit 1
fi

# Validate API key is set
if ! grep -q "OPENAI_API_KEY=sk-" .env 2>/dev/null; then
    echo "⚠️  OPENAI_API_KEY not set in .env file!"
    echo "Please edit .env and add your OpenAI API key"
    exit 1
fi

# Start API server in background
echo ""
echo "1️⃣  Starting API server..."
python3 api/server.py &
API_PID=$!
echo "   API server started (PID: $API_PID)"
sleep 3

# Start frontend
echo ""
echo "2️⃣  Starting frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "=================================="
echo "✅ System Running!"
echo "=================================="
echo ""
echo "Frontend: http://localhost:3000"
echo "API:      http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Wait for Ctrl+C
trap "kill $API_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
