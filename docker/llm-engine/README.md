# Quick Start Guide: Local LLM Module for Emotion Analysis

## Prerequisites
- Docker installed on your system

## Setup Instructions

1. Clone the repository
2. Navigate to the `docker/llm-engine` directory
3. Review the `.env` file configuration (current settings are recommended; customize for optimal performance on your system)
4. Start the container:
    ```bash
    docker compose up -d --build
    ```

## Troubleshooting

If you encounter issues, perform a hard reset:
```bash
docker-compose down && docker-compose up -d --build
```

## Common Commands

**Run tests:**
```bash
docker exec -it SIEMA-llm-backend pytest
```

**View container logs:**
```bash
docker compose logs -f
```