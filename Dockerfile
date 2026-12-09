# Python 3.12 is required (requirements.txt pins packages that need 3.11+; the old Playwright 1.49 image shipped 3.10).
FROM python:3.12-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg nodejs && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

# The code launches Playwright with channel="chrome" (Google Chrome). Google ships no Linux arm64 Chrome, so the container
# installs Playwright's Chromium and exposes it at the path the "chrome" channel looks for. Same engine for the gates.
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN playwright install --with-deps chromium \
    && mkdir -p /opt/google/chrome \
    && ln -s "$(find /ms-playwright -type f -name chrome -path '*chrome-linux*' | head -1)" /opt/google/chrome/chrome \
    && test -x /opt/google/chrome/chrome

COPY studio ./studio
COPY review ./review
COPY scripts ./scripts
COPY examples ./examples

RUN mkdir -p runs assets

EXPOSE 8767

CMD ["python", "-m", "review.server", "8767"]
