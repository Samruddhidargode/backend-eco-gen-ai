"""
Example 1: Basic Usage - Track Emissions for a Single Run

This example shows how to:
1. Initialize the SDK client
2. Create an emission tracking run
3. Get recommendations for reducing emissions
"""

from carbon_platform_sdk import CarbonPlatformClient

# Initialize client with API key
client = CarbonPlatformClient(
    api_key="your_api_key_here",
    base_url="http://localhost:8000"
)

try:
    # Create a run for GPT-4 in California
    print("Creating emission tracking run...")
    run = client.create_run(
        model_name="gpt-4",
        model_provider="openai",
        region="US-CA",
        duration_seconds=120,
        input_tokens=1000,
        output_tokens=500,
        custom_metadata={
            "user_id": "demo_user",
            "endpoint": "/api/chat"
        }
    )
    
    print(f"\n✅ Run created!")
    print(f"   Run ID: {run['id']}")
    print(f"   Emissions: {run['emissions_total_g']:.2f}g CO2")
    print(f"   Energy: {run['energy_total_kwh']:.4f} kWh")
    print(f"   Trees required: {run['estimated_trees_required']:.6f}")
    
    # Get recommendations for this run
    print(f"\n📊 Getting recommendations...")
    recommendations = client.get_recommendations(run['id'])
    
    print(f"\n💡 Carbon Reduction Recommendations:")
    print(f"   Current emissions: {recommendations['current_emissions_g']:.2f}g CO2")
    
    if recommendations.get('model_recommendations'):
        best_model = recommendations['model_recommendations'][0]
        print(f"\n   Best alternative model:")
        print(f"   → {best_model['suggestion']} ({best_model['provider']})")
        print(f"   → Saves {best_model['potential_savings_g']:.2f}g CO2 ({best_model['potential_savings_percent']:.1f}%)")
    
    if recommendations.get('region_recommendations'):
        best_region = recommendations['region_recommendations'][0]
        print(f"\n   Best alternative region:")
        print(f"   → {best_region['suggestion']}")
        print(f"   → Saves {best_region['potential_savings_g']:.2f}g CO2 ({best_region['potential_savings_percent']:.1f}%)")
    
    annual = recommendations.get('annual_projections', {})
    if annual:
        print(f"\n📅 Annual Projections:")
        print(f"   → Current: {annual['emissions_kg']:.2f} kg CO2/year")
        print(f"   → Potential savings: {annual['savings_kg']:.2f} kg CO2/year")
        print(f"   → Trees equivalent: {annual['trees_equivalent']:.2f} trees")

except Exception as e:
    print(f"❌ Error: {e}")

finally:
    # Clean up
    client.close()
