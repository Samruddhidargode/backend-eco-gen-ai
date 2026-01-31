# ECO GEN AI - Python SDK

Carbon emissions measurement SDK for AI workloads.

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```python
from eco_gen_ai_sdk import CarbonTracker

# Initialize tracker with your API key
tracker = CarbonTracker(
    api_key="your_api_key_here",
    api_url="http://localhost:8000",
    project_name="My AI Project"
)

# Track your workload
with tracker.track("training-run-1"):
    # Your AI training code here
    train_model()

# Emissions automatically computed and sent to backend
```

## Features

- ✅ CPU power measurement (RAPL/TDP)
- ✅ GPU power measurement (NVML)
- ✅ RAM power estimation
- ✅ Automatic batching and retry
- ✅ Offline mode support
- ✅ Confidence scoring

## Architecture

```
Your Code
    ↓
CarbonTracker (context manager)
    ↓
Samplers (CPU/GPU/RAM) → Telemetry Events
    ↓
HTTP Exporter (batched) → Backend API
```

## Configuration

```python
tracker = CarbonTracker(
    api_key="sk_live_xxx",
    api_url="http://localhost:8000",
    sampling_interval=5,  # seconds
    batch_size=20,
    enable_gpu=True,
    offline_mode=False
)
```
