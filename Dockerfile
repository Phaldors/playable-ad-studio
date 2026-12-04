FROM mcr.microsoft.com/playwright/python:v1.49.0-jammy

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

COPY studio ./studio
COPY review ./review
COPY scripts ./scripts
COPY examples ./examples

RUN mkdir -p runs assets

EXPOSE 8767

CMD ["python", "-m", "review.server", "8767"]
