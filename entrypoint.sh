#!/bin/bash
set -e

echo "╔══════════════════════════════════════════╗"
echo "║     Hermes CI Butler — AI-Powered       ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "→ Task: ${TASK:-auto}"
echo "→ Endpoint: ${HERMES_ENDPOINT}"
echo "→ Max attempts: ${MAX_ATTEMPTS:-3}"

# Run the Python orchestrator
python3 /src/butler.py

exit_code=$?
if [ $exit_code -ne 0 ]; then
    echo "::error::Hermes CI Butler failed with exit code $exit_code"
    exit $exit_code
fi

echo ""
echo "✅ Hermes CI Butler completed successfully"
