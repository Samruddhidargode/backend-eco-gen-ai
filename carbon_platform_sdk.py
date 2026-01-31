"""
ECO GEN AI Carbon Platform - Python SDK (Enhanced)

Features:
- Synchronous and asynchronous API clients
- Automatic retries with exponential backoff
- Client-side rate limiting
- Comprehensive error handling
- Type hints and docstrings
- JWT authentication support

Usage (Sync):
    from carbon_platform_sdk import CarbonPlatformClient
    
    client = CarbonPlatformClient(api_key="your_api_key")
    run = client.create_run(model="gpt-4", region="US-CA", duration=120)
    print(f"Emissions: {run['emissions_total_g']}g CO2")

Usage (Async):
    from carbon_platform_sdk import CarbonPlatformAsyncClient
    
    async with CarbonPlatformAsyncClient(api_key="your_api_key") as client:
        run = await client.create_run(model="gpt-4", region="US-CA", duration=120)
        print(f"Emissions: {run['emissions_total_g']}g CO2")
"""

import time
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

# Sync HTTP client
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Async HTTP client
try:
    import aiohttp
    ASYNC_AVAILABLE = True
except ImportError:
    ASYNC_AVAILABLE = False
    logging.warning("aiohttp not installed. Async client unavailable. Install with: pip install aiohttp")

__version__ = "2.0.0"
__all__ = ["CarbonPlatformClient", "CarbonPlatformAsyncClient", "CarbonPlatformError"]


# Custom Exceptions
class CarbonPlatformError(Exception):
    """Base exception for Carbon Platform SDK."""
    pass


class AuthenticationError(CarbonPlatformError):
    """Raised when API key is invalid or missing."""
    pass


class RateLimitError(CarbonPlatformError):
    """Raised when rate limit is exceeded."""
    pass


class ValidationError(CarbonPlatformError):
    """Raised when request data is invalid."""
    pass


class APIError(CarbonPlatformError):
    """Raised when API returns an error."""
    def __init__(self, message: str, status_code: int = None, response: Dict = None):
        super().__init__(message)
        self.status_code = status_code
        self.response = response


# Rate Limiter (Token Bucket Algorithm)
class RateLimiter:
    """
    Client-side rate limiter using token bucket algorithm.
    
    Default: 100 requests per minute
    """
    def __init__(self, requests_per_minute: int = 100):
        self.capacity = requests_per_minute
        self.tokens = requests_per_minute
        self.last_update = time.time()
        self.lock = asyncio.Lock() if ASYNC_AVAILABLE else None
    
    def _refill(self):
        """Refill tokens based on time elapsed."""
        now = time.time()
        elapsed = now - self.last_update
        tokens_to_add = elapsed * (self.capacity / 60.0)  # tokens per second
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_update = now
    
    def acquire(self, tokens: int = 1) -> bool:
        """
        Try to acquire tokens. Returns True if successful.
        """
        self._refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False
    
    def wait_time(self, tokens: int = 1) -> float:
        """Calculate wait time in seconds until tokens available."""
        self._refill()
        if self.tokens >= tokens:
            return 0.0
        tokens_needed = tokens - self.tokens
        return tokens_needed / (self.capacity / 60.0)
    
    async def acquire_async(self, tokens: int = 1) -> bool:
        """Async version of acquire."""
        if self.lock:
            async with self.lock:
                return self.acquire(tokens)
        return self.acquire(tokens)


# Synchronous Client
class CarbonPlatformClient:
    """
    Synchronous client for Carbon Platform API.
    
    Features:
    - Automatic retries with exponential backoff
    - Client-side rate limiting (100 req/min)
    - JWT authentication support
    - Comprehensive error handling
    
    Args:
        api_key: API key for authentication (or use JWT token)
        base_url: API base URL (default: http://localhost:8000)
        access_token: JWT access token (alternative to API key)
        timeout: Request timeout in seconds (default: 30)
        max_retries: Maximum number of retries for failed requests (default: 3)
        rate_limit: Requests per minute (default: 100)
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "http://localhost:8000",
        access_token: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
        rate_limit: int = 100
    ):
        if not api_key and not access_token:
            raise AuthenticationError("Either api_key or access_token must be provided")
        
        self.api_key = api_key
        self.access_token = access_token
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.rate_limiter = RateLimiter(requests_per_minute=rate_limit)
        
        # Setup session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,  # Wait 1, 2, 4 seconds between retries
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PATCH", "DELETE"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Set default headers
        self.session.headers.update({
            "User-Agent": f"carbon-platform-sdk/{__version__}",
            "Content-Type": "application/json"
        })
        
        if self.access_token:
            self.session.headers["Authorization"] = f"Bearer {self.access_token}"
        elif self.api_key:
            self.session.headers["X-API-Key"] = self.api_key
    
    def _wait_for_rate_limit(self):
        """Wait if rate limit is exceeded."""
        while not self.rate_limiter.acquire():
            wait_time = self.rate_limiter.wait_time()
            if wait_time > 0:
                logging.warning(f"Rate limit reached. Waiting {wait_time:.2f}s...")
                time.sleep(wait_time)
    
    def _request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> Dict:
        """Make HTTP request with rate limiting and error handling."""
        self._wait_for_rate_limit()
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )
            
            # Handle errors
            if response.status_code >= 400:
                try:
                    error_data = response.json()
                    error_message = error_data.get("detail", response.text)
                except:
                    error_message = response.text
                
                if response.status_code == 401:
                    raise AuthenticationError(f"Authentication failed: {error_message}")
                elif response.status_code == 429:
                    raise RateLimitError(f"Rate limit exceeded: {error_message}")
                elif response.status_code == 422:
                    raise ValidationError(f"Validation error: {error_message}")
                else:
                    raise APIError(
                        f"API error: {error_message}",
                        status_code=response.status_code,
                        response=error_data if 'error_data' in locals() else None
                    )
            
            # Return JSON response
            return response.json()
            
        except requests.exceptions.Timeout:
            raise CarbonPlatformError(f"Request timeout after {self.timeout}s")
        except requests.exceptions.ConnectionError as e:
            raise CarbonPlatformError(f"Connection error: {str(e)}")
        except requests.exceptions.RequestException as e:
            raise CarbonPlatformError(f"Request failed: {str(e)}")
    
    # Authentication Methods
    def login(self, email: str, password: str) -> Dict:
        """
        Login and get JWT tokens.
        
        Returns:
            dict with access_token, refresh_token, expires_in
        """
        response = self._request(
            "POST",
            "/v1/auth/login",
            json={"email": email, "password": password}
        )
        
        # Update client with new access token
        self.access_token = response["access_token"]
        self.session.headers["Authorization"] = f"Bearer {self.access_token}"
        
        return response
    
    def signup(self, email: str, password: str, full_name: str) -> Dict:
        """Register a new user account."""
        return self._request(
            "POST",
            "/v1/auth/signup",
            json={
                "email": email,
                "password": password,
                "full_name": full_name
            }
        )
    
    def get_current_user(self) -> Dict:
        """Get current authenticated user info."""
        return self._request("GET", "/v1/auth/me")
    
    # Run Methods
    def create_run(
        self,
        model_name: str,
        model_provider: str,
        region: str,
        duration_seconds: float,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        custom_metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Create a new emission tracking run.
        
        Args:
            model_name: AI model name (e.g., "gpt-4", "claude-3-opus")
            model_provider: Provider name (e.g., "openai", "anthropic")
            region: Cloud region code (e.g., "US-CA", "EU-FR")
            duration_seconds: Run duration in seconds
            input_tokens: Number of input tokens (optional)
            output_tokens: Number of output tokens (optional)
            custom_metadata: Additional metadata (optional)
        
        Returns:
            Run object with emissions data
        """
        return self._request(
            "POST",
            "/v1/runs",
            json={
                "model_name": model_name,
                "model_provider": model_provider,
                "region": region,
                "duration_seconds": duration_seconds,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "custom_metadata": custom_metadata or {}
            }
        )
    
    def get_run(self, run_id: str) -> Dict:
        """Get run details by ID."""
        return self._request("GET", f"/v1/runs/{run_id}")
    
    def list_runs(self, limit: int = 50, offset: int = 0) -> Dict:
        """List all runs."""
        return self._request("GET", f"/v1/runs?limit={limit}&offset={offset}")
    
    def delete_run(self, run_id: str) -> Dict:
        """Delete a run."""
        return self._request("DELETE", f"/v1/runs/{run_id}")
    
    # Recommendation Methods
    def get_recommendations(self, run_id: str, regenerate: bool = False) -> Dict:
        """Get carbon reduction recommendations for a run."""
        return self._request(
            "GET",
            f"/v1/runs/{run_id}/recommendations?regenerate={str(regenerate).lower()}"
        )
    
    def get_recommendations_summary(self) -> Dict:
        """Get summary of all recommendations."""
        return self._request("GET", "/v1/recommendations/summary")
    
    # Dashboard Methods
    def get_dashboard_summary(self, days: int = 30) -> Dict:
        """Get dashboard summary metrics."""
        return self._request("GET", f"/v1/dashboard/summary?days={days}")
    
    def get_emissions_by_model(self, days: int = 30) -> Dict:
        """Get emissions breakdown by AI model."""
        return self._request("GET", f"/v1/dashboard/emissions-by-model?days={days}")
    
    def get_emissions_by_region(self, days: int = 30) -> Dict:
        """Get emissions breakdown by cloud region."""
        return self._request("GET", f"/v1/dashboard/emissions-by-region?days={days}")
    
    # API Key Methods
    def create_api_key(self, project_id: str, name: str, description: str = "") -> Dict:
        """Create a new API key."""
        return self._request(
            "POST",
            f"/v1/projects/{project_id}/keys",
            json={"name": name, "description": description}
        )
    
    def list_api_keys(self, project_id: str, include_inactive: bool = False) -> Dict:
        """List API keys for a project."""
        return self._request(
            "GET",
            f"/v1/projects/{project_id}/keys?include_inactive={str(include_inactive).lower()}"
        )
    
    def rotate_api_key(self, key_id: str) -> Dict:
        """Rotate an API key (creates new key, deactivates old)."""
        return self._request("POST", f"/v1/keys/{key_id}/rotate")
    
    # Limit Methods
    def create_limit(
        self,
        project_id: str,
        limit_type: str,
        max_emissions_kg: Optional[float] = None,
        max_runs: Optional[int] = None,
        alert_threshold_1: int = 70,
        alert_threshold_2: int = 90,
        alert_threshold_3: int = 100
    ) -> Dict:
        """Create a new usage limit."""
        return self._request(
            "POST",
            f"/v1/projects/{project_id}/limits",
            json={
                "limit_type": limit_type,
                "max_emissions_kg": max_emissions_kg,
                "max_runs": max_runs,
                "alert_threshold_1": alert_threshold_1,
                "alert_threshold_2": alert_threshold_2,
                "alert_threshold_3": alert_threshold_3,
                "stop_runs_on_limit": False
            }
        )
    
    def get_usage(self, project_id: str) -> Dict:
        """Get current usage statistics."""
        return self._request("GET", f"/v1/projects/{project_id}/usage")
    
    # Alert Methods
    def list_alerts(self, unread_only: bool = False, limit: int = 50) -> Dict:
        """List alerts."""
        return self._request(
            "GET",
            f"/v1/alerts?unread_only={str(unread_only).lower()}&limit={limit}"
        )
    
    def acknowledge_alert(self, alert_id: str) -> Dict:
        """Acknowledge an alert."""
        return self._request("PATCH", f"/v1/alerts/{alert_id}/acknowledge")
    
    def close(self):
        """Close the HTTP session."""
        self.session.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Async Client (if aiohttp is available)
if ASYNC_AVAILABLE:
    class CarbonPlatformAsyncClient:
        """
        Asynchronous client for Carbon Platform API.
        
        Same features as sync client but with async/await support.
        
        Usage:
            async with CarbonPlatformAsyncClient(api_key="...") as client:
                run = await client.create_run(model="gpt-4", region="US-CA", duration=120)
        """
        
        def __init__(
            self,
            api_key: Optional[str] = None,
            base_url: str = "http://localhost:8000",
            access_token: Optional[str] = None,
            timeout: int = 30,
            max_retries: int = 3,
            rate_limit: int = 100
        ):
            if not api_key and not access_token:
                raise AuthenticationError("Either api_key or access_token must be provided")
            
            self.api_key = api_key
            self.access_token = access_token
            self.base_url = base_url.rstrip("/")
            self.timeout = aiohttp.ClientTimeout(total=timeout)
            self.max_retries = max_retries
            self.rate_limiter = RateLimiter(requests_per_minute=rate_limit)
            self.session = None
        
        async def __aenter__(self):
            headers = {
                "User-Agent": f"carbon-platform-sdk/{__version__}",
                "Content-Type": "application/json"
            }
            
            if self.access_token:
                headers["Authorization"] = f"Bearer {self.access_token}"
            elif self.api_key:
                headers["X-API-Key"] = self.api_key
            
            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=self.timeout
            )
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            if self.session:
                await self.session.close()
        
        async def _wait_for_rate_limit(self):
            """Wait if rate limit is exceeded."""
            while not await self.rate_limiter.acquire_async():
                wait_time = self.rate_limiter.wait_time()
                if wait_time > 0:
                    logging.warning(f"Rate limit reached. Waiting {wait_time:.2f}s...")
                    await asyncio.sleep(wait_time)
        
        async def _request(
            self,
            method: str,
            endpoint: str,
            **kwargs
        ) -> Dict:
            """Make async HTTP request with retries and error handling."""
            await self._wait_for_rate_limit()
            
            url = f"{self.base_url}{endpoint}"
            
            for attempt in range(self.max_retries):
                try:
                    async with self.session.request(method, url, **kwargs) as response:
                        # Handle errors
                        if response.status >= 400:
                            try:
                                error_data = await response.json()
                                error_message = error_data.get("detail", await response.text())
                            except:
                                error_message = await response.text()
                            
                            if response.status == 401:
                                raise AuthenticationError(f"Authentication failed: {error_message}")
                            elif response.status == 429:
                                raise RateLimitError(f"Rate limit exceeded: {error_message}")
                            elif response.status == 422:
                                raise ValidationError(f"Validation error: {error_message}")
                            else:
                                raise APIError(
                                    f"API error: {error_message}",
                                    status_code=response.status,
                                    response=error_data if 'error_data' in locals() else None
                                )
                        
                        return await response.json()
                
                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    if attempt == self.max_retries - 1:
                        raise CarbonPlatformError(f"Request failed after {self.max_retries} attempts: {str(e)}")
                    
                    # Exponential backoff
                    wait_time = 2 ** attempt
                    logging.warning(f"Request failed (attempt {attempt + 1}/{self.max_retries}). Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
        
        # Same methods as sync client but with async/await
        async def create_run(
            self,
            model_name: str,
            model_provider: str,
            region: str,
            duration_seconds: float,
            input_tokens: Optional[int] = None,
            output_tokens: Optional[int] = None,
            custom_metadata: Optional[Dict] = None
        ) -> Dict:
            """Create a new emission tracking run (async)."""
            return await self._request(
                "POST",
                "/v1/runs",
                json={
                    "model_name": model_name,
                    "model_provider": model_provider,
                    "region": region,
                    "duration_seconds": duration_seconds,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "custom_metadata": custom_metadata or {}
                }
            )
        
        async def get_run(self, run_id: str) -> Dict:
            """Get run details by ID (async)."""
            return await self._request("GET", f"/v1/runs/{run_id}")
        
        async def list_runs(self, limit: int = 50, offset: int = 0) -> Dict:
            """List all runs (async)."""
            return await self._request("GET", f"/v1/runs?limit={limit}&offset={offset}")
        
        async def get_recommendations(self, run_id: str, regenerate: bool = False) -> Dict:
            """Get carbon reduction recommendations (async)."""
            return await self._request(
                "GET",
                f"/v1/runs/{run_id}/recommendations?regenerate={str(regenerate).lower()}"
            )
        
        async def get_dashboard_summary(self, days: int = 30) -> Dict:
            """Get dashboard summary metrics (async)."""
            return await self._request("GET", f"/v1/dashboard/summary?days={days}")

else:
    class CarbonPlatformAsyncClient:
        def __init__(self, *args, **kwargs):
            raise ImportError(
                "Async client requires aiohttp. Install with: pip install aiohttp"
            )
