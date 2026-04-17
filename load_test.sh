#!/bin/bash
# Load testing with Apache Bench (ab) for TTS service

echo "🔥 TTS Service Load Test (Apache Bench)"
echo "========================================"

# Check if ab is installed
if ! command -v ab &> /dev/null; then
    echo "❌ Apache Bench (ab) not found."
    echo "Install with: brew install apache2"
    exit 1
fi

# Test parameters
CONCURRENCY=2
TOTAL_REQUESTS=10
URL="http://localhost:8000/generate"
JSON_DATA='{"text":"नमस्ते, यो लोड टेस्ट हो।"}'

echo "Configuration:"
echo "  Concurrency: $CONCURRENCY"
echo "  Total requests: $TOTAL_REQUESTS"
echo "  URL: $URL"
echo

# Create temporary file for POST data
echo "$JSON_DATA" > /tmp/tts_post_data.json

echo "Running load test..."
echo

# Run Apache Bench
ab -n $TOTAL_REQUESTS -c $CONCURRENCY \
   -T "application/json" \
   -p /tmp/tts_post_data.json \
   -g /tmp/ab_results.tsv \
   $URL

echo
echo "📊 Key Metrics:"
echo "  - RPS: Requests per second (higher = better)"
echo "  - Time per request: Mean time for all requests"
echo "  - Transfer rate: Data transfer speed"
echo

# Clean up
rm -f /tmp/tts_post_data.json

echo "💡 For production voice agents:"
echo "  - Target RPS: >10 for concurrent users"
echo "  - Max latency: <500ms per request"
echo "  - Consider GPU acceleration for better performance"