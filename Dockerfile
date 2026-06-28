# Use official Python image
FROM python:3.11-slim

# tzdata lets the TZ env var (set in docker-compose.yml / .env) actually take
# effect; without it the container's local time stays UTC regardless of TZ.
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*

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

# Google service-account credentials should be mounted at runtime, not baked
# into the image, e.g. `-v ./service-account.json:/app/service-account.json:ro`

# Set entrypoint (-u disables stdout buffering so print() shows up in `docker logs` immediately)
CMD ["python", "-u", "ht_discord_bot.py"]
