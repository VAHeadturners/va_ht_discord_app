# Use official Python image
FROM python:3.11-slim

# Set work directory
WORKDIR /app

# Copy requirements and app files
COPY requirements.txt .
COPY discord_morning_bot.py .
COPY commands.js .
# Uncomment if you will build with a .env
COPY .env . 

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Set entrypoint
CMD ["python", "discord_morning_bot.py"]
