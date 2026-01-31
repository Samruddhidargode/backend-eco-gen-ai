"""
Abstract base class for hardware samplers.

Each sampler must:
- Expose a sample() method
- Return power in watts
- Include measurement method metadata
- Fail gracefully if hardware is unavailable
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class SampleResult:
    """Result from a hardware sample."""
    power_w: float
    utilization: Optional[float] = None
    method: str = "unknown"
    metadata: Optional[Dict] = None


class BaseSampler(ABC):
    """Abstract base class for hardware samplers."""
    
    def __init__(self):
        self.available = False
        self.last_error = None
        self._initialize()
    
    @abstractmethod
    def _initialize(self):
        """Initialize hardware access. Set self.available = True if successful."""
        pass
    
    @abstractmethod
    def sample(self) -> Optional[SampleResult]:
        """
        Take a power measurement sample.
        
        Returns:
            SampleResult with power in watts, or None if unavailable
        """
        pass
    
    @abstractmethod
    def get_hardware_info(self) -> Dict:
        """Get hardware information for calibration."""
        pass
    
    def is_available(self) -> bool:
        """Check if sampler is available."""
        return self.available
