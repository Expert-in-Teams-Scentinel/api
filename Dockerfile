FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy entire project
COPY . .

# Set working directory to src so imports work
WORKDIR /app/src

# Run FastAPI (now we're in src, so just use main:app)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
