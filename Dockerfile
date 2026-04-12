FROM python:3.11-slim

LABEL maintainer="openenv-contributor"
LABEL description="Bureaucracy Navigation Environment"

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir openai pyyaml openenv-core pydantic

# Copy project files
COPY env/ ./env/
COPY inference.py .
COPY openenv.yaml .
COPY README.md .

# Environment variables (override at runtime)
ENV API_BASE_URL="https://api.openai.com/v1"
ENV MODEL_NAME="gpt-4o-mini"
ENV HF_TOKEN=""

# Default: run the easy task
CMD ["python", "inference.py", "passport_application"]
