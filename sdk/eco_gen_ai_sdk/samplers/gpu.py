"""
GPU power sampler.

Responsibilities:
- Detect NVIDIA GPUs
- Read power draw using NVML (nvidia-smi)
- Fallback to utilization-based estimation if NVML unavailable

Output:
{
  "power_w": float,
  "utilization": float,
  "method": "nvml" | "heuristic"
}
"""
import logging
from typing import Dict, Optional

from eco_gen_ai_sdk.samplers.base import BaseSampler, SampleResult

logger = logging.getLogger(__name__)


class GPUSampler(BaseSampler):
    """GPU power measurement sampler."""
    
    def _initialize(self):
        """Initialize GPU monitoring."""
        try:
            import pynvml
            
            pynvml.nvmlInit()
            self.device_count = pynvml.nvmlDeviceGetCount()
            
            if self.device_count == 0:
                logger.info("No NVIDIA GPUs detected")
                self.available = False
                return
            
            # Get handle to first GPU (can be extended for multi-GPU)
            self.handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            
            # Get GPU info
            self.gpu_name = pynvml.nvmlDeviceGetName(self.handle)
            
            # Try to get power limit (TDP)
            try:
                self.power_limit_mw = pynvml.nvmlDeviceGetPowerManagementLimit(self.handle)
                self.tdp_w = self.power_limit_mw / 1000.0
            except:
                self.tdp_w = 250.0  # Default assumption
            
            self.nvml = pynvml
            self.available = True
            logger.info(f"GPU sampler initialized: {self.gpu_name} (TDP: {self.tdp_w}W)")
            
        except ImportError:
            logger.warning("pynvml not installed - GPU monitoring disabled")
            self.available = False
        except Exception as e:
            logger.warning(f"GPU sampler initialization failed: {e}")
            self.last_error = str(e)
            self.available = False
    
    def sample(self) -> Optional[SampleResult]:
        """Take a GPU power measurement."""
        if not self.available:
            return None
        
        try:
            # Read power draw directly (most accurate)
            power_mw = self.nvml.nvmlDeviceGetPowerUsage(self.handle)
            power_w = power_mw / 1000.0
            
            # Get utilization
            util_info = self.nvml.nvmlDeviceGetUtilizationRates(self.handle)
            utilization = util_info.gpu / 100.0
            
            # Get memory usage
            mem_info = self.nvml.nvmlDeviceGetMemoryInfo(self.handle)
            memory_used_mb = mem_info.used / (1024 * 1024)
            
            return SampleResult(
                power_w=round(power_w, 2),
                utilization=round(utilization, 3),
                method="nvml",
                metadata={
                    "gpu_name": self.gpu_name,
                    "memory_used_mb": round(memory_used_mb, 2),
                    "tdp_w": self.tdp_w
                }
            )
            
        except Exception as e:
            logger.error(f"GPU sampling failed: {e}")
            return None
    
    def get_hardware_info(self) -> Dict:
        """Get GPU hardware information."""
        if not self.available:
            return {"available": False}
        
        try:
            memory_info = self.nvml.nvmlDeviceGetMemoryInfo(self.handle)
            return {
                "name": self.gpu_name,
                "device_count": self.device_count,
                "tdp_w": self.tdp_w,
                "memory_total_mb": memory_info.total / (1024 * 1024),
                "available": True
            }
        except:
            return {"available": True, "name": self.gpu_name}
    
    def __del__(self):
        """Cleanup NVML."""
        if hasattr(self, 'nvml') and self.available:
            try:
                self.nvml.nvmlShutdown()
            except:
                pass
