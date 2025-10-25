#!/bin/bash

echo "🚀 Starting DOS Live Monitoring Dashboard..."
echo ""

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Virtual environment not activated!"
    echo "   Run: source venv/bin/activate"
    exit 1
fi

# Kill any existing processes on port 8000
lsof -ti:8000 | xargs kill -9 2>/dev/null

echo "Step 1: Starting API server..."
python -m uvicorn dos.api.app:app --host 0.0.0.0 --port 8000 &
API_PID=$!

# Wait for API to start
sleep 3

# Check if API started
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ API server running on http://localhost:8000"
else
    echo "❌ Failed to start API server"
    kill $API_PID 2>/dev/null
    exit 1
fi

echo ""
echo "Step 2: Opening dashboard in browser..."
if command -v open &> /dev/null; then
    open dashboard.html
elif command -v xdg-open &> /dev/null; then
    xdg-open dashboard.html
else
    echo "   Please open dashboard.html in your browser manually"
fi

echo ""
echo "Step 3: Starting simulation..."
echo "=========================================="
echo ""

# Start simulation (this will run in foreground)
python simulations/web_simulation.py --duration 10

# Cleanup
echo ""
echo "🛑 Stopping API server..."
kill $API_PID 2>/dev/null

echo "✅ Done!"
