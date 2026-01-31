"""
Simple example of using the Carbon Tracker SDK.
"""
import time
import logging
from eco_gen_ai_sdk import CarbonTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def simulate_ai_workload():
    """Simulate some AI training work."""
    print("🤖 Starting AI training simulation...")
    
    # Simulate varying compute intensity
    for epoch in range(5):
        print(f"   Epoch {epoch + 1}/5...")
        
        # Simulate heavy compute (CPU/GPU usage)
        result = sum(i**2 for i in range(10_000_000))
        
        time.sleep(2)
    
    print("✅ Training complete!")
    return result


def main():
    """Main example."""
    print("=" * 60)
    print("ECO GEN AI SDK - Carbon Tracking Example")
    print("=" * 60)
    
    # Initialize tracker
    tracker = CarbonTracker(
        api_key="test_key_12345",  # Use the test API key from database
        api_url="http://localhost:8000",
        sampling_interval=5.0,  # Sample every 5 seconds
        batch_size=10  # Send in batches of 10 events
    )
    
    # Track the workload
    print("\n🚀 Starting carbon tracking...")
    
    with tracker.track("example-training-run"):
        result = simulate_ai_workload()
    
    print("\n📊 Tracking complete!")
    print("   Check the backend API for emissions data:")
    print("   http://localhost:8000/docs")
    print("\n✅ Done!")


if __name__ == "__main__":
    main()
