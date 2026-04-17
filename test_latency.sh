#!/bin/bash
# Simple latency test for Nepali TTS service

echo "=== Nepali TTS Latency Test ==="
echo

# Test 1: Health check
echo "1. Health check latency:"
time curl -s http://localhost:8000/health > /dev/null
echo

# Test 2: Single generation request
echo "2. Single TTS generation (short text):"
time curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"text":"नमस्ते"}' \
  --output /tmp/test_short.wav > /dev/null 2>&1
echo "Generated file size: $(ls -lh /tmp/test_short.wav | awk '{print $5}')"
echo

# Test 3: Longer text generation
echo "3. TTS generation (longer text):"
time curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"text":"नमस्ते, म नेपाली भाषामा बोल्ने एआई हुँ। मलाई तपाईंसँग कुरा गर्न पाउँदा खुसी लागेको छ।"}' \
  --output /tmp/test_long.wav > /dev/null 2>&1
echo "Generated file size: $(ls -lh /tmp/test_long.wav | awk '{print $5}')"
echo

# Test 4: Multiple requests (sequential)
echo "4. Sequential requests (3x):"
total_time=0
for i in {1..3}; do
  start=$(date +%s.%3N)
  curl -s -X POST http://localhost:8000/generate \
    -H "Content-Type: application/json" \
    -d '{"text":"टेस्ट '$i'"}' \
    --output /tmp/test_batch_$i.wav > /dev/null 2>&1
  end=$(date +%s.%3N)
  duration=$(echo "$end - $start" | bc)
  total_time=$(echo "$total_time + $duration" | bc)
  echo "  Request $i: ${duration}s"
done
avg_time=$(echo "scale=3; $total_time / 3" | bc)
echo "  Average: ${avg_time}s per request"
echo

echo "=== Test Complete ==="
echo "Check generated files in /tmp/ for audio quality"