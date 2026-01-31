"""
Example 4: Error Handling and Retries

This example demonstrates:
1. Custom exception handling
2. Automatic retries for failed requests
3. Rate limiting behavior
4. Graceful error recovery
"""

from carbon_platform_sdk import (
    CarbonPlatformClient,
    AuthenticationError,
    RateLimitError,
    ValidationError,
    APIError,
    CarbonPlatformError
)
import time

print("=" * 70)
print("ERROR HANDLING AND RETRIES EXAMPLES")
print("=" * 70)

# Example 1: Invalid API Key
print("\n1. Testing invalid API key...")
try:
    client = CarbonPlatformClient(
        api_key="invalid_key_12345",
        base_url="http://localhost:8000"
    )
    run = client.create_run(
        model_name="gpt-4",
        model_provider="openai",
        region="US-CA",
        duration_seconds=60
    )
except AuthenticationError as e:
    print(f"   ✅ Caught AuthenticationError: {e}")
except Exception as e:
    print(f"   ❌ Unexpected error: {e}")
finally:
    client.close()

# Example 2: Validation Error (invalid data)
print("\n2. Testing validation error...")
try:
    client = CarbonPlatformClient(
        api_key="test_key_12345",
        base_url="http://localhost:8000"
    )
    run = client.create_run(
        model_name="gpt-4",
        model_provider="openai",
        region="INVALID_REGION",  # Invalid region code
        duration_seconds=-10  # Negative duration
    )
except ValidationError as e:
    print(f"   ✅ Caught ValidationError: {e}")
except Exception as e:
    print(f"   ⚠️  Error: {e}")
finally:
    client.close()

# Example 3: Rate Limiting
print("\n3. Testing rate limiting (100 requests/minute)...")
try:
    client = CarbonPlatformClient(
        api_key="test_key_12345",
        base_url="http://localhost:8000",
        rate_limit=5  # Set low limit for testing (5 req/min)
    )
    
    print("   Making 10 requests rapidly...")
    start_time = time.time()
    
    for i in range(10):
        try:
            run = client.create_run(
                model_name="gpt-4",
                model_provider="openai",
                region="US-CA",
                duration_seconds=1
            )
            print(f"   Request {i+1}/10: ✅ Success")
        except Exception as e:
            print(f"   Request {i+1}/10: ❌ {type(e).__name__}")
    
    elapsed = time.time() - start_time
    print(f"   Total time: {elapsed:.2f}s (rate limiting added delays)")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
finally:
    client.close()

# Example 4: Automatic Retries
print("\n4. Testing automatic retries...")
try:
    client = CarbonPlatformClient(
        api_key="test_key_12345",
        base_url="http://localhost:8000",
        max_retries=3  # Retry up to 3 times
    )
    
    print("   Client configured with 3 retry attempts")
    print("   SDK will automatically retry on 5xx errors")
    print("   Exponential backoff: 1s, 2s, 4s between retries")
    
    # Normal request should succeed
    run = client.create_run(
        model_name="gpt-4",
        model_provider="openai",
        region="US-CA",
        duration_seconds=30
    )
    print(f"   ✅ Request succeeded: {run['id']}")
    
except Exception as e:
    print(f"   ❌ All retries failed: {e}")
finally:
    client.close()

# Example 5: Context Manager (ensures cleanup)
print("\n5. Testing context manager (automatic cleanup)...")
try:
    with CarbonPlatformClient(
        api_key="test_key_12345",
        base_url="http://localhost:8000"
    ) as client:
        run = client.create_run(
            model_name="gpt-4",
            model_provider="openai",
            region="US-CA",
            duration_seconds=45
        )
        print(f"   ✅ Request succeeded: {run['id']}")
        print("   ✅ Client auto-closed via context manager")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "=" * 70)
print("ERROR HANDLING DEMO COMPLETE")
print("=" * 70)
