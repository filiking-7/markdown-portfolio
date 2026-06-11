#!/bin/bash
# Start both backend and frontend
echo "Starting Forex Dashboard..."

# Start backend
cd /home/user/markdown-portfolio/backend
pip install -r requirements.txt -q
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
echo "Backend started (PID: $BACKEND_PID)"

# Start frontend
cd /home/user/markdown-portfolio/frontend
npm install -q
npm run dev &
FRONTEND_PID=$!
echo "Frontend started (PID: $FRONTEND_PID)"

echo ""
echo "Dashboard available at http://localhost:5173"
echo "API available at http://localhost:8000"
echo "Press Ctrl+C to stop"

wait
