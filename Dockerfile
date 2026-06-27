# Use official Python image
FROM python:3.11-slim

# Set work directory
WORKDIR /app

# Copy requirements and app files
COPY requirements.txt .
COPY ht_discord_bot.py .
COPY storage.py .
COPY calendar_service.py .
COPY sms_reminders.py .
# Uncomment if you will build with a .env
# COPY .env .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Directory for the SQLite database; mount a volume here to persist data
# across container restarts, e.g. `docker run -v ht-bot-data:/app/data ...`
RUN mkdir -p /app/data

# Google service-account credentials should be mounted at runtime, not baked
# into the image, e.g. `-v ./service-account.json:/app/service-account.json:ro`

# Set entrypoint (-u disables stdout buffering so print() shows up in `docker logs` immediately)
CMD ["python", "-u", "ht_discord_bot.py"]
