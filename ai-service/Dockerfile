FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for spaCy and sklearn
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (layer-cached)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model
RUN python -m spacy download en_core_web_sm

# Copy application code
COPY . .

# Create directories for data and models (will be overridden by volume mounts)
RUN mkdir -p data models

EXPOSE 5000

# Use gunicorn in production; single worker is fine for this service
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "app:app"]
