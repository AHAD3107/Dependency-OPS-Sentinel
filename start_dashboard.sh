#!/bin/bash

# Start DOS Live Monitoring Dashboard
# This script starts both the API server and the simulation

echo "🚀 Starting Dependency OPS Sentinel Live Dashboard..."
echo ""

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Virtual environment not activated!"
    echo "   Run: source venv/bin/activate"
    exit 1
fi

# Check if required packages are installed
python -c "import fastapi, uvicorn, aiohttp" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "📦 Installing required packages..."
    pip install fastapi uvicorn aiohttp websockets
fi

# Kill any existing processes on port 8000
lsof -ti:8000 | xargs kill -9 2>/dev/null

echo "🌐 Starting API server on http://localhost:8000"
echo ""

# Start API server in background
python -m uvicorn dos.api.app:app --host 0.0.0.0 --port 8000 &
API_PID=$!

# Wait for API to start
sleep 3

# Check if API started successfully
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo "❌ Failed to start API server"
    kill $API_PID 2>/dev/null
    exit 1
fi

echo "✅ API server running (PID: $API_PID)"
echo "📊 Dashboard: http://localhost:8000"
echo ""
echo "🎮 Starting simulation..."
echo ""

# Start simulation
python simulations/web_simulation.py --duration 10

# Cleanup
echo ""
echo "🛑 Stopping API server..."
kill $API_PID 2>/dev/null

echo "✅ Done!"
