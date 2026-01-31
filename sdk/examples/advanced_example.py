"""
Advanced example with manual control and custom metadata.
"""
import time
import logging
from eco_gen_ai_sdk import CarbonTracker

logging.basicConfig(level=logging.INFO)

def main():
    """Advanced usage example."""
    
    # Initialize with custom configuration
    tracker = CarbonTracker(
        api_key="test_key_12345",
        api_url="http://localhost:8000",
        sampling_interval=3.0,
        batch_size=20,
        enable_gpu=True  # Enable GPU monitoring if available
    )
    
    # Manual start/stop (alternative to context manager)
    run_id = tracker.start(run_name="advanced-ml-training")
    
    print(f"Started tracking run: {run_id}")
    
    try:
        # Your AI workload here
        print("Training phase 1...")
        time.sleep(10)
        
        print("Training phase 2...")
        time.sleep(10)
        
    finally:
        # Always stop tracking
        tracker.stop()
        
        print(f"\nRun {run_id} completed!")
        print("View emissions at: http://localhost:8000/v1/runs/{run_id}/emissions")


if __name__ == "__main__":
    main()
