"""
RAM power sampler.

Responsibilities:
- Detect installed memory (GB)
- Estimate RAM power using empirical watts-per-GB constant

Output:
{
  "power_w": float,
  "memory_gb": float
}
"""
import psutil
import logging
from typing import Dict, Optional

from eco_gen_ai_sdk.samplers.base import BaseSampler, SampleResult

logger = logging.getLogger(__name__)


class RAMSampler(BaseSampler):
    """RAM power estimation sampler."""
    
    # Power consumption estimates (watts per GB)
    # Based on empirical data:
    # - DDR4: ~0.3-0.4W per GB
    # - DDR5: ~0.25-0.35W per GB
    WATTS_PER_GB = 0.35
    
    def _initialize(self):
        """Initialize RAM monitoring."""
        try:
            # Get total memory in GB
            mem = psutil.virtual_memory()
            self.total_memory_gb = mem.total / (1024 ** 3)
            
            self.available = True
            logger.info(f"RAM sampler initialized: {self.total_memory_gb:.1f} GB")
            
        except Exception as e:
            logger.error(f"RAM sampler initialization failed: {e}")
            self.last_error = str(e)
            self.available = False
    
    def sample(self) -> Optional[SampleResult]:
        """Estimate RAM power consumption."""
        if not self.available:
            return None
        
        try:
            # Get memory usage
            mem = psutil.virtual_memory()
            used_memory_gb = mem.used / (1024 ** 3)
            utilization = mem.percent / 100.0
            
            # Estimate power based on total memory
            # (RAM power is relatively constant regardless of usage)
            power_w = self.total_memory_gb * self.WATTS_PER_GB
            
            return SampleResult(
                power_w=round(power_w, 2),
                utilization=round(utilization, 3),
                method="estimated",
                metadata={
                    "total_memory_gb": round(self.total_memory_gb, 2),
                    "used_memory_gb": round(used_memory_gb, 2)
                }
            )
            
        except Exception as e:
            logger.error(f"RAM sampling failed: {e}")
            return None
    
    def get_hardware_info(self) -> Dict:
        """Get RAM hardware information."""
        return {
            "total_memory_gb": round(self.total_memory_gb, 2),
            "watts_per_gb": self.WATTS_PER_GB
        }
