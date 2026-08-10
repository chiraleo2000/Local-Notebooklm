"""Perf defaults for 8GB lite profile — also exposed via /api/metrics."""
# Embed batch 32, retrieve final_k 8, ctx budget 2800, GPU lock TTL 300s
# Worker: prefetch=1, concurrency 2 on fast+heavy combined process
# See docs/HARDWARE.md
