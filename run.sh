#!/bin/sh
echo "Shipment Agent 3.2"
echo "==================="
echo "Starting server..."
echo "Open http://127.0.0.1:8000 in your browser."
echo "Press Ctrl+C to stop."
echo ""
python3 -m backend.server
