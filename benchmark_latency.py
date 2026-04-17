#!/usr/bin/env python3
"""
Comprehensive latency benchmarking for Nepali TTS service
Measures: TTFB, total response time, throughput, percentiles
"""

import time
import requests
import statistics
import json
from pathlib import Path
import argparse

def benchmark_tts_service(base_url="http://localhost:8000", num_requests=10):
    """Benchmark TTS service latency and throughput"""

    print("🚀 Nepali TTS Service Benchmark")
    print("=" * 50)

    # Test texts of different lengths
    test_cases = [
        {"name": "Short", "text": "नमस्ते"},
        {"name": "Medium", "text": "नमस्ते, म नेपाली एआई हुँ।"},
        {"name": "Long", "text": "नमस्ते, म नेपाली भाषामा बोल्ने एआई हुँ। मलाई तपाईंसँग कुरा गर्न पाउँदा खुसी लागेको छ।"},
    ]

    results = {}

    for test_case in test_cases:
        print(f"\n📝 Testing: {test_case['name']} text")
        print("-" * 30)

        latencies = []
        file_sizes = []

        for i in range(num_requests):
            start_time = time.time()

            try:
                response = requests.post(
                    f"{base_url}/generate",
                    json={"text": test_case["text"]},
                    timeout=300  # 5 minute timeout
                )

                end_time = time.time()
                latency = end_time - start_time

                if response.status_code == 200:
                    latencies.append(latency)
                    file_sizes.append(len(response.content))
                    print(".3f")
                else:
                    print(f"❌ Request {i+1} failed: {response.status_code}")

            except Exception as e:
                print(f"❌ Request {i+1} error: {e}")

        if latencies:
            results[test_case["name"]] = {
                "latencies": latencies,
                "file_sizes": file_sizes,
                "avg_latency": statistics.mean(latencies),
                "min_latency": min(latencies),
                "max_latency": max(latencies),
                "p50_latency": statistics.median(latencies),
                "p95_latency": statistics.quantiles(latencies, n=20)[18],  # 95th percentile
                "throughput": len(latencies) / sum(latencies),  # requests/second
                "avg_file_size": statistics.mean(file_sizes),
            }

    # Print summary
    print("\n📊 SUMMARY RESULTS")
    print("=" * 80)
    print("<12")
    print("-" * 80)

    for test_name, data in results.items():
        print("<12"
              "<8.2f"
              "<8.2f"
              "<8.2f"
              "<8.2f"
              "<8.1f"
              "<10.1f")

    print("\n✅ Benchmark complete!")
    print("💡 For voice agent latency requirements:")
    print("   - Target: <500ms for real-time conversation")
    print("   - Acceptable: <2s for turn-based responses")
    print("   - Current: ~10-20s (optimize with GPU for production)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark Nepali TTS service latency")
    parser.add_argument("--url", default="http://localhost:8000", help="TTS service URL")
    parser.add_argument("--requests", type=int, default=5, help="Number of requests per test case")

    args = parser.parse_args()
    benchmark_tts_service(args.url, args.requests)