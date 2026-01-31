"""
Carbon intensity service.

Responsibilities:
- Fetch grid carbon intensity from ElectricityMap API
- Cache responses to reduce API calls
- Support historical lookups using timestamp + zone
- Fallback to static data when API is unavailable

ElectricityMap API Documentation:
https://api.electricitymaps.com/v3/carbon-intensity/past?zone=DE&datetime=2026-01-29T10:00Z
"""
from typing import Optional, Dict
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import httpx
import logging

from backend.config import settings
from backend.models.sql_models import CarbonIntensityStatic

logger = logging.getLogger(__name__)


class CarbonIntensityService:
    """Service for fetching and caching carbon intensity data."""
    
    def __init__(self):
        self.cache: Dict[str, Dict] = {}
        self.cache_ttl = timedelta(hours=settings.carbon_cache_ttl_hours)
    
    async def get_carbon_intensity(
        self,
        db: Session,
        zone: str,
        timestamp: datetime
    ) -> Dict[str, any]:
        """
        Get carbon intensity for a specific zone and time.
        
        Priority:
        1. Cache (if recent)
        2. ElectricityMap API (if configured)
        3. Static fallback data
        
        Args:
            db: Database session
            zone: ElectricityMap zone code (e.g., "DE", "US-CA")
            timestamp: Timestamp for the query
            
        Returns:
            {
                'carbon_intensity_g_per_kwh': float,
                'zone': str,
                'timestamp': datetime,
                'source': 'electricitymap' | 'static' | 'cache',
                'renewable_percentage': Optional[float]
            }
        """
        # Check cache first
        cache_key = self._get_cache_key(zone, timestamp)
        cached = self._get_from_cache(cache_key)
        if cached:
            logger.debug(f"Carbon intensity cache hit for {zone} at {timestamp}")
            return cached
        
        # Try ElectricityMap API
        if settings.electricitymap_api_key:
            try:
                data = await self._fetch_from_api(zone, timestamp)
                if data:
                    self._save_to_cache(cache_key, data)
                    return data
            except Exception as e:
                logger.warning(f"ElectricityMap API failed for {zone}: {e}")
        
        # Fallback to static data
        logger.info(f"Using static carbon intensity for {zone}")
        return self._get_static_data(db, zone, timestamp)
    
    async def _fetch_from_api(
        self,
        zone: str,
        timestamp: datetime
    ) -> Optional[Dict]:
        """
        Fetch carbon intensity from ElectricityMap API.
        
        API Endpoint:
        GET https://api.electricitymaps.com/v3/carbon-intensity/past
        
        Query Parameters:
        - zone: Country/region code
        - datetime: ISO 8601 timestamp
        
        Headers:
        - auth-token: API key
        """
        url = f"{settings.electricitymap_api_url}/carbon-intensity/past"
        
        params = {
            "zone": zone,
            "datetime": timestamp.isoformat()
        }
        
        headers = {
            "auth-token": settings.electricitymap_api_key
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=10.0
                )
                response.raise_for_status()
                
                data = response.json()
                
                return {
                    'carbon_intensity_g_per_kwh': data.get('carbonIntensity'),
                    'zone': zone,
                    'timestamp': timestamp,
                    'source': 'electricitymap',
                    'renewable_percentage': data.get('fossilFreePercentage')
                }
                
            except httpx.HTTPStatusError as e:
                logger.error(f"ElectricityMap API HTTP error: {e.response.status_code}")
                return None
            except Exception as e:
                logger.error(f"ElectricityMap API error: {e}")
                return None
    
    def _get_static_data(
        self,
        db: Session,
        zone: str,
        timestamp: datetime
    ) -> Dict:
        """
        Get carbon intensity from static database.
        
        Fallback when API is unavailable or not configured.
        """
        static = db.query(CarbonIntensityStatic).filter(
            CarbonIntensityStatic.zone == zone
        ).first()
        
        if not static:
            # Default fallback (world average)
            logger.warning(f"No static data for zone {zone}, using world average")
            return {
                'carbon_intensity_g_per_kwh': 475.0,  # World avg 2025
                'zone': zone,
                'timestamp': timestamp,
                'source': 'estimated',
                'renewable_percentage': None
            }
        
        return {
            'carbon_intensity_g_per_kwh': static.avg_carbon_intensity_g_per_kwh,
            'zone': zone,
            'timestamp': timestamp,
            'source': 'static',
            'renewable_percentage': static.renewable_percentage
        }
    
    def _get_cache_key(self, zone: str, timestamp: datetime) -> str:
        """Generate cache key for zone and hour."""
        # Round to hour for caching
        hour = timestamp.replace(minute=0, second=0, microsecond=0)
        return f"{zone}_{hour.isoformat()}"
    
    def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """Get value from cache if not expired."""
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if datetime.now() - cached['cached_at'] < self.cache_ttl:
                return cached['data']
        return None
    
    def _save_to_cache(self, cache_key: str, data: Dict):
        """Save value to cache with timestamp."""
        self.cache[cache_key] = {
            'data': data,
            'cached_at': datetime.now()
        }
    
    def get_supported_zones(self, db: Session) -> list:
        """Get list of zones with static data available."""
        zones = db.query(CarbonIntensityStatic.zone).all()
        return [z[0] for z in zones]


# Global instance
carbon_intensity_service = CarbonIntensityService()
