#!/bin/bash
# Pull ollama models after container starts

OLLAMA_HOST=${OLLAMA_HOST:-http://localhost:11434}
MODELS=${OLLAMA_MODELS:-llama3.2:3b}

echo "Waiting for Ollama to be ready..."
for i in {1..60}; do
  if ollama list >/dev/null 2>&1; then
    echo "Ollama is ready"
    break
  fi
  echo "Waiting... ($i/60)"
  sleep 1
done

echo "Pulling models: $MODELS"
for model in $(echo "$MODELS" | tr ',' ' '); do
  echo "Pulling $model..."
  ollama pull "$model" || echo "Failed to pull $model"
done

echo "Done"
