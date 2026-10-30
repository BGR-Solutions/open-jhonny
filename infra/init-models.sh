#!/bin/sh
set -e

OLLAMA_HOST=${OLLAMA_HOST:-http://ollama:11434}
MODELS=${OLLAMA_MODELS:-llama3.2:3b}

echo "Waiting for Ollama to be ready at $OLLAMA_HOST..."
for i in {1..60}; do
  if ollama list >/dev/null 2>&1; then
    echo "✓ Ollama is ready"
    break
  fi
  echo "  Attempt $i/60..."
  sleep 2
done

echo "Pulling models: $MODELS"
for model in $(echo "$MODELS" | tr ',' ' '); do
  model=$(echo "$model" | xargs)  # trim whitespace
  if [ -z "$model" ]; then
    continue
  fi
  echo "→ Pulling $model..."
  if ollama pull "$model"; then
    echo "✓ Successfully pulled $model"
  else
    echo "✗ Failed to pull $model"
  fi
done

echo "✓ All models pulled successfully"
