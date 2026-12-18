#!/usr/bin/env bash

set -e

IMAGE="computer-management:latest"
CONTAINER="computer-management"

echo "Building Docker image..."
docker build -t "$IMAGE" .

echo "Removing old container..."
docker rm -f "$CONTAINER" 2>/dev/null || true

echo "Starting new container..."
docker run -d \
    --name "$CONTAINER" \
    -p 9000:9000 \
    -p 9001:9001 \
    --restart unless-stopped \
    -v "$(pwd)/databases:/app/databases" \
    --env-file .env \
    "$IMAGE"

echo "Deployment completed!"