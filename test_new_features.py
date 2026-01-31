"""
Test script for new carbon platform features:
- Recommendations
- Limits
- Alerts
- Team management
"""
import requests
import json

API_BASE = "http://localhost:8000"
API_KEY = "test_key_12345"
PROJECT_ID = "550e8400-e29b-41d4-a716-446655440001"

headers = {"Authorization": f"Bearer {API_KEY}"}

def test_create_run():
    """Test creating a run with model metadata."""
    print("\n=== Test 1: Create Run with GPT-4 ===")
    
    run_data = {
        "model_name": "gpt-4",
        "model_provider": "openai",
        "region": "US-CA",
        "duration_seconds": 120,
        "input_tokens": 1000,
        "output_tokens": 500
    }
    
    response = requests.post(f"{API_BASE}/v1/runs", json=run_data, headers=headers)
    
    if response.status_code == 201:
        run = response.json()
        run_id = run.get('id') or run.get('run_id')
        print(f"OK - Created run: {run_id}")
        emissions = run.get('emissions') or run.get('emission')
        if emissions:
            co2 = emissions.get('total_co2_grams') or emissions.get('co2_grams')
            print(f"   Emissions: {co2}g CO2")
        return run_id
    else:
        print(f"ERROR - Failed: {response.status_code}")
        print(response.text)
        return None


def test_recommendations(run_id):
    """Test getting recommendations for a run."""
    print(f"\n=== Test 2: Get Recommendations for Run ===")
    
    response = requests.get(f"{API_BASE}/v1/runs/{run_id}/recommendations", headers=headers)
    
    if response.status_code == 200:
        recs = response.json()
        print(f"OK - Generated recommendations")
        
        if recs.get('model_recommendations'):
            print(f"\n   Model Alternatives:")
            for rec in recs['model_recommendations'][:3]:
                print(f"   - {rec['recommended_model']}: {rec['emissions_saving_pct']:.1f}% savings")
        
        if recs.get('region_recommendations'):
            print(f"\n   Region Alternatives:")
            for rec in recs['region_recommendations'][:3]:
                print(f"   - {rec['recommended_region']}: {rec['emissions_saving_pct']:.1f}% savings")
        
        if recs.get('annual_projections'):
            ann = recs['annual_projections']
            print(f"\n   Annual Impact:")
            print(f"   - Current: {ann['annual_emissions_kg']:.2f} kg CO2")
            print(f"   - Potential savings: {ann['annual_savings_kg']:.2f} kg CO2")
            print(f"   - Trees equivalent: {ann['trees_equivalent']:.1f}")
    else:
        print(f"ERROR - Failed: {response.status_code}")
        print(response.text)


def test_set_limit():
    """Test setting a project limit."""
    print(f"\n=== Test 3: Set Monthly Emissions Limit ===")
    
    limit_data = {
        "limit_type": "monthly",
        "max_emissions_kg": 100.0,
        "max_runs": 10000,
        "alert_threshold_1": 70,
        "alert_threshold_2": 90,
        "stop_runs_on_limit": False
    }
    
    response = requests.post(
        f"{API_BASE}/v1/projects/{PROJECT_ID}/limits",
        json=limit_data,
        headers=headers
    )
    
    if response.status_code == 201:
        limit = response.json()
        print(f"OK - Created limit: {limit['id']}")
        print(f"   Type: {limit['limit_type']}")
        print(f"   Max emissions: {limit['max_emissions_kg']} kg CO2")
        print(f"   Stop on limit: {limit['stop_runs_on_limit']}")
    else:
        print(f"ERROR - Failed: {response.status_code}")
        print(response.text)


def test_get_usage():
    """Test getting current usage vs limits."""
    print(f"\n=== Test 4: Get Current Usage ===")
    
    response = requests.get(f"{API_BASE}/v1/projects/{PROJECT_ID}/usage", headers=headers)
    
    if response.status_code == 200:
        usage = response.json()
        print(f"OK - Retrieved usage summary")
        
        if usage.get('limits'):
            for limit_info in usage['limits']:
                print(f"\n   {limit_info['limit_type'].upper()} Limit:")
                print(f"   - Emissions: {limit_info['current_emissions_kg']:.2f} / {limit_info['max_emissions_kg']} kg CO2")
                print(f"   - Progress: {limit_info['emissions_percentage']:.1f}%")
                print(f"   - Runs: {limit_info['current_runs']} / {limit_info['max_runs']}")
    else:
        print(f"ERROR - Failed: {response.status_code}")
        print(response.text)


def test_get_alerts():
    """Test getting alerts."""
    print(f"\n=== Test 5: Get Alerts ===")
    
    response = requests.get(f"{API_BASE}/v1/alerts", headers=headers)
    
    if response.status_code == 200:
        result = response.json()
        print(f"OK - Retrieved alerts")
        print(f"   Total: {result['count']}")
        print(f"   Unread: {result['unread_count']}")
        
        if result.get('alerts'):
            for alert in result['alerts'][:3]:
                print(f"\n   [{alert['severity'].upper()}] {alert['title']}")
                print(f"   - {alert['message']}")
    else:
        print(f"ERROR - Failed: {response.status_code}")
        print(response.text)


def test_health():
    """Test health endpoint."""
    print("\n=== Test 0: Health Check ===")
    
    response = requests.get(f"{API_BASE}/health")
    
    if response.status_code == 200:
        health = response.json()
        print(f"OK - Server healthy: {health['service']} v{health['version']}")
    else:
        print(f"ERROR - Server unhealthy")


if __name__ == "__main__":
    print("=" * 60)
    print("ECO GEN AI - Testing New Features")
    print("=" * 60)
    
    # Run tests
    test_health()
    run_id = test_create_run()
    
    if run_id:
        test_recommendations(run_id)
    
    test_set_limit()
    test_get_usage()
    test_get_alerts()
    
    print("\n" + "=" * 60)
    print("Tests Complete!")
    print("=" * 60)
