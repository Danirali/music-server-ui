# Use an official, lightweight Python run-time base image
FROM python:3.11-slim

# Prevent Python from writing .pyc files to disk (keeps container clean)
ENV PYTHONDONTWRITEBYTECODE=1

# Prevent Python from buffering stdout and stderr (helps with immediate Docker logging)
ENV PYTHONUNBUFFERED=1

# Avoid interactive installation prompts during system library updates
ENV DEBIAN_FRONTEND=noninteractive

# Set the working directory inside the container
WORKDIR /app

# Install system-level dependencies if needed (curl is included for healthy container checks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements.txt first to leverage Docker's build cache layers
COPY requirements.txt .

# Install dependencies directly into the container environment
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of your local application files into the container working directory
COPY . .

# Expose port 5000, which is the default port your Flask app runs on
EXPOSE 80

# Run Flask using a production-ready entrypoint
# (Replace with "gunicorn" or similar WSGI server for heavy production deployments)
CMD ["python", "app.py"]
