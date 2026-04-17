#!/bin/bash
# Detailed timing analysis using curl's built-in timing

echo "⏱️  Detailed TTS Latency Analysis"
echo "=================================="

# Function to test with detailed timing
test_with_timing() {
    local test_name="$1"
    local text="$2"

    echo "📝 $test_name"
    echo "Text: $text"
    echo

    # Use curl's --write-out for detailed timing
    curl -X POST http://localhost:8000/generate \
         -H "Content-Type: application/json" \
         -d "{\"text\":\"$text\"}" \
         --output /tmp/timing_test.wav \
         --silent \
         --write-out "⏱️  Timing Breakdown:
  DNS Lookup:    %{time_namelookup}s
  TCP Connect:   %{time_connect}s
  SSL Handshake: %{time_appconnect}s
  TTFB:          %{time_starttransfer}s
  Total Time:    %{time_total}s
  Download Size: %{size_download} bytes
  Speed:         %{speed_download} B/s

" \
         2>/dev/null

    echo "Generated file: $(ls -lh /tmp/timing_test.wav | awk '{print $5}')"
    echo "-".repeat(50)
    echo
}

# Test different scenarios
test_with_timing "Short Text" "नमस्ते"
test_with_timing "Medium Text" "नमस्ते, म नेपाली एआई हुँ।"
test_with_timing "Long Text" "नमस्ते, म नेपाली भाषामा बोल्ने एआई हुँ। मलाई तपाईंसँग कुरा गर्न पाउँदा खुसी लागेको छ।"

echo "🎯 Latency Targets for Voice Agents:"
echo "  • Real-time: <500ms total"
echo "  • Conversational: <2s total"
echo "  • Batch processing: <10s acceptable"
echo
echo "📈 Current performance: ~10-20s (CPU-based)"
echo "💡 Optimize with GPU for production use"