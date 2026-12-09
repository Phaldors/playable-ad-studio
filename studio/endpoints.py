"""Where the local Ollama server is. One place, so Docker (OLLAMA_HOST=http://host.docker.internal:11434) reaches the host's models."""
import os

OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not OLLAMA_URL.startswith("http"):
    OLLAMA_URL = "http://" + OLLAMA_URL                 # Ollama's own convention allows a bare host:port
