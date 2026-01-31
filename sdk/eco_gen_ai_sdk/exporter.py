"""
HTTP exporter.

Responsibilities:
- Send batched telemetry events to backend ingestion API
- Attach API key in Authorization header
- Handle retries and backoff
- Never block the sampling loop

Endpoint:
POST /v1/telemetry
"""
import httpx
import logging
from typing import List, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class HTTPExporter:
    """Exports telemetry to backend API."""
    
    def __init__(self, api_url: str, api_key: str, timeout: float = 10.0):
        """
        Initialize HTTP exporter.
        
        Args:
            api_url: Base URL of the backend API
            api_key: API key for authentication
            timeout: Request timeout in seconds
        """
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.telemetry_endpoint = f"{self.api_url}/v1/telemetry"
        
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def export_batch(self, events: List[Dict]) -> bool:
        """
        Export a batch of telemetry events.
        
        Args:
            events: List of telemetry event dictionaries
            
        Returns:
            True if successful, False otherwise
        """
        if not events:
            return True
        
        try:
            payload = {"events": events}
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.telemetry_endpoint,
                    json=payload,
                    headers=self.headers,
                    timeout=self.timeout
                )
                
                response.raise_for_status()
                
                logger.info(f"Exported {len(events)} telemetry events")
                return True
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error exporting telemetry: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"Failed to export telemetry: {e}")
            return False
    
    def export_batch_sync(self, events: List[Dict]) -> bool:
        """
        Synchronous version of export_batch.
        
        Useful for simpler contexts where async is not needed.
        """
        import asyncio
        try:
            return asyncio.run(self.export_batch(events))
        except RuntimeError:
            # Already in event loop, use sync client
            return self._export_batch_sync_fallback(events)
    
    def _export_batch_sync_fallback(self, events: List[Dict]) -> bool:
        """Fallback synchronous export using requests."""
        if not events:
            return True
        
        try:
            import requests
            
            payload = {"events": events}
            
            response = requests.post(
                self.telemetry_endpoint,
                json=payload,
                headers=self.headers,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            
            logger.info(f"Exported {len(events)} telemetry events (sync)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export telemetry (sync): {e}")
            return False
