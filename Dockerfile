FROM python:3.12-slim

LABEL "com.github.actions.name"="Hermes CI Butler"
LABEL "com.github.actions.description"="AI-powered CI fixer and PR reviewer"
LABEL "com.github.actions.icon"="zap"
LABEL "com.github.actions.color"="purple"

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl jq git gh \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir httpx rich

COPY entrypoint.sh /entrypoint.sh
COPY src/ /src/

RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
