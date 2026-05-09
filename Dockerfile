# Use official Python lightweight image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all the application files into the container
COPY . .

# Expose port 8000
EXPOSE 8000

# Set up the command to run the Uvicorn ASGI server
CMD ["uvicorn", "api_main:app", "--host", "0.0.0.0", "--port", "8000"]
