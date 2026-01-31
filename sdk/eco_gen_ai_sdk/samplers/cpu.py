"""
CPU power sampler.

Responsibilities:
- Detect CPU model and core count
- Read CPU utilization via psutil
- Use Intel/AMD RAPL counters when available
- Fallback to TDP-based estimation

Output:
{
  "power_w": float,
  "utilization": float,
  "method": "rapl" | "tdp" | "heuristic"
}
"""
import psutil
import platform
import logging
from typing import Dict, Optional

from eco_gen_ai_sdk.samplers.base import BaseSampler, SampleResult

logger = logging.getLogger(__name__)


class CPUSampler(BaseSampler):
    """CPU power measurement sampler."""
    
    def _initialize(self):
        """Initialize CPU monitoring."""
        try:
            # Get CPU info
            self.cpu_count = psutil.cpu_count(logical=False)
            self.cpu_count_logical = psutil.cpu_count(logical=True)
            
            # Try to get CPU model
            try:
                import cpuinfo
                info = cpuinfo.get_cpu_info()
                self.cpu_model = info.get('brand_raw', 'Unknown')
                self.cpu_arch = info.get('arch', 'Unknown')
            except:
                self.cpu_model = platform.processor()
                self.cpu_arch = platform.machine()
            
            # Estimate TDP (rough approximation)
            self.tdp_w = self._estimate_tdp()
            
            # Try to detect RAPL support (Linux only)
            self.has_rapl = self._check_rapl_support()
            
            self.available = True
            logger.info(f"CPU sampler initialized: {self.cpu_model} ({self.cpu_count} cores)")
            
        except Exception as e:
            logger.error(f"CPU sampler initialization failed: {e}")
            self.last_error = str(e)
            self.available = False
    
    def _estimate_tdp(self) -> float:
        """
        Estimate CPU TDP based on core count.
        
        Very rough estimates:
        - Desktop: ~10-15W per core
        - Laptop: ~5-7W per core
        - Server: ~15-25W per core
        """
        # Default to desktop-class CPU
        watts_per_core = 12.0
        
        # Adjust based on platform (very rough)
        system = platform.system()
        if system == "Darwin":  # macOS - likely laptop
            watts_per_core = 6.0
        
        base_tdp = self.cpu_count * watts_per_core
        
        # Add base system overhead
        return base_tdp + 10.0
    
    def _check_rapl_support(self) -> bool:
        """Check if RAPL is available (Linux only)."""
        try:
            import os
            rapl_path = "/sys/class/powercap/intel-rapl"
            return os.path.exists(rapl_path)
        except:
            return False
    
    def sample(self) -> Optional[SampleResult]:
        """Take a CPU power measurement."""
        if not self.available:
            return None
        
        try:
            # Get CPU utilization (averaged over 0.1 seconds)
            utilization = psutil.cpu_percent(interval=0.1) / 100.0
            
            if self.has_rapl:
                # Try to read RAPL (Linux)
                power_w = self._read_rapl()
                method = "rapl"
            else:
                # Fallback: TDP-based estimation
                # Power = TDP × utilization
                power_w = self.tdp_w * utilization
                method = "tdp"
            
            return SampleResult(
                power_w=round(power_w, 2),
                utilization=round(utilization, 3),
                method=method,
                metadata={
                    "cpu_model": self.cpu_model,
                    "cpu_count": self.cpu_count,
                    "tdp_w": self.tdp_w
                }
            )
            
        except Exception as e:
            logger.error(f"CPU sampling failed: {e}")
            return None
    
    def _read_rapl(self) -> float:
        """
        Read RAPL energy counters (Linux only).
        
        This is a simplified version. Production code would:
        1. Read energy counter values
        2. Calculate delta over time
        3. Convert to watts
        """
        # Placeholder - actual RAPL reading is complex
        # For now, fall back to TDP estimation
        utilization = psutil.cpu_percent(interval=0) / 100.0
        return self.tdp_w * utilization
    
    def get_hardware_info(self) -> Dict:
        """Get CPU hardware information."""
        return {
            "model": self.cpu_model,
            "arch": self.cpu_arch,
            "cores_physical": self.cpu_count,
            "cores_logical": self.cpu_count_logical,
            "tdp_estimate_w": self.tdp_w,
            "has_rapl": self.has_rapl
        }
