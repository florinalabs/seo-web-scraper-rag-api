FROM python:3.13-slim

WORKDIR /code

# Copy dependency file first.
# This allows Podman to cache installed packages
# when requirements.txt has not changed.
COPY requirements.txt .

# Install Python dependencies.
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy our FastAPI application.
COPY ./app ./app

# Document the port used by FastAPI.
EXPOSE 8000

# Start the FastAPI development server.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]