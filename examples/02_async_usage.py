"""
Example 2: Async Usage - Multiple Concurrent Runs

This example shows how to:
1. Use async client for better performance
2. Create multiple runs concurrently
3. Batch process recommendations
"""

import asyncio
from carbon_platform_sdk import CarbonPlatformAsyncClient

# Define multiple test scenarios
test_runs = [
    {"model": "gpt-4", "provider": "openai", "region": "US-CA", "duration": 120},
    {"model": "claude-3-opus", "provider": "anthropic", "region": "US-CA", "duration": 150},
    {"model": "llama-3-70b", "provider": "meta", "region": "EU-FR", "duration": 90},
    {"model": "gemini-pro", "provider": "google", "region": "US-CA", "duration": 100},
]


async def track_emissions():
    """Track emissions for multiple models concurrently."""
    
    async with CarbonPlatformAsyncClient(
        api_key="your_api_key_here",
        base_url="http://localhost:8000"
    ) as client:
        
        print("🚀 Creating multiple runs concurrently...\n")
        
        # Create all runs concurrently
        tasks = []
        for config in test_runs:
            task = client.create_run(
                model_name=config["model"],
                model_provider=config["provider"],
                region=config["region"],
                duration_seconds=config["duration"],
                input_tokens=1000,
                output_tokens=500
            )
            tasks.append(task)
        
        # Wait for all runs to complete
        runs = await asyncio.gather(*tasks)
        
        print(f"✅ Created {len(runs)} runs!\n")
        print("=" * 70)
        print(f"{'Model':<20} {'Region':<10} {'Emissions (g CO2)':<20} {'Energy (kWh)':<15}")
        print("=" * 70)
        
        total_emissions = 0
        for run in runs:
            print(f"{run['model_name']:<20} {run['region']:<10} {run['emissions_total_g']:<20.2f} {run['energy_total_kwh']:<15.6f}")
            total_emissions += run['emissions_total_g']
        
        print("=" * 70)
        print(f"{'TOTAL':<20} {'':<10} {total_emissions:<20.2f}")
        print("=" * 70)
        
        # Get dashboard summary
        print("\n📊 Dashboard Summary:")
        summary = await client.get_dashboard_summary(days=1)
        print(f"   Total runs: {summary['total_runs']}")
        print(f"   Total emissions: {summary['total_emissions_kg']:.3f} kg CO2")
        print(f"   Total energy: {summary['total_energy_kwh']:.3f} kWh")
        print(f"   Trees required: {summary['equivalent_trees_planted']:.6f}")


if __name__ == "__main__":
    try:
        asyncio.run(track_emissions())
    except ImportError:
        print("❌ Async client requires aiohttp. Install with: pip install aiohttp")
    except Exception as e:
        print(f"❌ Error: {e}")
