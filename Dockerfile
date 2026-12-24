# Shipment Agent 3.2
# Build:  docker build -t shipment-agent .
# Run:    docker run -p 8000:8000 shipment-agent
# Then open http://127.0.0.1:8000
FROM python:3.12-slim

WORKDIR /app

# Copy only what the server needs to run
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Create a non-root user for security
RUN useradd -m -u 1000 app && chown -R app:app /app

USER app

# SQLite DB lives in /app/data (created at runtime by the server)
VOLUME ["/app/data"]

EXPOSE 8000

ENV PORT=8000

CMD ["python", "-m", "backend.server"]
